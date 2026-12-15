"""Author an exact rep duration from either qualified MPFB arm path."""
import struct
import hashlib
import json
import math

PARENT_SHA = 'f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97'
MODEL = 'squat-technical.glb'
DURATIONS = (3, 4)
LOW_ARM = 'low-arm'
COUNTERBALANCE = 'counterbalance'
ARM_PATHS = {
    LOW_ARM: dict(fixture='mpfb-low-arm-contact', motion='squat-contact.json', parent=PARENT_SHA,
                  motion_digest='68f7b50737c6a39fb1d080da18669360013409563e3394c9d8b4e179f248e89e',
                  timed={3:'38d4a2a728173515d359d2a0f1232cfbc98fed95b2bf11abb6aceca49623ef2f',
                         4:'d0ca2db42a084b0fd20c9a018f5def2c662f03784e48a986a6b0b7df9d83e496'}),
    COUNTERBALANCE: dict(fixture='mpfb-counterbalance', motion='squat-counterbalance.json',
                  parent='c7db900a67c026ce1574c9a6824d7282da7da3e77f3e9f616f8e1860cde4974c',
                  motion_digest='b18cc6bc35518579a9bd97b3c159236072006b5bca985bcbfd63995b51851538',
                  timed={3:'7e09c37e862778d74c42be2a4f9f53c64b766ac7976e7c4ec2e1da1cc3bbd6db',
                         4:'1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf'}),
}


def source_digest(data):
    # The normalized pose document embeds the synthetic source's checkout digest.
    # Both line endings were qualified by the parent generator.
    canonical = data.replace(b'\r\n', b'\n').replace(
        b'47ede241ae2d24036ac84dee42f6e3311ba3dd3d53216d27189ff6b7e0982b6d',
        b'8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9')
    return hashlib.sha256(canonical).hexdigest()


def recipe_for(seconds, arm_path=LOW_ARM):
    if type(seconds) is not int or seconds not in DURATIONS:
        raise ValueError('Choose a supported rep duration of 3 or 4 seconds.')
    if not isinstance(arm_path, str) or arm_path not in ARM_PATHS:
        raise ValueError('Choose the low-arm or counterbalance arm path.')
    source = ARM_PATHS[arm_path]
    # Preserve the version-1 low-arm recipe and all existing saved build URLs.
    recipe = dict(schema='fms-squat-timing/1', variation='air-squat', duration_s=seconds,
                source_glb_sha256=source['parent'], source_fixture=source['fixture'],
                mapping='First standing key at zero; last standing key at rep duration. Uniform key spacing.')
    if arm_path != LOW_ARM:
        recipe.update(schema='fms-squat-timing/2', arm_path=arm_path)
    return recipe


def recipe_arm_path(recipe):
    arm_path = recipe.get('arm_path', LOW_ARM)
    if recipe != recipe_for(recipe['duration_s'], arm_path):
        raise ValueError('Unknown timing recipe or parent export.')
    return arm_path


def build_id(recipe):
    return hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def review_poses(clip, seconds):
    """Read the left-side joint heads from the exported timed GLB, facing +Z."""
    import numpy as np

    samples = []
    frames = seconds * 30
    for phase, index in [('stand', 0), ('descent', frames // 3),
                         ('bottom', frames // 2), ('ascent', 2 * frames // 3)]:
        world = clip.world(index / 30)
        shoulder, hip, knee, wrist = (np.asarray(world[clip.by_name[name]])[:3, 3] for name in
            ('upperarm01.L', 'upperleg01.L', 'lowerleg01.L', 'wrist.L'))
        samples.append(dict(phase=phase, frame_index=index,
            hip_above_knee_mm=float(1000 * (hip[1] - knee[1])),
            trunk_forward_deg=math.degrees(math.atan2(shoulder[2]-hip[2], shoulder[1]-hip[1])),
            wrist_ahead_of_shoulder_mm=float(1000 * (wrist[2] - shoulder[2]))))
    return dict(fps=30, samples=samples, scope=(
        'Left rig joint heads in glTF world space. Height is +Y and forward is +Z. '
        'Trunk is the sagittal hip-to-shoulder line from vertical. Frame indices start at zero. '
        'These model measurements await human movement and anatomy review.'))


def write_timed(parent, recipe, destination):
    from heatsy_gltf import accessor, load, save
    from squat_contact import Clip, sha
    seconds = recipe['duration_s']
    variant = ARM_PATHS[recipe_arm_path(recipe)]
    if sha(parent) != variant['parent']:
        raise ValueError('The Blender source differs from the selected arm path.')
    document, source = load(parent)
    animation, = document['animations']
    samplers = animation['samplers']
    if any(s.get('interpolation', 'LINEAR') not in ('LINEAR', 'STEP') for s in samplers):
        raise ValueError('Time scaling requires linear or stepped pose tracks.')
    inputs = sorted({s['input'] for s in samplers})
    binary = bytearray(source)
    for index in inputs:
        acc = document['accessors'][index]
        view = document['bufferViews'][acc['bufferView']]
        if (acc['type'] != 'SCALAR' or acc['componentType'] != 5126 or 'sparse' in acc
                or view.get('byteStride', 4) != 4):
            raise ValueError('Unexpected time accessor in source export.')
        times = accessor(document, source, index).ravel()
        frames = [round(float(t) * 30) for t in times]
        if frames[0] != 1 or frames[-1] != 91 or any(abs(float(t)*30-f) > 1e-4 for t,f in zip(times,frames)):
            raise ValueError('Input keys do not lie on the recorded 91-frame Blender timeline.')
        offset = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        struct.pack_into(f'<{len(frames)}f', binary, offset, *((f-1)*seconds/90 for f in frames))
        acc.update(min=[0.0], max=[float(seconds)])
    save(destination, document, binary)
    # Read back the delivered bytes independently of the write views. Each
    # non-time accessor includes the original sampled poses, mesh and skin.
    old, old_blob = load(parent)
    new, new_blob = load(destination)
    max_phase_error = 0.0
    for i in range(len(old['accessors'])):
        before, after = accessor(old, old_blob, i, decoded=False), accessor(new, new_blob, i, decoded=False)
        if i in inputs:
            phase = (before.astype(float) * 30 - 1) / 90
            max_phase_error = max(max_phase_error, float(abs(after.astype(float)/seconds - phase).max()))
            if after[0, 0] != 0 or after[-1, 0] != seconds or not (after[1:] > after[:-1]).all():
                raise ValueError('Stored key times do not span the requested positive interval.')
        elif before.tobytes() != after.tobytes():
            raise ValueError(f'Non-time accessor {i} changed.')
    if new['animations'] != old['animations'] or max_phase_error > 1e-6:
        raise ValueError('Animation channel bindings or normalized key phase changed.')
    output_sha = sha(destination)
    if output_sha != variant['timed'][seconds]:
        raise ValueError('Timed GLB differs from the selected versioned fixture.')
    return dict(status='PASS', build_id=build_id(recipe), glb_sha256=output_sha,
                parent_glb_sha256=variant['parent'], duration_s=seconds, channels=len(animation['channels']),
                time_accessors=inputs, unchanged_accessors=len(old['accessors']) - len(inputs),
                max_normalized_phase_error=max_phase_error, review_poses=review_poses(Clip(new, new_blob), seconds))
