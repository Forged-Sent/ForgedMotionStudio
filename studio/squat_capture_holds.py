"""Replay adjacent identical source images to distinguish true holds from stale captures."""
import hashlib
from io import BytesIO

from PIL import Image

from squat_portable import SHAPE_SCREEN


def scene_digest(path, *, canvas=False):
    size = SHAPE_SCREEN['image_size']
    with Image.open(path) as image:
        if image.size != (size, size):
            raise ValueError(f'Expected a {size} px square camera image.')
        scene = image.crop((0, 0, size, size - SHAPE_SCREEN['caption_rows']))
        if canvas and ('A' not in scene.getbands() or scene.getchannel('A').getextrema() != (255, 255)):
            raise ValueError('The independent camera render contains transparent pixels.')
        return hashlib.sha256(scene.convert('RGB').tobytes()).hexdigest()


def verify_repeated_captures(folder, view, count, render):
    images = folder / ('frames-' + view)
    sequence = hashlib.sha256()
    digests = []
    for i in range(count):
        png = (images / f'{i:04d}.png').read_bytes()
        sequence.update(png)
        digests.append(scene_digest(BytesIO(png)))
    repeats = [i for i in range(count) if digests[i - 1] == digests[i]]
    frames = sorted(set(repeats) | {(i - 1) % count for i in repeats})
    rows = []
    if frames:
        # Start a fresh renderer and seek in reverse order, independently of
        # the original ascending screenshot sequence. Read the canvas itself.
        render(view, frames[::-1])
        for i in frames:
            path = folder / ('hold-check-' + view) / f'{i:04d}.png'
            rows.append(dict(frame=i, capture_rgb_sha256=digests[i], canvas_rgb_sha256=scene_digest(path, canvas=True)))
    failed = [r['frame'] for r in rows if r['capture_rgb_sha256'] != r['canvas_rgb_sha256']]
    return dict(status='FAIL' if failed else 'PASS', frames=count, repeated_at=repeats,
                replayed=rows, failed_frames=failed, png_sequence_sha256=sequence.hexdigest())
