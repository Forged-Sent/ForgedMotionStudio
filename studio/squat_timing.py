"""Author an exact rep duration from the keyed MPFB contact export."""
import struct
import hashlib
import json

PARENT_SHA = 'f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97'
MODEL = 'squat-technical.glb'
DURATIONS = (3, 4)


def recipe_for(seconds):
    if type(seconds) is not int or seconds not in DURATIONS:
        raise ValueError('Choose a supported rep duration of 3 or 4 seconds.')
    return dict(schema='fms-squat-timing/1', variation='air-squat', duration_s=seconds,
                source_glb_sha256=PARENT_SHA, source_fixture='mpfb-low-arm-contact',
                mapping='First standing key at zero; last standing key at rep duration. Uniform key spacing.')


def build_id(recipe):
    return hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def write_timed(parent, recipe, destination):
    from heatsy_gltf import accessor, load, save
    from squat_contact import sha
    seconds = recipe['duration_s']
    if recipe != recipe_for(seconds) or sha(parent) != PARENT_SHA:
        raise ValueError('Requires the recorded MPFB low-arm source and supported timing recipe.')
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
    return dict(status='PASS', build_id=build_id(recipe), glb_sha256=sha(destination),
                parent_glb_sha256=PARENT_SHA, duration_s=seconds, channels=len(animation['channels']),
                time_accessors=inputs, unchanged_accessors=len(old['accessors']) - len(inputs),
                max_normalized_phase_error=max_phase_error)
