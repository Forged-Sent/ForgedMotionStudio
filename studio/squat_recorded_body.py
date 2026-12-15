"""Compare every decoded camera frame with landmarks and skin from the timed GLB."""
import subprocess

import numpy as np

from squat_contact import Clip, body, load, posed_vertices, sha
from squat_capture_holds import verify_repeated_captures
from squat_encoded_captures import replay_encode
from squat_portable import LOCAL_MOTION_SCHEMA, MOTION_SCREEN, PHASE_FOREGROUND_RED, RECORDING_SCHEMA, SHAPE_SCREEN
from squat_recorded_motion import LocalMotion
from squat_recorded_shape import SIZE, disagreements, silhouette
from squat_timing import MODEL


# The three capture cameras in viewer.js use a square 35-degree perspective
# and look at (0, .85, 0). A changed camera must pass independent projection.
EYES = {'front': (0, 1, 3.6), 'side': (3.6, 1, 0), 'three': (2.4, 1.3, 2.8)}
SEGMENTS = {'torso': ('root', 'neck01')}
for side in ('L', 'R'):
    SEGMENTS['upper_arm.' + side] = ('upperarm01.' + side, 'lowerarm01.' + side)
    SEGMENTS['thigh.' + side] = ('upperleg01.' + side, 'lowerleg01.' + side)
    SEGMENTS['shin.' + side] = ('lowerleg01.' + side, 'foot.' + side)

FPS = 30
# Per-channel contrast in the decoded 8-bit image, relative to the backdrop
# on the same scanline. A skinned limb must be visible at every segment midpoint.
MIN_CONTRAST = 20


def segment_midpoints(world, segments):
    heads = {joint: np.asarray(world[joint])[:3, 3] for pair in segments for joint in pair}
    return [(heads[a] + heads[b]) / 2 for a, b in segments]


def frame_landmarks(model):
    clip = Clip(*load(model))
    segments = [(clip.by_name[a], clip.by_name[b]) for a, b in SEGMENTS.values()]
    return np.array([segment_midpoints(clip.world(i / FPS), segments)
                     for i in range(round(clip.duration * FPS))])


def image_coordinates(points, view):
    eye = np.array(EYES[view])
    forward = np.array([0, .85, 0]) - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    relative = points - eye
    depth = relative @ forward
    if np.any(depth <= 0):
        raise ValueError(f'A body landmark is behind the {view} camera.')
    scale = (SIZE / 2) / np.tan(np.radians(35 / 2)) / depth
    image = np.stack((relative @ right, -(relative @ up)), axis=-1)
    pixels = SIZE / 2 + image * scale[..., None]
    if not np.isfinite(pixels).all() or pixels.min() < 1 or pixels.max() >= SIZE - 1:
        raise ValueError(f'The projected body extends outside the {view} frame.')
    return pixels


def projected(points, view):
    return np.rint(image_coordinates(points, view)).astype(int)


def check_camera(video, pixels, masks=None):
    # Keep a bounded window of red samples. The decoded video is independent of
    # the Chromium screenshots already used by the encoder's PSNR check.
    frame_bytes = SIZE * SIZE * 3
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-i', str(video), '-map', '0:v:0',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    weakest = None
    failed_frames = []
    shape = dict(frames=0, maximum_missing_patches=0, maximum_extra_patches=0, first_failure=None)
    phase_costs = dict(previous=0, authored=0, following=0)
    motion = LocalMotion(masks) if masks is not None else None
    with subprocess.Popen(args, stdout=subprocess.PIPE) as decoder:
        for i, samples in enumerate(pixels):
            data = decoder.stdout.read(frame_bytes)
            if len(data) != frame_bytes:
                raise ValueError(f'{video.name} has an incomplete decoded frame at {i}.')
            frame = np.frombuffer(data, np.uint8).reshape(SIZE, SIZE, 3)
            scores = []
            for x, y in samples:
                body = np.median(frame[y-1:y+2, x-1:x+2], axis=(0, 1))
                background = np.median(frame[y, -24:-8], axis=0)
                scores.append(float(np.max(np.abs(body - background))))
            minimum = min(scores)
            mismatch = False
            if masks is not None:
                motion.sample(i, frame)
                expected = np.unpackbits(masks[i]).reshape(SIZE, SIZE).view(bool)
                missing, extra = disagreements(frame, expected)
                # Grid and lighting errors are common to all three comparisons.
                # Use identical decoded pixels throughout the cyclic sequence.
                rows = SIZE - SHAPE_SCREEN['caption_rows']
                foreground = frame[:rows, :, 0] >= PHASE_FOREGROUND_RED
                phase_costs['authored'] += int(np.count_nonzero(foreground != expected[:rows]))
                for name, offset in [('previous', -1), ('following', 1)]:
                    adjacent = masks[(i + offset) % len(masks)]
                    outline = np.unpackbits(adjacent).reshape(SIZE, SIZE)[:rows]
                    phase_costs[name] += int(np.count_nonzero(foreground != outline))
                shape['frames'] += 1
                for kind, patches in [('missing', missing), ('extra', extra)]:
                    count = int(np.count_nonzero(patches))
                    key = 'maximum_' + kind + '_patches'
                    shape[key] = max(shape[key], count)
                    if count:
                        mismatch = True
                        if shape['first_failure'] is None:
                            y, x = np.argwhere(patches)[0]
                            shape['first_failure'] = dict(frame=i, kind=kind, x=int(x), y=int(y))
            if minimum <= MIN_CONTRAST or mismatch:
                failed_frames.append(i)
            if weakest is None or minimum < weakest['contrast']:
                weakest = dict(frame=i, landmark=list(SEGMENTS)[scores.index(minimum)], contrast=minimum)
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError(f'{video.name} differs from the expected decoded frame count or format.')
    report = dict(video_sha256=sha(video), frames=len(pixels), failed_frames=failed_frames, weakest=weakest)
    if masks is not None:
        report['silhouette'] = shape
        report['local_motion'] = motion.finish()
        aligned = phase_costs['authored'] < min(phase_costs['previous'], phase_costs['following'])
        report['phase_alignment'] = dict(status='PASS' if aligned else 'FAIL',
            foreground_red_at_least=PHASE_FOREGROUND_RED, different_pixels=phase_costs)
    return report


def recorded_body(folder, render_held=None, encode_replays=None):
    model = folder/MODEL
    model_sha = sha(model)
    gltf, blob = load(model)
    clip = Clip(gltf, blob)
    skin = body(gltf, blob)
    segments = [(clip.by_name[a], clip.by_name[b]) for a, b in SEGMENTS.values()]
    points = []
    masks = {view: [] for view in EYES}
    for i in range(round(clip.duration * FPS)):
        world = clip.world(i / FPS)
        points.append(segment_midpoints(world, segments))
        vertices = posed_vertices(skin, world)
        for view in EYES:
            outline = silhouette(image_coordinates(vertices, view), skin['tri'])
            masks[view].append(np.packbits(outline))
    cameras = {}
    for view in EYES:
        filename = 'squat-technical.mp4' if view == 'three' else view + '.mp4'
        cameras[view] = check_camera(folder/filename, projected(np.asarray(points), view), masks[view])
        if render_held is not None:
            camera = cameras[view]
            holds = verify_repeated_captures(folder, view, len(points), render_held)
            replay = (encode_replays[view] if encode_replays is not None else
                      replay_encode(folder/('frames-' + view), FPS, len(points)))
            if replay['png_sequence_sha256'] != holds['png_sequence_sha256']:
                raise ValueError(f'The {view} source captures changed during recording verification. Rebuild the recipe.')
            camera.update(capture_holds=holds, encode_replay=replay)
    if sha(model) != model_sha:
        raise ValueError('Timed model changed during the recorded silhouette check.')
    return dict(schema=RECORDING_SCHEMA if render_held is not None else LOCAL_MOTION_SCHEMA,
                glb_sha256=model_sha, fps=FPS, landmarks=list(SEGMENTS),
                minimum_contrast=MIN_CONTRAST, silhouette_screen=SHAPE_SCREEN,
                local_motion_screen=MOTION_SCREEN, cameras=cameras)
