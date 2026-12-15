"""Reproduce a timed MP4 from the exact numbered PNGs, using a separate FFmpeg input."""
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build import H264_OUTPUT, sha


def replay_encode(images, fps, count):
    # Supply each complete PNG to the pipe in authored order. The digest covers
    # exactly the input bytes delivered to this second encoder invocation.
    sequence = hashlib.sha256()
    with TemporaryDirectory(dir=images.parent) as scratch:
        video = Path(scratch)/'replay.mp4'
        args = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'image2pipe', '-framerate', str(fps),
                '-c:v', 'png', '-i', 'pipe:0', '-frames:v', str(count), *H264_OUTPUT, str(video)]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as process:
            with process.stdin as stream:
                for i in range(count):
                    data = (images/f'{i:04d}.png').read_bytes()
                    stream.write(data)
                    sequence.update(data)
            if process.wait():
                raise ValueError(f'Could not reproduce the MP4 from {images.name}.')
        return dict(frames=count, png_sequence_sha256=sequence.hexdigest(), mp4_sha256=sha(video))
