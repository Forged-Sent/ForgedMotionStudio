"""Endpoint-inclusive slow side comparison for a sealed local motion diagnostic.

The normal recording omits the final key and can miss an entire contact.
Keep its original clock, inspect exactly those frame times, then render the
independently sampled geometry clock once, including the terminal pose.
"""

import argparse
import json
import re
import subprocess

from add_exercise import folder
from animation_recipe import ROOT, fingerprint, verify_file
from animation_recipe_archive import read_members
from motion_clip_build import SUBDIVISIONS
from motion_clip_geometry import contact_views
from motion_clip_review import TOOLS, capture_archive, check_contacts, check_source, media, read
from motion_clips import FPS, PROFILES, write
from squat_portable import MAX_BYTES, fields, require


RATE = FPS * SUBDIVISIONS * 2


def sample_clock(source, geometry):
    """Bind each displayed pose to the signed gaps and full surface checks."""
    original, target = source['samples'], geometry['samples']
    require(len(original) == len(target) and 1 < len(target) <= 4096 and
            (len(target)-1) % (RATE // FPS) == 0, 'Incomplete reel clock')
    events = {t: name for name, t in contact_views(original).items()}
    require(len(events) == len(contact_views(original)), 'Ambiguous contact frames')
    rows = []
    for i, (src, dest) in enumerate(zip(original, target, strict=True)):
        t = i / RATE
        fields(src, time_s=t)
        fields(dest, time_s=t)
        supports = dest['supports']
        rows.append(dict(index=i, time_s=t, event=events.get(t),
                         source_flight=src['flight'], source_gaps_m=src['gaps_m'],
                         mpfb_flight=dest['flight'], supports=supports,
                         stance_pass=all(p['passed'] for p in supports.values()),
                         strain=dest['strain'], foot_strain=dest['foot_strain']))
    return rows


def coverage(rows):
    """Summarize only displayed frames. Never concatenate endpoint and start."""
    require(len(rows) > 0, 'No recording samples')
    return dict(frames=len(rows), indices=[r['index'] for r in rows],
                events={r['event']: i for i, r in enumerate(rows) if r['event']},
                last_pose_s=rows[-1]['time_s'],
                strain_failures=sum(not r['strain']['passed'] for r in rows),
                maximum=max(r['strain']['maximum'] for r in rows),
                minimum=min(r['strain']['minimum'] for r in rows),
                collapses=sum(r['strain']['triangles_below_tenth_area'] for r in rows),
                stance_failures=sum(not r['stance_pass'] for r in rows),
                max_drift_m=max(p['drift_m'] or 0. for r in rows for p in r['supports'].values()),
                floor_min_m=min(p['lowest_m'] for r in rows for p in r['supports'].values()))


def movie(dest, pixels, browser, job):
    count = len(job['times'])
    inputs = []
    for name in ('source', 'mpfb'):
        group = f'{name}-{pixels}'
        capture = browser['captures'][group]
        fields(capture, pixels=pixels)
        fields(capture['info'], source=name == 'source', playback=False,
               source_sha256=job['source_sha256'], motion_sha256=job['motion_sha256'],
               clip=job['clip'] if name == 'source' else job['variation'])
        frames = capture['frames']
        require(len(frames) == count and len(set(frames)) >= count*.9, 'Missing reel frames')
        for i, digest in enumerate(frames):
            path = dest / group / f'{i:04d}.png'
            fields(fingerprint(path), sha256=digest)
            with path.open('rb') as stream:
                header = stream.read(24)
            require(header.startswith(b'\x89PNG\r\n\x1a\n') and
                    header[16:] == pixels.to_bytes(4, 'big') * 2, 'Wrong reel image')
        inputs.extend(['-framerate', str(FPS), '-i', group + '/%04d.png'])

    def run(command, *args):
        return subprocess.check_output([command, '-v', 'error', *args], cwd=dest, timeout=240, text=True)

    file, stats = f'side-{pixels}.mp4', f'psnr-{pixels}.txt'
    stack = 'hstack=inputs=2:shortest=1'
    run('ffmpeg', '-n', *inputs, '-filter_complex', stack, '-an', '-c:v', 'libx264',
        '-threads', '1', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', file)
    probe = json.loads(run('ffprobe', '-show_streams', '-show_frames', '-of', 'json', file))
    stream, = probe['streams']
    fields(stream, codec_name='h264', width=2*pixels, height=pixels, avg_frame_rate=f'{FPS}/1')
    require(len(probe['frames']) == count and
            all(abs(float(row['pts_time']) - i/FPS) < 1e-6 for i, row in enumerate(probe['frames'])),
            'Decoded video clock differs')
    run('ffmpeg', '-i', file, *inputs, '-filter_complex',
        f'[1:v][2:v]{stack}[ref];[0:v][ref]psnr=stats_file={stats}', '-f', 'null', '-')
    scores = re.findall(r'psnr_avg:([\d.]+|inf)', (dest / stats).read_text())
    quality = [100. if v == 'inf' else float(v) for v in scores]
    require(len(quality) == count and min(quality) >= 34, 'Decoded frames differ from captures')
    return dict(file=fingerprint(dest / file, dest), pixels_per_view=pixels, frames=count,
                min_decoded_psnr_db=min(quality), scores=fingerprint(dest / stats, dest))


def render(dest, review, expected):
    key = review.name
    tools = [fingerprint(ROOT / name) for name in (*TOOLS, 'studio/motion_clip_reel.py',
                                                   'studio/motion_clip_reel.mjs')]
    require(re.fullmatch('[a-f0-9]{64}', expected or ''), 'Independent ZIP hash required')
    with (review / 'diagnostic.zip').open('rb') as stream:
        recipe, members = read_members(stream.read(MAX_BYTES + 1), key, expected)
    fields(recipe['review'], engineering='BLOCKED', public_ready=False)
    fields(recipe, tools=tools[:-2])
    for name in ('diagnostic.glb', 'geometry.json', 'source.json', 'retarget.json', 'browser.json',
                 'parity-samples.json', 'preview.mp4'):
        path = review / name
        require(members[path.relative_to(ROOT).as_posix()] == path.read_bytes(), 'Changed recording input ' + name)
    source, geometry = read(review / 'source.json'), read(review / 'geometry.json')
    check_source(source, PROFILES[key])
    check_contacts(geometry, source, source['profile'], read(review / 'retarget.json')['solve']['scale'])
    fields(fingerprint(review / 'diagnostic.glb'), sha256=geometry['glb_sha256'])
    rows = sample_clock(source, geometry)
    regular = rows[:-1:RATE//FPS]
    browser = read(review / 'browser.json')
    shots = media(review, browser, len(regular))
    fields(recipe, capture_archive=capture_archive(review, shots, browser['video']['frame_hashes'],
                                                   False, browser['mobile_video']))
    job = dict(variation=key, review=review.parent.name, glb_sha256=geometry['glb_sha256'],
               source_sha256=source['source']['sha256'], motion_sha256=source['normalized']['sha256'],
               clip=source['profile']['clip'], times=[r['time_s'] for r in rows], rate_hz=RATE)
    dest.mkdir(parents=True)
    write(dest / 'reel-input.json', job)
    pin = fingerprint(dest / 'reel-input.json', dest)
    subprocess.run(['node', 'studio/motion_clip_reel.mjs', str(dest), pin['sha256']],
                   cwd=ROOT, check=True, timeout=900)
    receipt = read(dest / 'reel-browser.json')
    fields(receipt, inputs_sha256=pin['sha256'], errors=[])
    movies = [movie(dest, width, receipt, job) for width in (320, 960)]
    verify_file(pin, dest)
    for ref in tools:
        verify_file(ref, ROOT)
    archive = fingerprint(review / 'diagnostic.zip')
    fields(archive, sha256=expected)
    original = [fingerprint(review / browser[k]['file']) for k in ('video', 'mobile_video')]
    for video, k in zip(original, ('video', 'mobile_video'), strict=True):
        fields(video, sha256=browser[k]['sha256'])
    report = dict(schema='fms-contact-reel/1', variation=key, archive=archive, tools=tools,
                  inputs=pin, browser=fingerprint(dest / 'reel-browser.json', dest), fps=FPS,
                  playback_speed=FPS/RATE, left='source', right='mpfb', single_play=True,
                  regular=dict(movies=original, **coverage(regular)), slow=dict(movies=movies, **coverage(rows)),
                  samples=rows, source_seam_m=source['evidence']['loop_surface_m'],
                  mpfb_seam_m=geometry['loop_surface_m'], contact_pass=geometry['contact_pass'],
                  rights=recipe['source_rights'], engineering='BLOCKED', eligible_for_assessment=False,
                  movement_approved=False, public_ready=False)
    write(dest / 'reel.json', report)
    print(key, coverage(regular), 'slow frames', len(rows), 'events', report['slow']['events'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--review', required=True)
    parser.add_argument('--archive-sha256', required=True)
    args = parser.parse_args()
    render(folder(args.run, args.variation), folder(args.review, args.variation), args.archive_sha256)
    raise SystemExit(2)
