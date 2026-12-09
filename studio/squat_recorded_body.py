"""Check that the timed model is visible in every decoded Studio camera frame."""
import subprocess

import numpy as np

from squat_contact import Clip, load, sha
from squat_timing import MODEL


# The three capture cameras in viewer.js use a square 35-degree perspective
# and look at (0, .85, 0). A changed camera must pass independent projection.
EYES = {'front': (0, 1, 3.6), 'side': (3.6, 1, 0), 'three': (2.4, 1.3, 2.8)}
SEGMENTS = {'torso': ('root', 'neck01')}
for side in ('L', 'R'):
    SEGMENTS['upper_arm.' + side] = ('upperarm01.' + side, 'lowerarm01.' + side)
    SEGMENTS['thigh.' + side] = ('upperleg01.' + side, 'lowerleg01.' + side)
    SEGMENTS['shin.' + side] = ('lowerleg01.' + side, 'foot.' + side)

SIZE = 512
FPS = 30
# Per-channel contrast in the decoded 8-bit image, relative to the backdrop
# on the same scanline. A skinned limb must be visible at every segment midpoint.
MIN_CONTRAST = 20


def frame_landmarks(model):
    clip = Clip(*load(model))
    segments = [(clip.by_name[a], clip.by_name[b]) for a, b in SEGMENTS.values()]
    frames = []
    for i in range(round(clip.duration * FPS)):
        world = clip.world(i / FPS)
        heads = {joint: np.asarray(world[joint])[:3, 3] for pair in segments for joint in pair}
        frames.append([(heads[a] + heads[b]) / 2 for a, b in segments])
    return np.asarray(frames)


def projected(points, view):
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
    pixels = np.rint(SIZE / 2 + image * scale[..., None]).astype(int)
    if pixels.min() < 1 or pixels.max() >= SIZE - 1:
        raise ValueError(f'A body landmark is outside the {view} frame.')
    return pixels


def check_camera(video, pixels):
    # Keep memory bounded to one frame. The decoded video is independent of
    # the Chromium screenshots already used by the encoder's PSNR check.
    frame_bytes = SIZE * SIZE * 3
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-i', str(video), '-map', '0:v:0',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    weakest = None
    failed_frames = []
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
            if minimum <= MIN_CONTRAST:
                failed_frames.append(i)
            if weakest is None or minimum < weakest['contrast']:
                weakest = dict(frame=i, landmark=list(SEGMENTS)[scores.index(minimum)], contrast=minimum)
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError(f'{video.name} differs from the expected decoded frame count or format.')
    return dict(video_sha256=sha(video), frames=len(pixels), failed_frames=failed_frames, weakest=weakest)


def recorded_body(folder):
    points = frame_landmarks(folder/MODEL)
    cameras = {}
    for view in EYES:
        filename = 'squat-technical.mp4' if view == 'three' else view + '.mp4'
        cameras[view] = check_camera(folder/filename, projected(points, view))
    return dict(schema='fms-recorded-body/1', fps=FPS, landmarks=list(SEGMENTS),
                minimum_contrast=MIN_CONTRAST, cameras=cameras)
