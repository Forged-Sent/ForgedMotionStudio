"""Seal or recheck a local diagnostic. No exercise registration or approval path."""

import argparse
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from animation_recipe import ROOT, SCHEMA, fingerprint, verify_file
from animation_recipe_archive import digest, package, read_members
from heatsy_gltf import load
from motion_clip_build import SUBDIVISIONS, build, build_folder
from motion_clip_contacts import floor_summary, phase_audit
from motion_clip_geometry import (FLOOR_BAND_M, SLIP_LIMIT_M, SLIP_SUBSTEPS, check_source_samples,
                                  contact_views, motion_range, parity_indices,
                                  pattern_evidence, phases, source_evidence, support_passes, support_summary)
from motion_clip_rig import ATHLETE, BODY_NOTICE, EXPORT_NOTICE, MAPPING_SHA, RIG, SEGMENTS
from motion_clips import (FPS, NOTICE, OUTPUT, PROFILES, candidate, directory, encoded, inventory_inputs,
                          selected, write)
from squat_portable import MAX_BYTES, fields, json_record, require
from squat_review_archive import archive_bytes


TOOLS = ('studio/motion_clips.py', 'studio/motion_clip_build.py', 'studio/motion_clip_rig.py',
         'studio/motion_clip_support.py', 'studio/motion_clip_distal.py', 'studio/motion_clip_flight.py',
         'studio/motion_clip_landing.py', 'studio/motion_clip_planted.py', 'studio/motion_clip_toe_roll.py',
         'studio/motion_clip_distal_fit.py',
         'studio/motion_clip_wrist_fit.py', 'studio/motion_clip_shoulder.py',
         'studio/motion_clip_surface.py', 'studio/motion_clip_strain.py', 'studio/motion_clip_elbow.py',
         'studio/motion_clip_crease.py', 'studio/motion_clip_corrective.py', 'studio/motion_clip_shapes.py',
         'studio/hand_reusable.py', 'studio/hand_reusable_export.py',
         'studio/hand_deformation_lab.py', 'studio/hand_grip_rig.py',
         'studio/motion_clip_geometry.py', 'studio/motion_clip_contacts.py',
         'studio/motion_clip_native.py', 'studio/motion_clip_capture.mjs',
         'studio/squat_portable.py', 'studio/squat_review_archive.py',
         'studio/motion_clip_view.js', 'studio/motion_clip_view.html', 'studio/motion_clip_review.py',
         'studio/exercise_research.py', 'reference-library/tools/build.py',
         'studio/animation_recipe.py', 'studio/animation_recipe_archive.py',
         'studio/locomotion.py', 'studio/carry_geometry.py', 'studio/carry_native.py',
         'studio/hand_capabilities_validate.py', 'studio/hand_cycle_validate.py', 'studio/hand_lab_export.py',
         'studio/athlete_appearance.js', 'studio/review/packet.js', 'studio/hand_grip_motion_native.py',
         'studio/heatsy_gltf.py', 'studio/validate_gltf.mjs', 'pipeline/motion.py', 'pipeline/qa_glb.py',
         'pipeline/asset_library.py', 'package-lock.json')
LIMIT = 1e-5
BLENDER = ROOT / 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'


def read(path):
    return json_record(path.read_bytes())


def bounded(value):
    return type(value) in (int, float) and 0 <= value < LIMIT


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def check_slip(trace, surfaces, last, rate, vertices=70325):
    """Check the independent contact trace, including failed and absent patches."""
    samples = last * SLIP_SUBSTEPS // 2 + 1
    fields(trace, rate_hz=rate * SLIP_SUBSTEPS, samples=samples)
    require(set(trace['patches']) == set(surfaces), 'Missing slip trace')
    passed = True
    for patch in trace['patches'].values():
        active, failed = patch['in_band_samples'], patch['failed_samples']
        require(type(active) is int and type(failed) is int and 0 <= failed <= active <= samples,
                'Invalid slip coverage')
        peak, vertex = patch['peak_m'], patch['vertex']
        entry, end = patch['entered_at'], patch['peaked_at']
        if active:
            require(finite(peak) and peak >= 0 and (peak > SLIP_LIMIT_M) == bool(failed)
                    and type(vertex) is int and 0 <= vertex < vertices and type(entry) is type(end) is int
                    and 0 <= entry <= end < samples and end - entry < active and (not peak or entry < end),
                    'Invalid slip witness')
        else:
            require(all(v is None for v in (peak, vertex, entry, end)), 'Unexpected slip witness')
        fields(patch, passed=active > 0 and failed == 0)
        passed &= patch['passed']
    return passed


def check_dense(trace, policy, rows, extra, original=None, scale=1.):
    """Cross-check the sparse and dense decodes, then rebuild all phase runs."""
    rate = FPS * SUBDIVISIONS
    gaps = trace['gaps_m']
    source = original is None
    slip = check_slip(trace, gaps, len(rows) - 1, rate, 7399 if source else 70325)
    audit = phase_audit(policy, gaps, trace['samples'], original, scale)
    for name, patch in trace['patches'].items():
        # A penetrated patch may still have in-band vertices. A completely
        # clear patch cannot sustain a slip witness, even for one tick.
        heights = gaps[name]
        active = patch['in_band_samples']
        require(sum(abs(y) <= FLOOR_BAND_M for y in heights) <= active <=
                sum(y <= FLOOR_BAND_M for y in heights), 'Slip and floor coverage disagree')
        if active:
            interval = heights[patch['entered_at']:patch['peaked_at'] + 1]
            require(max(interval) <= FLOOR_BAND_M, 'Slip trace crosses a gap in support')
    for row in rows + extra:
        tick = round(row['time_s'] * trace['rate_hz'])
        # Reconstruct the same base time plus offset used by source_plan.
        # One division of the summed ticks can differ by one float ULP.
        index, offset = divmod(tick, SLIP_SUBSTEPS // 2)
        require(0 <= tick < trace['samples'] and
                index / (2 * rate) + offset / trace['rate_hz'] == row['time_s'],
                'Invalid floor clock')
        for key in gaps:
            y = row['gaps_m'][key] if source else row['supports'][key]['lowest_m']
            require(abs(gaps[key][tick] - y) < 1e-10, 'Dense and full-skin minima differ')
        fields(row, flight=policy == 'stance-flight' and min(g[tick] for g in gaps.values()) > FLOOR_BAND_M)
    fields(trace, phases=audit, passed=slip and audit['passed'])
    return trace['passed']


def check_source(source, profile):
    key = source['profile']['variation_id']
    require(PROFILES.get(key) == profile, 'Source and profile disagree')
    data, receipt = selected(candidate(key))
    fields(source, **receipt, normalized=dict(path='motion.json', sha256=digest(encoded(data) + b'\n')))
    rows, extras = source['samples'], source['holdouts']
    evidence = source['evidence']
    rate = FPS * SUBDIVISIONS
    check_source_samples(profile, source['bind_pelvis_m'], rows, 2 * rate)
    expected_times = [t for t, name in schedule(receipt['duration_s'], rows) if name.startswith('quarter-')]
    require([r['time_s'] for r in extras] == expected_times, 'Missing source holdout or changed clock')
    dense = check_dense(evidence['patch_slip'], profile.contact, rows, extras)
    floor = floor_summary(rows + extras, profile.contact)
    expected = source_evidence(rows, profile)
    expected['contact_pass'] &= dense and floor['passed'] and all(
        r['body_min_m'] >= -FLOOR_BAND_M for r in extras)
    fields(evidence, **expected, floor=floor)


def check_contacts(geometry, source, profile, scale):
    """Require actual named witnesses, including missing-support failures."""
    rows = geometry['samples']
    surfaces = profile['required_surfaces']

    def check_row(row, src, previous):
        gaps = src['gaps_m']
        require(set(gaps) == set(surfaces) == set(row['supports']) and all(map(finite, gaps.values()))
                and finite(row['body_min_m']) and finite(src['body_min_m']), 'Missing contact measurement')
        flight = profile['contact'] == 'stance-flight' and min(gaps.values()) > FLOOR_BAND_M
        clearance = min(gaps.values()) if flight else 0.
        fields(src, flight=flight, clearance_m=clearance, time_s=row['time_s'])
        for support in row['supports'].values():
            require(isinstance(support, dict), 'Missing support')
            gap, drift, step = (support[k] for k in ('lowest_m', 'drift_m', 'contact_step_m'))
            require(finite(gap) and type(support['witness']) is int and 0 <= support['witness'] < 70325
                    and (drift is None if flight else finite(drift) and drift >= 0)
                    and (step is None if flight or not previous else finite(step) and step >= 0),
                    'Missing or invalid support witness')
            expected = clearance * scale
            continuous = support.get('continuous_drift_m')
            count, witness = support.get('in_band_vertices', 0), support.get('continuous_witness')
            require(type(count) is int and 0 <= count <= 70325 and
                    (count > 0) == (not flight and abs(gap) <= FLOOR_BAND_M) and
                    (finite(continuous) and continuous >= 0 and type(witness) is int and 0 <= witness < 70325
                     if count else continuous is None and witness is None), 'Invalid continuous patch witness')
            fields(support, expected_floor=not flight, expected_height_m=expected,
                   passed=support_passes(gap, expected, not flight, drift, step, continuous))
        strain = row['strain']
        fields(strain, passed=(strain['minimum'] >= .5 and strain['maximum'] <= 2
                              and strain['triangles_below_tenth_area'] == 0))
        return not flight

    previous = False
    for row, src in zip(rows, source['samples'], strict=True):
        previous = check_row(row, src, previous)
    extra_pass = True
    extras = geometry['holdouts']
    rate = FPS * SUBDIVISIONS
    last = len(rows) - 1
    policy = profile['contact']
    slip_pass = check_dense(geometry['patch_slip'], policy, rows, extras,
                            source['evidence']['patch_slip']['gaps_m'], scale)
    floor = floor_summary(rows + extras, policy)
    between = sorted(parity_indices(last, rate, source['samples']) - {last})
    require(len(extras) == len(source['holdouts']) == len(between), 'Missing off-grid contact evidence')
    for index, row, src in zip(between, extras, source['holdouts'], strict=True):
        fields(row, after_index=index, time_s=rows[index]['time_s'] + .25 / rate)
        grounded = check_row(row, src, not source['samples'][index]['flight'])
        following = dict(rows[index+1], supports=row['next_supports'])
        check_row(following, source['samples'][index+1], grounded)
        for name, after in following['supports'].items():
            base = rows[index+1]['supports'][name]
            fields(after, lowest_m=base['lowest_m'], witness=base['witness'])
            extra_pass &= after['passed'] and row['supports'][name]['passed']
    summary = support_summary(rows, surfaces)
    low = min(row['body_min_m'] for row in rows + extras)
    fields(geometry, supports=summary, minimum_body_y_m=low, source_phases=phases(source['samples']),
           floor=floor, target_pattern=pattern_evidence(rows, policy),
           source_range=motion_range(source['samples']), target_range=motion_range(rows),
           floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M, loop_pass=bounded(geometry['loop_surface_m']),
           strain_pass=all(row['strain']['passed'] for row in rows + extras),
           contact_pass=slip_pass and extra_pass and floor['passed'] and low >= -FLOOR_BAND_M
           and all(s['failed_samples'] == 0 for s in summary.values()))


def schedule(duration, rows=()):
    rate = FPS * SUBDIVISIONS
    last = round(duration * 2 * rate)
    indices = parity_indices(last, rate, rows)
    return sorted([(i / (2 * rate), f'sample-{i}-surface.f32') for i in indices] +
                  [(i / (2 * rate) + .25 / rate, f'quarter-{i}-surface.f32') for i in indices - {last}])


def consumer(report, expected, browser=False, source=False, rows=()):
    """Bind each measured result to one exact skin, time and consumer."""
    fields(report, status='PASS', tolerance_m=LIMIT, public_ready=False,
           variation=expected['variation'], glb_sha256=expected['sha256'],
           samples_sha256=expected['samples_sha256'], motion_sha256=expected['motion_sha256'])
    prefix = 'source-' if source else ''
    vertices, joints = (7399, 66) if source else (70325, 163)
    require([(s['time'], s['surface']) for s in expected['samples']] ==
            [(time, prefix + name) for time, name in schedule(expected['duration_s'], rows)],
            'Missing endpoint or independent subframe')
    pairs = [(width, sample) for width in ((320, 960) if browser else (None,)) for sample in expected['samples']]
    require(len(report['samples']) == len(pairs), 'Incomplete parity coverage')
    for actual, (width, sample) in zip(report['samples'], pairs, strict=True):
        if browser:
            fields(actual, pixels=width)
        else:
            fields(actual, passed=True)
        require(abs(actual['time'] - sample['time']) < 1e-6 and
                actual['vertices'] == sample['vertices'] == vertices and actual['joints'] == len(sample['joints']) == joints
                and all(bounded(actual[key]) for key in ('skin_m', 'joint_m')), 'Consumer parity mismatch')


def verify_encoding(folder, video, directory='frames'):
    """Reject a stale MP4 even when its own size and checksum are consistent."""
    frames = str(folder / 'capture' / directory / '%04d.png')
    with TemporaryDirectory(dir=OUTPUT, prefix='encode-') as scratch:
        def run(*args):
            return subprocess.check_output(['ffmpeg', *args], cwd=scratch, timeout=120, text=True)
        run('-n', '-v', 'error', '-framerate', str(FPS), '-i', frames, '-an', '-c:v', 'libx264',
            '-threads', '1', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', 'preview.mp4')
        require((Path(scratch) / 'preview.mp4').read_bytes() == (folder / video['file']).read_bytes(),
                'Recording differs from retained frames')
        run('-v', 'error', '-i', 'preview.mp4', '-framerate', str(FPS), '-i', frames,
            '-filter_complex', '[0:v][1:v]psnr=stats_file=psnr.txt', '-f', 'null', '-')
        scores = re.findall(r'psnr_avg:([\d.]+|inf)', (Path(scratch) / 'psnr.txt').read_text())
        require(len(scores) == video['frames'] and min(100. if v == 'inf' else float(v) for v in scores)
                == video['min_decoded_psnr_db'], 'Recording quality differs from receipt')


def media(folder, browser, count):
    plan = read(folder / 'parity-samples.json')
    route = f"/studio/motion_clip_view.html?run={folder.parent.name}&variation={folder.name}&sha256={plan['sha256']}"
    fields(browser, errors=[], route=route)
    primary = 'side' if PROFILES[folder.name].contact == 'palm-toe-support' else 'front'
    first = plan['samples'][0]['joints']
    def excursion(sample):
        return max(abs(sample['joints'][name][1] - first[name][1]) for name in ('wrist.L', 'wrist.R', 'neck01'))
    times = {'start': 0, 'extreme': max(plan['samples'], key=excursion)['time']}
    times.update({f'q{i}': plan['duration_s'] * i / 4 for i in range(1, 5)})
    shots = {}
    for prefix, report in (('', browser), ('source-', browser['source'])):
        remaining = {f'capture/{prefix}{view}-{phase}-{pixels}.png': (view, pixels, times[phase])
                     for view in ('front', 'side', 'left', 'right', 'left-foot', 'right-foot') for pixels in (960, 320)
                     for phase in (times if view in ('front', 'side') else ('start', 'extreme'))}
        remaining.update({f'capture/{prefix}{view}-{phase}-{pixels}.png': (view, pixels, time)
                          for view in ('front', 'side', 'left-foot', 'right-foot') for pixels in (960, 320)
                          for phase, time in plan['contact_views'].items()})
        for shot in report['screenshots']:
            name = shot['path']
            require(finite(shot['time']) and remaining.pop(name, None) == (shot['view'], shot['pixels'], shot['time']),
                    'Unexpected screenshot or phase')
            verify_file(dict(path=name, sha256=shot['sha256']), folder)
            header = (folder / name).read_bytes()[:24]
            require(header.startswith(b'\x89PNG\r\n\x1a\n') and header[16:] == shot['pixels'].to_bytes(4, 'big') * 2,
                    'Wrong screenshot dimensions')
            shots[name] = fingerprint(folder / name)
        require(not remaining, 'Missing diagnostic views')
    for key, pixels, suffix in [('video', 960, ''), ('mobile_video', 320, '-320')]:
        video = browser[key]
        file, directory = f'preview{suffix}.mp4', f'frames{suffix}'
        fields(video, file=file, width=pixels, height=pixels, fps=FPS, frames=count, view=primary,
               duration_s=count / FPS, sha256=digest((folder / file).read_bytes()))
        require(video['bytes'] == (folder / file).stat().st_size and
                math.isfinite(video['min_decoded_psnr_db']) and video['min_decoded_psnr_db'] >= 34 and
                len(video['frame_hashes']) == count and len(set(video['frame_hashes'])) >= count * .9,
                'Missing or invalid recording evidence')
        for i, expected in enumerate(video['frame_hashes']):
            path = f'capture/{directory}/{i:04}.png'
            verify_file(dict(path=path, sha256=expected), folder)
            header = (folder / path).read_bytes()[:24]
            require(header.startswith(b'\x89PNG\r\n\x1a\n') and header[16:] == pixels.to_bytes(4, 'big') * 2,
                    'Recording input dimensions differ')
        require(shots[f'capture/{primary}-start-{pixels}.png']['sha256'] == video['frame_hashes'][0],
                'Recording does not start at the primary camera')
        verify_encoding(folder, video, directory)
    return shots


def replay(folder):
    """Remeasure skin and contacts from pinned inputs even if reports agree.

    The scratch build has no browser, encoder or Blender side effects. It
    must reproduce every byte supplied to those independent consumers.
    """
    with TemporaryDirectory(dir=OUTPUT, prefix='replay-') as scratch:
        fresh = Path(scratch) / folder.name
        fit = folder / 'wrist-fit.json'
        shoulder = folder / 'shoulder-fit.json'
        surface = folder / 'surface-fit.json'
        elbow = folder / 'elbow-fit.json'
        solve = read(folder / 'retarget.json')['solve']
        vertical = solve.get('rolling_fit', {}).get('crossings_only', False)
        rolling = 'rolling_fit' in solve and not vertical
        build_folder(fresh, fit if fit.exists() else None, shoulder_path=shoulder if shoulder.exists() else None,
                     surface_path=surface if surface.exists() else None, rolling_fit=rolling,
                     elbow_path=elbow if elbow.exists() else None,
                     planted_fit='planted_fit' in solve, crossings_only=vertical, toe_roll='toe_roll' in solve,
                     distal_fit='distal_fit' in solve, ease_repeat=solve.get('distal_fit', {}).get('eased_entry', False),
                     source_path=solve.get('planted_fit', {}).get('source_path', False))
        for path in sorted(fresh.iterdir()):
            require((folder / path.name).read_bytes() == path.read_bytes(),
                    'Recomputed motion evidence differs: ' + path.name)


def capture_archive(folder, shots, frame_hashes, create, mobile=None):
    """Bind full-size stills and every recording input in a second bounded ZIP.

    Generate the exact expected bytes on reopen. Never unpack an untrusted
    sidecar. The main archive retains both rigs' 320 px views and the MP4.
    """
    expected = {name: record['sha256'] for name, record in shots.items() if name.endswith('-960.png')}
    expected.update({f'capture/frames/{i:04}.png': value for i, value in enumerate(frame_hashes)})
    if mobile is not None:
        expected['preview-320.mp4'] = mobile['sha256']
        expected.update({f'capture/frames-320/{i:04}.png': h for i, h in enumerate(mobile['frame_hashes'])})
    files = {}
    remaining = MAX_BYTES
    for name, sha in expected.items():
        with (folder / name).open('rb') as stream:
            data = stream.read(remaining + 1)
        remaining -= len(data)
        require(remaining >= 0 and digest(data) == sha, 'Oversize or changed capture')
        files[name] = data
    raw = archive_bytes(files)
    require(len(raw) <= MAX_BYTES, 'Capture ZIP exceeds review limit')
    path = folder / 'captures.zip'
    if create:
        with path.open('xb') as stream:
            stream.write(raw)
    with path.open('rb') as stream:
        require(stream.read(len(raw) + 1) == raw, 'Capture ZIP differs from verified frames and stills')
    return dict(file=path.name, sha256=digest(raw), bytes=len(raw), members=len(files))


def local_recipe(folder, create=False):
    """Recompute both clocks, the rig solve and decoded surface before sealing."""
    key = folder.name
    profile = candidate(key)
    pack = PROFILES[key].pack
    replay(folder)
    data = read(folder / 'motion.json')
    dense = read(folder / 'bake.json')
    source = read(folder / 'source.json')
    fields(source, schema='fms-source-clip/2', profile=profile, normalized=fingerprint(folder / 'motion.json', folder))
    check_source(source, PROFILES[key])
    retarget = read(folder / 'retarget.json')
    fields(retarget, schema='fms-clip-retarget/2', profile=profile, public_ready=False, rig=RIG,
           body=fingerprint(ATHLETE), notice=fingerprint(BODY_NOTICE),
           bake=fingerprint(folder / 'bake.json', folder), source=fingerprint(folder / 'source.json', folder))
    fields(retarget['solve'], segments=SEGMENTS, mapping_sha256=MAPPING_SHA)
    glb = folder / 'diagnostic.glb'
    model, _ = load(glb)
    animation, = model['animations']
    fields(animation, name=key)
    motion_sha = source['normalized']['sha256']
    fields(model['asset'], copyright=EXPORT_NOTICE)
    fields(model['asset']['extras']['diagnostic'], variation=key, asset_id=profile['asset'], public_ready=False,
           source_receipt_sha256=retarget['source']['sha256'],
           constraint=profile['constraint'], source_contacts_pass=source['evidence']['contact_pass'],
           movement_approved=False, notice_sha256=profile['notice_sha256'],
           generation_state='diagnostic', source_clip=profile['clip'], source_sha256=pack.sha256,
           motion_sha256=motion_sha, motion_license='CC0-1.0',
           retarget_sha256=fingerprint(folder / 'retarget.json')['sha256'])
    model_hash = fingerprint(glb)['sha256']
    gltf = read(folder / 'diagnostic.glb.gltf.json')
    fields(gltf, status='PASS', glb_sha256=model_hash)
    fields(gltf['issues'], numErrors=0)
    geometry = read(folder / 'geometry.json')
    fields(geometry, schema='fms-clip-geometry/4', variation=key, public_ready=False,
           glb_sha256=model_hash, motion_sha256=motion_sha, source_sha256=retarget['source']['sha256'])
    surfaces = profile['required_surfaces']
    check_contacts(geometry, source, profile, retarget['solve']['scale'])
    require(set(geometry['supports']) == set(surfaces) and
            len(geometry['samples']) == len(source['samples']) == 2 * len(dense['frames']) - 1 and
            all(set(row['supports']) == set(surfaces) and row['time_s'] == i / (2 * dense['fps'])
                for i, row in enumerate(geometry['samples'])) and
            set(geometry['direction_error']) == set(geometry['solved_direction_error']) == set(SEGMENTS) and
            bounded(geometry['root_error_m']) and bounded(retarget['solve']['direct_direction_error']) and
            all(map(bounded, geometry['solved_direction_error'].values())), 'Incomplete geometry or contacts')
    fields(geometry, constraint=profile['constraint'],
           source_direction_pass=all(map(bounded, geometry['direction_error'].values())))
    require(profile['constraint'] or geometry['source_direction_pass'], 'Unexpected source direction change')
    count = len(data['frames']) - 1
    samples = read(folder / 'parity-samples.json')
    rows = source['samples']
    fields(samples, variation=key, glb=glb.name, sha256=model_hash, fps=FPS, contact_views=contact_views(rows))
    require(abs(samples['duration_s'] - count / FPS) < 1e-6, 'Wrong parity clock')
    samples.update(samples_sha256=fingerprint(folder / 'parity-samples.json')['sha256'], motion_sha256=motion_sha)
    for sample in samples['samples']:
        require(re.fullmatch(r'(?:sample|quarter)-[0-9]+-surface\.f32', sample['surface']), 'Bad surface path')
        verify_file(dict(path=sample['surface'], sha256=sample['sha256']), folder)
    browser = read(folder / 'browser.json')
    consumer(read(folder / 'blender-parity.json'), samples, rows=rows)
    consumer(browser, samples, browser=True, rows=rows)
    plan = read(folder / 'source-plan.json')
    fields(plan, variation=key, clip=profile['clip'], sha256=profile['source_sha256'], fps=FPS)
    fields(browser['source'], clip=profile['clip'])
    plan.update(samples_sha256=fingerprint(folder / 'source-plan.json')['sha256'], motion_sha256=motion_sha)
    consumer(browser['source'], plan, browser=True, source=True, rows=rows)
    shots = media(folder, browser, count)
    captures = capture_archive(folder, shots, browser['video']['frame_hashes'], create, browser['mobile_video'])
    small = {name: record for name, record in shots.items() if name.endswith('-320.png')}
    reports = ('source.json', 'source-plan.json', 'bake.json', 'retarget.json', 'diagnostic.glb.gltf.json',
               'browser.json', 'blender-parity.json', 'parity-samples.json')
    if 'wrist_fit' in retarget['solve']:
        reports += ('wrist-fit.json',)
        fields(retarget['solve']['wrist_fit'], sha256=fingerprint(folder / 'wrist-fit.json')['sha256'],
               parent_sha256=fingerprint(ATHLETE)['sha256'], public_ready=False)
        fields(geometry['preservation'], compared_with_wrist_fit=retarget['solve']['wrist_fit'])
    if 'shoulder_fit' in retarget['solve']:
        reports += ('shoulder-fit.json',)
        fields(retarget['solve']['shoulder_fit'], sha256=fingerprint(folder / 'shoulder-fit.json')['sha256'],
               public_ready=False)
        fields(geometry['preservation'], compared_with_shoulder_fit=retarget['solve']['shoulder_fit'])
    if 'surface_fit' in retarget['solve']:
        reports += ('surface-fit.json',)
        fields(retarget['solve']['surface_fit'], sha256=fingerprint(folder / 'surface-fit.json')['sha256'],
               public_ready=False)
        fields(geometry['preservation'], compared_with_surface_fit=retarget['solve']['surface_fit'])
    if 'elbow_fit' in retarget['solve']:
        reports += ('elbow-fit.json',)
        fields(retarget['solve']['elbow_fit'], sha256=fingerprint(folder / 'elbow-fit.json')['sha256'],
               public_ready=False)
        fields(geometry['preservation'], compared_with_elbow_fit=retarget['solve']['elbow_fit'])
    if 'distal_fit' in retarget['solve']:
        fit = retarget['solve']['distal_fit']
        fields(fit, schema='fms-distal-fit/1', movement_approved=False, public_ready=False)
        fields(geometry['preservation'], compared_with_distal_fit=fit)
    return dict(schema=SCHEMA, variation_id=key, rig=dict(id=RIG, source=fingerprint(ATHLETE)),
                motion=dict(kind='synthetic', derivation='Retarget of Mesh2Motion ' + profile['clip'],
                            source=fingerprint(folder / 'motion.json'), duration_s=count / FPS),
                equipment_contact=dict(status='BLOCKED', implements={}, surfaces=surfaces,
                                       coverage='sampled', evidence=dict(geometry=fingerprint(folder / 'geometry.json'))),
                source_rights=dict(status='documented', motion_license='CC0-1.0', evidence=dict(
                    pack=fingerprint(pack.path), motion_notice=fingerprint(NOTICE), mpfb=fingerprint(BODY_NOTICE),
                    project=fingerprint(ROOT / 'LICENSE'), three=fingerprint(ROOT / 'studio/licenses/THREE-LICENSE.txt'))),
                outputs=dict(glb=fingerprint(glb), loop=fingerprint(folder / 'preview.mp4')),
                review=dict(scope='Single-play diagnostic only. Sampled contacts cannot qualify technique, strain or repeat.',
                            engineering='BLOCKED', movement='pending', appearance='pending', public_ready=False,
                            evidence={**{name: fingerprint(folder / name) for name in reports}, **small}),
                capture_archive=captures,
                profile=profile, tools=[fingerprint(ROOT / name) for name in TOOLS])


def check_archive(raw, expected_hash, expected_recipe):
    """The generic archive reader verifies integrity. Require the exact local profile too."""
    require(re.fullmatch('[a-f0-9]{64}', expected_hash or ''), 'Independent ZIP hash required')
    recipe, _ = read_members(raw, expected_recipe['variation_id'], expected_hash)
    require(encoded(recipe) == encoded(expected_recipe), 'Archive differs from the checked local diagnostic')


def generate(run, key, wrist_fit=None, *, normalized=None, shoulder_fit=None, surface_fit=None, elbow_fit=None,
             rolling_fit=False, planted_fit=False, crossings_only=False, toe_roll=False,
             distal_fit=False, ease_repeat=False, source_path=False):
    build(run, key, wrist_fit, normalized=normalized, shoulder_fit=shoulder_fit, surface_fit=surface_fit,
          rolling_fit=rolling_fit, planted_fit=planted_fit, crossings_only=crossings_only, elbow_fit=elbow_fit,
          toe_roll=toe_roll, distal_fit=distal_fit, ease_repeat=ease_repeat, source_path=source_path)
    path = (directory(run) / key).relative_to(ROOT).as_posix()
    for command in (['node', 'studio/validate_gltf.mjs', path + '/diagnostic.glb'],
                    [str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
                     '-P', 'studio/motion_clip_native.py', '--', path],
                    ['node', 'studio/motion_clip_capture.mjs', path]):
        subprocess.run(command, cwd=ROOT, check=True, timeout=600)


def seal_or_verify(folder, expected_hash=None):
    recipe = local_recipe(folder, create=expected_hash is None)
    archive = folder / 'diagnostic.zip'
    if expected_hash is None:
        write(folder / 'recipe.json', recipe)
        raw = package(folder / 'recipe.json', folder.name)
        check_archive(raw, digest(raw), recipe)
        with archive.open('xb') as stream:
            stream.write(raw)
        expected_hash = digest(raw)
    require((folder / 'recipe.json').read_bytes() == encoded(recipe) + b'\n',
            'Loose recipe differs from the checked diagnostic')
    with archive.open('rb') as stream:
        check_archive(stream.read(MAX_BYTES + 1), expected_hash, recipe)
    print(archive, expected_hash, 'integrity PASS, exercise BLOCKED', flush=True)
    return expected_hash


def checked_batch(path, expected_hash):
    """Authenticate before using any field and never use receipt-supplied output paths."""
    with path.open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    require(len(raw) <= 1024 * 1024 and digest(raw) == expected_hash, 'Batch fingerprint differs')
    batch = json_record(raw)
    fields(batch, schema='fms-retarget-batch/1', engineering='BLOCKED', public_ready=False, movement_approved=False)
    for row in batch['results']:
        require(re.fullmatch('[a-f0-9]{64}', row.get('archive_sha256') or ''), 'Missing diagnostic archive hash')
    return batch


def retarget(run, inventory, inventory_sha256, assets, wrist_fit=None, *, expected_hash=None, shoulder_fit=None,
             surface_fit=None, elbow_fit=None, rolling_fit=False, planted_fit=False, crossings_only=False,
             toe_roll=False, distal_fit=False, ease_repeat=False, source_path=False):
    """A diagnostic batch has no Studio dispatch. Each member still seals independently."""
    inputs = inventory_inputs(inventory, inventory_sha256, assets)
    out = directory(run)
    require(out.resolve() == out, 'Unexpected diagnostic batch directory')
    receipt = out / 'batch.json'
    verifying = expected_hash is not None
    if verifying:
        require(wrist_fit is None and shoulder_fit is None and surface_fit is None and elbow_fit is None and
                not (rolling_fit or planted_fit or crossings_only or toe_roll or distal_fit or ease_repeat or source_path),
                'Replays use the sealed fit')
        batch = checked_batch(receipt, expected_hash)
        fields(batch, inventory=inventory, inventory_sha256=inventory_sha256)
        require([r['asset'] for r in batch['results']] == list(assets), 'Batch asset list differs')
    else:
        require(not out.exists(), 'Expected a fresh diagnostic batch')
    if wrist_fit is not None:
        from motion_clip_wrist_fit import checked_fit
        for key in inputs:
            checked_fit(directory(wrist_fit) / 'wrist-fit.json', key)
    if shoulder_fit is not None:
        from motion_clip_shoulder import checked_shoulder
        require(wrist_fit is not None, 'Shoulder control requires the pinned wrist fit')
        checked_shoulder(directory(shoulder_fit) / 'shoulder-fit.json')
    if surface_fit is not None:
        from motion_clip_surface import checked_surface
        require(shoulder_fit is not None, 'Surface control requires the pinned shoulder fit')
        checked_surface(directory(surface_fit) / 'surface-fit.json')
    require(not (rolling_fit and crossings_only), 'Choose one rolling correction')
    if toe_roll:
        require(crossings_only and elbow_fit is not None, 'Toe roll requires the fitted crossing and elbow control')
    if ease_repeat:
        require(distal_fit and planted_fit, 'Eased repeat requires the fitted stationary derivative')
    if source_path:
        require(distal_fit and planted_fit and not ease_repeat,
                'Source path requires the fitted stationary derivative without repeat easing')
    if distal_fit:
        require(elbow_fit is not None and all(
            planted_fit if PROFILES[k].constraint == 'stationary-palm-toe' else toe_roll for k in inputs),
            'Missing shaped control for distal fit')
    if elbow_fit is not None:
        from motion_clip_elbow import checked_elbow
        controls = {'rolling-sole': crossings_only, 'stationary-palm-toe': planted_fit}
        require(surface_fit is not None and all(controls.get(PROFILES[k].constraint) for k in inputs),
                'Elbow fit requires the pinned surface and contact controls')
        checked_elbow(directory(elbow_fit) / 'elbow-fit.json', corrective=toe_roll or distal_fit)
    if planted_fit:
        require(surface_fit is not None and any(PROFILES[k].constraint == 'stationary-palm-toe' for k in inputs),
                'No fitted stationary control in this batch')
    if rolling_fit or crossings_only:
        require(surface_fit is not None and any(PROFILES[k].constraint == 'rolling-sole' for k in inputs),
                'No fitted rolling-sole control in this batch')
    if not verifying:
        out.mkdir(parents=True)
    results = []
    for index, (key, raw) in enumerate(inputs.items()):
        folder = out / key
        require(folder.resolve() == folder, 'Unexpected batch member path')
        if not verifying:
            options = {} if shoulder_fit is None else dict(shoulder_fit=shoulder_fit)
            if surface_fit is not None:
                options['surface_fit'] = surface_fit
            if elbow_fit is not None:
                options['elbow_fit'] = elbow_fit
            if (rolling_fit or crossings_only) and PROFILES[key].constraint == 'rolling-sole':
                options['crossings_only' if crossings_only else 'rolling_fit'] = True
                if toe_roll:
                    options['toe_roll'] = True
            if planted_fit and PROFILES[key].constraint == 'stationary-palm-toe':
                options['planted_fit'] = True
                if ease_repeat:
                    options['ease_repeat'] = True
                if source_path:
                    options['source_path'] = True
            if distal_fit:
                options['distal_fit'] = True
            generate(run, key, wrist_fit, normalized=raw, **options)
        archive_sha = seal_or_verify(folder, batch['results'][index]['archive_sha256'] if verifying else None)
        require((folder / 'motion.json').read_bytes() == raw, 'Export changed the normalized source')
        results.append(dict(asset=PROFILES[key].asset, variation_id=key, normalized_sha256=digest(raw),
                            archive_sha256=archive_sha, captures=fingerprint(folder / 'captures.zip', out),
                            model=fingerprint(folder / 'diagnostic.glb', out),
                            preview=fingerprint(folder / 'preview.mp4', out)))
    require(inventory_inputs(inventory, inventory_sha256, assets) == inputs, 'Inventory changed during export')
    result = dict(schema='fms-retarget-batch/1', inventory=inventory, inventory_sha256=inventory_sha256,
                  results=results, engineering='BLOCKED', public_ready=False, movement_approved=False)
    if not verifying:
        write(receipt, result)
        expected_hash = digest(encoded(result) + b'\n')
    require(encoded(checked_batch(receipt, expected_hash)) == encoded(result), 'Batch differs from replay')
    print(receipt, expected_hash, 'integrity PASS, exercise BLOCKED', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('command', choices=('generate', 'seal', 'verify', 'retarget', 'verify-batch'))
    parser.add_argument('run')
    parser.add_argument('ids', nargs='+', help='One variation, or exact motion asset IDs for retarget')
    parser.add_argument('--sha256')
    parser.add_argument('--inventory')
    parser.add_argument('--inventory-sha256')
    parser.add_argument('--wrist-fit', help='Opt into the pinned wrist fit when generating')
    parser.add_argument('--shoulder-fit', help='Add the pinned experimental shoulder fit to its wrist control')
    parser.add_argument('--surface-fit', help='Add the pinned hip and shoulder weights to their shoulder control')
    parser.add_argument('--elbow-fit', help='Test a frozen elbow field on the pinned contact derivatives')
    parser.add_argument('--rolling-fit', action='store_true', help='Refine the fitted rolling sole on its source clock')
    parser.add_argument('--planted-fit', action='store_true', help='Repeat the fitted stationary diagnostic')
    parser.add_argument('--crossings-only', action='store_true', help='Transfer sole crossings without horizontal fitting')
    parser.add_argument('--toe-roll', action='store_true', help='Adapt loaded toe leverage after the crossing control')
    parser.add_argument('--distal-fit', action='store_true', help='Isolate digit weights on the shaped controls')
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument('--ease-repeat', action='store_true', help='Smooth entry acceleration on the stationary fit')
    timing.add_argument('--source-path', action='store_true',
                        help='Preserve the stationary source entry, hip path and open endpoints for single play')
    args = parser.parse_args()
    if args.command in ('retarget', 'verify-batch'):
        if not args.inventory or not args.inventory_sha256:
            parser.error('A batch requires --inventory and --inventory-sha256')
        if (args.command == 'verify-batch') != (args.sha256 is not None):
            parser.error('Supply the independent batch --sha256 only for verify-batch')
        retarget(args.run, args.inventory, args.inventory_sha256, args.ids, args.wrist_fit,
                 expected_hash=args.sha256, shoulder_fit=args.shoulder_fit, surface_fit=args.surface_fit,
                 distal_fit=args.distal_fit, ease_repeat=args.ease_repeat, source_path=args.source_path,
                 elbow_fit=args.elbow_fit, toe_roll=args.toe_roll,
                 rolling_fit=args.rolling_fit, planted_fit=args.planted_fit, crossings_only=args.crossings_only)
        return 2
    if args.inventory is not None or args.inventory_sha256 is not None or len(args.ids) != 1 or args.ids[0] not in PROFILES:
        parser.error('Expected one exact variation ID without inventory options')
    if (args.command == 'verify') != (args.sha256 is not None) or args.sha256 == '':
        parser.error('Only verify requires --sha256')
    fits = (args.wrist_fit, args.shoulder_fit, args.surface_fit, args.elbow_fit)
    if (args.rolling_fit or args.planted_fit or args.crossings_only or args.toe_roll or args.distal_fit or args.ease_repeat or
            args.source_path or any(x is not None for x in fits)) and args.command != 'generate':
        parser.error('Only generate takes fit options. Replays use the sealed calibration.')
    key, = args.ids
    if args.command == 'generate':
        generate(args.run, key, args.wrist_fit, shoulder_fit=args.shoulder_fit, surface_fit=args.surface_fit,
                 distal_fit=args.distal_fit, ease_repeat=args.ease_repeat, source_path=args.source_path,
                 elbow_fit=args.elbow_fit, toe_roll=args.toe_roll,
                 rolling_fit=args.rolling_fit, planted_fit=args.planted_fit, crossings_only=args.crossings_only)
    seal_or_verify(directory(args.run) / key, args.sha256)
    return 2


if __name__ == '__main__':
    sys.exit(main())
