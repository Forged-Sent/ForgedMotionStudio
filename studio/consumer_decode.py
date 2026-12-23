"""Reproduce the decoded YUV frame sequence at the movie's own integer timestamps."""

import re
import subprocess

from squat_portable import digest, encoded, require


# MP4 SHA-256 -> independently measured fms-decoded-timeline/1 SHA-256.
# See ASTRA63-FNS-CONSUMER-READY.md for the raw-frame replay. These pins
# authorize no source, mapping, geometry, review decision or distribution.
TIMELINES = {
    '7d62798d510ef0779ffaffb66e8a1513121d7eb517e7104b2bdc0a58025a9faf':
        '4440acbcae62becf57a4ede4c95cb58de30463792aea203d553aff1c947a7842',
    '950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2':
        'cd815abffed7838b800de847ad5d460c4cf4d6edd27d21eecaab045d265b3630',
    '755646a15328df723304a6349fd2c5ee36bda2073ad73407bbec93247dd5ec0f':
        '2e43f8726ecf6b94452e74a7d02dad5a0917fc016b147d6b311d148677e2e764',
    'c13fc4652ff2b55db9c785f9e9e256bbd12645caa5b053b5cd8ce5fc242809b2':
        '455b8612afbed9a85a52ace752c0da88224aed9170afdd6f2903b79e43c8a2ef',
    '022cc3de1456a72c4c7c1710950711acf7121d8e7ec1acc4a7d7bb0866af0d57':
        'b341cdc179b77909e59811172f41b07ccc6fd84c3dd51a96e3faeaf8fb010bc1',
}


def frame_rows(raw, view, clock):
    """Compare rawvideo packets to the separately checked FFprobe clock, without rounding."""
    width, height = view['width'], view['height']
    ticks = clock['ticks_per_frame']
    headers = {'#format': 'frame checksums', '#version': '2', '#hash': 'SHA256',
               '#tb 0': clock['time_base'], '#media_type 0': 'video', '#codec_id 0': 'rawvideo',
               '#dimensions 0': f'{width}x{height}'}
    rows = []
    for line in raw.decode('ascii').splitlines():
        if line.startswith('#'):
            key, _, value = line.partition(': ')
            if key in ('#software', '#sar 0') or line.startswith('#stream#,'):
                continue
            require(key in headers and not rows and headers.pop(key) == value, 'Unexpected framehash header')
            continue
        index = len(rows)
        values = [item.strip() for item in line.split(',')]
        pts = ticks * index
        # DTS here is the output raw frame's time, not the compressed packet's decode order.
        require(not headers and index < view['frames'] and len(values) == 6
                and values[:5] == ['0', str(pts), str(pts), str(ticks), str(width * height * 3 // 2)]
                and re.fullmatch('[0-9a-f]{64}', values[5]), f'Invalid decoded packet at frame {index}')
        rows.append([pts, ticks, values[5]])
    require(not headers and len(rows) == view['frames'], 'Incomplete decoded frame table')
    return rows


def registered_timeline(checksum):
    """An offline reopen still needs a current pin. Only a probe measures the frames again."""
    pin = TIMELINES.get(checksum)
    require(isinstance(pin, str) and re.fullmatch('[0-9a-f]{64}', pin), 'Unregistered decoded film timeline')
    return pin


def decoded_timeline(video, view, clock, *, audit=False):
    """Run only on a verified source. Local audit can measure a new film but cannot register it."""
    checksum = digest(video)
    expected = None if audit and checksum not in TIMELINES else registered_timeline(checksum)
    result = subprocess.run([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-copyts', '-f', 'mov', '-i', 'pipe:0',
        '-map', '0:v:0', '-fps_mode', 'passthrough', '-enc_time_base', 'demux',
        '-c:v', 'rawvideo', '-pix_fmt', 'yuv420p', '-f', 'framehash', '-hash', 'sha256', 'pipe:1',
    ], input=video, capture_output=True, timeout=30, check=True)
    require(not result.stderr, 'Error decoding the full movie')
    rows = frame_rows(result.stdout, view, clock)
    table = dict(schema='fms-decoded-timeline/1', video_sha256=checksum, width=view['width'],
                 height=view['height'], pixel_format='yuv420p', time_base=clock['time_base'], frames=rows)
    measured = digest(encoded(table))
    require(expected is None or measured == expected, 'Decoded frames differ from the registered timeline')
    return dict(sha256=measured, registered=expected is not None, timeline=table)
