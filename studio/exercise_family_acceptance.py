"""Independently reopen a factory29 family diagnostic using externally recorded hashes."""

import argparse
from io import BytesIO
from math import ceil, isfinite
from pathlib import Path
import re
import struct
import subprocess
from zipfile import BadZipFile, ZIP_STORED, ZipFile

from animation_recipe import ROOT
from squat_portable import MAX_BYTES, digest, encoded, fields, json_record, require


ARTIFACTS = ('motion.json', 'source.json', 'source-plan.json', 'bake.json', 'retarget.json',
             'parity-samples.json', 'geometry.json', 'diagnostic.glb')
MEDIA = ('diagnostic.glb', 'recording.mp4', 'poster.png', 'capture.json')
LIMIT = 1e-5


def read(path, sha):
    require(isinstance(sha, str) and re.fullmatch('[a-f0-9]{64}', sha),
            f'Expected a lowercase SHA-256: {path.name}')
    require(path.resolve() == path, f'Redirected evidence: {path.name}')
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    require(0 < len(data) <= MAX_BYTES, f'Empty or oversized evidence: {path.name}')
    require(digest(data) == sha, f'Evidence fingerprint mismatch: {path.name}')
    return data


def pinned(path, reference):
    fields(reference, path=path.relative_to(ROOT).as_posix())
    return read(path, reference['sha256'])


def decode_model(model):
    """Decode the same bounded GLB bytes that passed the artifact fingerprint."""
    magic, version, size, json_size, kind = struct.unpack_from('<4sIII4s', model)
    require((magic, version, size, kind) == (b'glTF', 2, len(model), b'JSON')
            and json_size > 0 and json_size % 4 == 0, 'Invalid diagnostic GLB header')
    meta_end = 20 + json_size
    binary_size, kind = struct.unpack_from('<I4s', model, meta_end)
    require(kind == b'BIN\0' and binary_size > 0 and binary_size % 4 == 0
            and meta_end + 8 + binary_size == size, 'Invalid diagnostic GLB binary chunk')
    return json_record(model[20:meta_end]), memoryview(model)[meta_end + 8:]


def verdict(value):
    require(type(value) is bool, 'Expected a measured boolean')
    return 'PASS' if value else 'FAIL'


def number(value):
    require(type(value) in (int, float) and isfinite(value), 'Expected a finite measurement')
    return value


def native_gate(report, plan, glb_sha, motion_sha, plan_sha, key):
    fields(report, variation=key, public_ready=False, tolerance_m=LIMIT,
           glb_sha256=glb_sha, motion_sha256=motion_sha, samples_sha256=plan_sha)
    require(isinstance(report.get('blender'), str) and re.fullmatch(r'4\.5\.[0-9]+(?: LTS)?', report['blender']),
            'Expected Blender 4.5 parity evidence')
    measured = []
    for actual, expected in zip(report['samples'], plan['samples'], strict=True):
        fields(actual, time=expected['time'], vertices=expected['vertices'], joints=163)
        skin, joints = number(actual['skin_m']), number(actual['joint_m'])
        require(min(skin, joints) >= 0, 'Negative parity distance')
        passed = max(skin, joints) < LIMIT
        fields(actual, passed=passed)
        measured.append(passed)
    require(bool(measured), 'Empty native parity report')
    result = verdict(all(measured))
    fields(report, status=result)
    return result


def browser_gate(report, plan, glb_sha, plan_sha, key, duration):
    fields(report, variation=key, glb_sha256=glb_sha, samples_sha256=plan_sha, status='PASS', errors=[])
    chromium = report.get('chromium')
    require(isinstance(chromium, str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+){3}', chromium),
            'Expected a Chromium version')
    widths = (320, 960)
    schedule = plan['samples']
    samples = report['samples']
    playback = report['playback']
    require(schedule and len(samples) == len(widths) * len(schedule), 'Incomplete browser sample schedule')
    require(len(playback) == len(widths), 'Incomplete browser playback evidence')
    peak_skin = peak_joint = 0
    for index, (pixels, endpoint) in enumerate(zip(widths, playback, strict=True)):
        fields(endpoint, pixels=pixels, joints=163)
        require(abs(number(endpoint['endpoint_s']) - duration) < 1e-6, 'Browser playback differs from GLB clock')
        offset = index * len(schedule)
        for actual, expected in zip(samples[offset:offset + len(schedule)], schedule, strict=True):
            fields(actual, pixels=pixels, vertices=expected['vertices'], joints=163)
            # Chromium clamps the final scheduled pose to the float32 GLB endpoint.
            time = min(number(expected['time']), duration)
            require(abs(number(actual['time']) - time) < 1e-6, 'Unexpected browser sample time')
            skin, joints = number(actual['skin_m']), number(actual['joint_m'])
            require(0 <= skin < LIMIT and 0 <= joints < LIMIT,
                    f'Browser parity outside [0, 10 µm) at {pixels}px, {time}s')
            peak_skin = max(peak_skin, skin)
            peak_joint = max(peak_joint, joints)
    return dict(chromium=chromium, samples=len(samples), playback=playback, skin_m=peak_skin, joint_m=peak_joint)


def khronos_gate(report, glb_sha):
    fields(report, glb_sha256=glb_sha, mimeType='model/gltf-binary', status='PASS')
    version = report.get('validatorVersion')
    require(isinstance(version, str) and version.strip(), 'Missing Khronos validator version')
    issues = report['issues']
    require(isinstance(issues, dict) and issues.get('truncated') is False,
            'Expected untruncated Khronos issues')
    names = ('numErrors', 'numWarnings', 'numInfos', 'numHints')
    counts = [issues.get(name) for name in names]
    require(all(type(count) is int and count >= 0 for count in counts), 'Malformed Khronos severity counts')
    messages = issues.get('messages')
    require(isinstance(messages, list), 'Missing Khronos issue list')
    actual = [0] * len(names)
    warnings = []
    for issue in messages:
        require(isinstance(issue, dict), 'Malformed Khronos issue')
        severity, code, message = (issue.get(field) for field in ('severity', 'code', 'message'))
        require(type(severity) is int and 0 <= severity < len(names)
                and isinstance(code, str) and code.strip()
                and isinstance(message, str) and message.strip(), 'Malformed Khronos issue')
        actual[severity] += 1
        if severity == 1:
            warnings.append(issue)
    require(actual == counts, 'Inconsistent Khronos severity counts')
    require(actual[0] == 0, 'Khronos report contains errors')
    dispositions = report.get('warning_dispositions', {})
    require(isinstance(dispositions, dict), 'Malformed Khronos warning dispositions')
    for issue in warnings:
        code = issue['code']
        disposition = dispositions.get(code)
        require(isinstance(disposition, str) and disposition.strip(),
                f'Missing Khronos warning disposition: {code}')
    return dict(validator_version=version, **dict(zip(names, counts, strict=True)),
                warnings=warnings, warning_dispositions={issue['code']: dispositions[issue['code']]
                                                        for issue in warnings})


def reopen_media(data, model, binding, clock):
    from consumer_bundle import stored_spans, stored_zip
    from consumer_source import measure_film

    require(22 <= len(data) <= MAX_BYTES and data[-22:-18] == b'PK\x05\x06', 'Invalid family ZIP footer or size')
    disk, start, count, total, size, offset, comment = struct.unpack_from('<4H2IH', data, len(data) - 18)
    require(data[-42:-38] != b'PK\x06\x07' and disk == start == comment == 0
            and count == total == len(MEDIA) and size <= 4096 and offset + size == len(data) - 22,
            'Unsupported family ZIP directory')
    with ZipFile(BytesIO(data)) as archive:
        entries = archive.infolist()
        require(len(entries) == len(MEDIA) and {entry.filename for entry in entries} == set(MEDIA)
                and sum(entry.file_size for entry in entries) <= MAX_BYTES
                and all(entry.compress_type == ZIP_STORED and entry.orig_filename == entry.filename
                        and not entry.flag_bits & 1 for entry in entries),
                'Unexpected, oversized or unsupported family ZIP members')
        stored_spans(data, entries, offset)
        files = {name: archive.read(name) for name in MEDIA}
        require(stored_zip(files) == data, 'Noncanonical family ZIP')
        capture = json_record(files['capture.json'])
        fields(capture, schema='fms-family-capture/1', **binding)
        require(files['diagnostic.glb'] == model, 'ZIP contains the wrong GLB')
        video = files['recording.mp4']
        poster = files['poster.png']
    fields(capture, video_sha256=digest(video), poster_sha256=digest(poster))
    view = capture['view']
    fps = view['fps']
    require(type(fps) is int and fps == clock['fps'], 'Recording FPS differs from the recipe')
    frames = ceil(clock['duration_s'] * fps)
    fields(view, frames=frames, duration_s=frames / fps)
    require(all(type(view[k]) is int and 1 <= view[k] <= 1920 for k in ('width', 'height'))
            and poster.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR')
            and struct.unpack_from('>II', poster, 16) == (view['width'], view['height']),
            'Unexpected poster or recording dimensions')
    result = measure_film(view, video, poster, audit=True, recipe_fps=fps)
    return dict(video_sha256=digest(video), poster_sha256=digest(poster),
                decoded_sha256=result['decoded']['sha256'], frames=frames, fps=fps)


def geometry_gates(report, rows, duration, fps, policy, support):
    from motion_clip_geometry import (FLOOR_BAND_M, SLIP_LIMIT_M, SLIP_SUBSTEPS,
                                      floor_summary, pattern_evidence, support_passes, support_summary)

    fields(report, floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M)
    rate = fps * 2
    require(len(rows) == round(duration * rate) + 1
            and all(abs(number(row['time_s']) - i / rate) < 1e-6 for i, row in enumerate(rows)),
            'Incomplete or off-grid geometry clock')
    extra = report['holdouts']
    require(extra and all(type(row['after_index']) is int and 0 <= row['after_index'] < len(rows) - 1
                          and abs(number(row['time_s']) - (row['after_index'] + .5) / rate) < 1e-6
                          for row in extra)
            and len({row['after_index'] for row in extra}) == len(extra), 'Missing or invalid off-grid geometry')
    all_rows = rows + extra
    contacts = [row['supports'] for row in all_rows] + [row['next_supports'] for row in extra]
    require(all(set(patches) == set(support) for patches in contacts), 'Wrong family support patches')
    support_checks = []
    for patches in contacts:
        for patch in patches.values():
            drift = [patch[name] for name in ('drift_m', 'contact_step_m', 'continuous_drift_m')]
            require(all(v is None or number(v) >= 0 for v in drift), 'Invalid support drift')
            verdict(patch['expected_floor'])
            ok = support_passes(number(patch['lowest_m']), number(patch['expected_height_m']),
                                patch['expected_floor'], *drift)
            fields(patch, passed=ok)
            support_checks.append(ok)
    summary = support_summary(rows, support)
    floor = floor_summary(all_rows, policy)
    slip = report['patch_slip']
    fields(slip, rate_hz=rate * SLIP_SUBSTEPS // 2, samples=round(duration * rate * SLIP_SUBSTEPS / 2) + 1)
    require(set(slip['patches']) == set(slip['gaps_m']) == set(support)
            and all(len(gaps) == slip['samples'] for gaps in slip['gaps_m'].values()),
            'Incomplete material slip samples')
    slip_checks = []
    for patch in slip['patches'].values():
        passed = patch['in_band_samples'] > 0 and patch['failed_samples'] == 0
        if passed:
            require(0 <= number(patch['peak_m']) <= SLIP_LIMIT_M, 'Invalid material slip peak')
        fields(patch, passed=passed)
        slip_checks.append(passed)
    slip_pass = all(slip_checks) and verdict(slip['phases']['passed']) == 'PASS'
    fields(slip, passed=slip_pass)
    low = min(number(row['body_min_m']) for row in all_rows)
    contact = low >= -FLOOR_BAND_M and all(support_checks) and slip_pass and floor['passed']
    failed_skin = 0
    for row in all_rows:
        strain = row['strain']
        counts = [strain[k] for k in ('below_half', 'over2', 'triangles_below_tenth_area')]
        require(all(type(count) is int and count >= 0 for count in counts)
                and strain['ordinary_edges'] > 0 and strain['triangles'] > 0, 'Invalid strain counts')
        fields(strain, passed=not any(counts))
        failed_skin += int(any(counts))
    pattern = pattern_evidence(rows, policy)
    fields(report, supports=summary, floor=floor, minimum_body_y_m=low, contact_pass=contact,
           strain_pass=failed_skin == 0, target_pattern=pattern)
    ordered = pattern['pattern_observed']
    if policy == 'stance-flight':
        ordered = ordered and pattern['arms_down_at_start'] and pattern['arms_down_at_end']
    # Prone order can be measured, while trunk alignment has no accepted numerical limit.
    rom = 'NOT VERIFIED' if ordered and policy == 'palm-toe-support' else verdict(ordered)
    return dict(contacts=verdict(contact), skin=verdict(failed_skin == 0), rom=rom), dict(
        failed_skin_probes=failed_skin, skin_probes=len(all_rows), observed_pattern=pattern)


def replay_geometry(clip, playback, skin, report, policy, source, solve, fps):
    """Check the builder's pose witnesses against the reopened binary."""
    import numpy as np
    from hand_cycle_validate import measure_deformation, prepare_deformation
    from motion_clip_geometry import FloorAudit, SLIP_SUBSTEPS, anatomy, patches, sampled_support
    from motion_clip_rig import CanonicalRig, bind_body

    rig = CanonicalRig(*bind_body())
    bind = rig.bind.points
    prepared = prepare_deformation(bind, skin['tri'], np.ones(len(bind), dtype=bool))
    areas = patches(skin, policy, False)
    floor = FloorAudit(skin, areas, policy, False)
    for row in report['samples'] + report['holdouts']:
        # The builder evaluates grid samples as NumPy float64 and explicitly
        # converts its quarter-key holdouts to Python floats.
        t = row['time_s'] if 'after_index' in row else np.float64(row['time_s'])
        world = clip.world(t)
        pose = playback.posed(world, t)
        require(np.isfinite(pose).all(), 'Nonfinite sampled pose')
        fields(row, body_min_m=float(pose[:, 1].min()), strain=measure_deformation(pose, prepared),
               floor=floor.measure(pose))
        for name, ids in areas.items():
            fields(row['supports'][name], lowest_m=float(pose[ids, 1].min()))
        if 'after_index' not in row:
            fields(row, **anatomy(world, clip, False))
    slip = sampled_support(clip, skin, areas, fps * SLIP_SUBSTEPS, policy,
                           source['evidence']['patch_slip']['gaps_m'], number(solve['scale']))
    fields(report, patch_slip=slip)


def check(run, key, manifest_sha, *, source_sha=None, native_sha=None, media_sha=None, media_run=None,
          browser_sha=None, browser_run=None, khronos_sha=None):
    from add_exercise import family_folder, family_recipe
    from hand_capabilities_validate import Clip, body, preservation
    from heatsy_gltf import accessor
    from motion_clip_shapes import Playback
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_geometry import parity_indices
    from motion_clip_rig import bind_body
    import numpy as np

    source_dir = family_folder(run, key, scope='factory29')
    folder = source_dir.parent / 'retarget' / key
    media_folder = folder
    if media_run is not None:
        require(media_sha is not None, 'A separate media run requires an independent ZIP SHA-256')
        media_folder = family_folder(media_run, key, scope='factory29')
    browser_folder = folder
    if browser_run is not None:
        require(browser_sha is not None, 'A separate browser run requires an independent report SHA-256')
        browser_folder = family_folder(browser_run, key, scope='factory29')
    require(isinstance(manifest_sha, str) and re.fullmatch('[a-f0-9]{64}', manifest_sha),
            'An independent manifest SHA-256 is required')
    manifest = json_record(read(folder / 'family-retarget.json', manifest_sha))
    fields(manifest, schema='fms-family-retarget/1', variation_id=key, validated_export=False,
           public_ready=False, evidence_scope='diagnostic target geometry')
    if source_sha is not None:
        fields(manifest['source_receipt'], sha256=source_sha)
    raw_receipt = pinned(source_dir / 'add-exercise.json', manifest['source_receipt'])
    record = family_recipe(key, scratch_root=source_dir.parent)
    require(raw_receipt == encoded(record) + b'\n', 'Stale or wrong family source receipt')
    fields(manifest, human_review=record['human_review'])
    require(set(manifest['artifacts']) == set(ARTIFACTS), 'Wrong diagnostic artifact set')
    evidence = {name: pinned(folder / name, manifest['artifacts'][name]) for name in ARTIFACTS}
    model = evidence['diagnostic.glb']
    binding = dict(variation_id=key, glb_sha256=digest(model), motion_sha256=digest(evidence['motion.json']),
                   source_receipt_sha256=digest(raw_receipt))
    fields(record, normalized_sha256=binding['motion_sha256'])
    identity = record['source_receipt']['source']
    source = json_record(evidence['source.json'])
    fields(source, source=identity['pack'], notice=identity['notice'], index=identity['index'],
           license=identity['license'], animation_sha256=identity['animation_sha256'], profile=identity['profile'],
           mapping_sha256=identity['mapping_sha256'], reference_evidence=identity['evidence'])
    fields(source['registry'], sha256=identity['registry_sha256'])

    contract = record['contract']
    clock = contract['parameters']
    document, binary = decode_model(model)
    if khronos_sha is not None:
        khronos = khronos_gate(json_record(read(folder / 'diagnostic.glb.gltf.json', khronos_sha)),
                               binding['glb_sha256'])
    fields(document['asset']['extras']['diagnostic'], variation=key, motion_sha256=binding['motion_sha256'],
           source_clip=identity['profile']['clip'], source_sha256=identity['pack']['sha256'],
           source_receipt_sha256=digest(evidence['source.json']), motion_license=identity['license'],
           notice_sha256=identity['notice']['sha256'], constraint=contract['constraint'],
           retarget_sha256=digest(evidence['retarget.json']), movement_approved=False, public_ready=False)
    skin, = document['skins']
    animation, = document['animations']
    fields(animation, name=key)
    require(len(set(skin['joints'])) == record['target_rig']['joints'] == 163, 'Wrong MPFB joint count')
    bake = json_record(evidence['bake.json'])
    retarget = json_record(evidence['retarget.json'])
    bake_fps = clock['fps'] * SUBDIVISIONS
    fields(bake, fps=bake_fps, public_ready=False)
    fields(retarget, profile=identity['profile'], public_ready=False)
    keys = retarget['solve']['constraint']['contact_keys']
    expected_times = np.asarray(sorted(number(row['time_s']) for row in bake['frames'] + keys), dtype='<f4')
    for sampler in animation['samplers']:
        times = accessor(document, binary, sampler['input']).ravel()
        values = accessor(document, binary, sampler['output'])
        require(len(times) > 0 and np.isfinite(times).all() and np.isfinite(values).all()
                and times[0] >= 0 and (np.diff(times) > 0).all()
                and np.array_equal(times, expected_times), 'Nonfinite or unexpected GLB animation clock')
    clip = Clip(document, binary, key)
    duration = number(clock['duration_s'])
    require(abs(clip.duration - duration) < 1e-6, 'GLB clock differs from source')
    exported_skin = body(document, binary)
    preserved = preservation(exported_skin, body(*bind_body()))
    playback = Playback(clip, exported_skin)
    first, last = (playback.posed(clip.world(t), t) for t in (0., clip.duration))
    seam = number(float(np.linalg.norm(last - first, axis=1).max()))
    report = json_record(evidence['geometry.json'])
    fields(report, schema='fms-clip-geometry/4', variation=key, glb_sha256=binding['glb_sha256'],
           motion_sha256=binding['motion_sha256'], source_sha256=digest(evidence['source.json']),
           constraint=contract['constraint'], public_ready=False, loop_pass=seam < LIMIT)
    fields(report, preservation=preserved)
    require(abs(number(report['loop_surface_m']) - seam) < 1e-8, 'Decoded seam differs from geometry')
    gates, measured = geometry_gates(report, report['samples'], duration, bake_fps, contract['policy'],
                                     contract['support']['floor'])
    last = len(report['samples']) - 1
    require(len(source['samples']) == last + 1, 'Incomplete source phase schedule')
    witnesses = parity_indices(last, bake_fps, source['samples'])
    require({row['after_index'] for row in report['holdouts']} == witnesses - {last},
            'Geometry omits scheduled off-grid witnesses')
    replay_geometry(clip, playback, exported_skin, report, contract['policy'], source, retarget['solve'], bake_fps)
    fields(manifest['quality'], engineering='BLOCKED', source='PASS', rig='PASS',
           playback=verdict(seam < LIMIT), contacts=gates['contacts'], skin=gates['skin'],
           rom='NOT VERIFIED', reopen='NOT VERIFIED', native_parity='NOT VERIFIED')
    plan = json_record(evidence['parity-samples.json'])
    fields(plan, variation=key, glb='diagnostic.glb', sha256=binding['glb_sha256'], fps=clock['fps'])
    require(abs(number(plan['duration_s']) - duration) < 1e-6, 'Parity clock differs from source')
    expected_schedule = [t for i in sorted(witnesses) for t in
                         ([i / (2 * bake_fps), (i + .5) / (2 * bake_fps)] if i != last
                          else [i / (2 * bake_fps)])]
    require(len(plan['samples']) == len(expected_schedule)
            and all(abs(number(sample['time']) - t) < 1e-6
                    for sample, t in zip(plan['samples'], expected_schedule, strict=True)),
            'Parity evidence omits scheduled key or off-grid poses')
    gates.update(source='PASS', rig='PASS', timing='PASS', playback=verdict(seam < LIMIT),
                 source_contacts=verdict(source['evidence']['contact_pass']),
                 native_parity='NOT VERIFIED', media='NOT VERIFIED', browser='NOT VERIFIED', khronos='NOT VERIFIED')
    if native_sha is not None:
        native = json_record(read(folder / 'blender-parity.json', native_sha))
        gates['native_parity'] = native_gate(native, plan, binding['glb_sha256'], binding['motion_sha256'],
                                              digest(evidence['parity-samples.json']), key)
    if media_sha is not None:
        data = read(media_folder / 'family-review.zip', media_sha)
        measured['media'] = reopen_media(data, model, dict(binding, manifest_sha256=manifest_sha), clock)
        measured['media']['zip_sha256'] = media_sha
        gates['media'] = 'PASS'
    if browser_sha is not None:
        browser = json_record(read(browser_folder / 'browser.json', browser_sha))
        measured['browser'] = browser_gate(browser, plan, binding['glb_sha256'],
                                           digest(evidence['parity-samples.json']), key, clip.duration)
        measured['browser']['report_sha256'] = browser_sha
        gates['browser'] = 'PASS'
    if khronos_sha is not None:
        measured['khronos'] = dict(khronos, report_sha256=khronos_sha)
        gates['khronos'] = 'PASS'
    return dict(schema='fms-family-acceptance/1', **binding, manifest_sha256=manifest_sha,
                source=dict(schema=record['source_receipt']['schema'], clip=identity['profile']['clip'],
                            pack=identity['pack'], index=identity['index'], license=identity['license'],
                            notice=identity['notice'], animation_sha256=identity['animation_sha256'],
                            registry_sha256=identity['registry_sha256']),
                fns=record['fns'], integrity='PASS',
                engineering='BLOCKED', gates=gates, measurements=dict(measured, seam_m=seam),
                human_review=record['human_review'], validated_export=False, public_ready=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('run')
    parser.add_argument('variation')
    parser.add_argument('--sha256', required=True, help='independently recorded family-retarget.json digest')
    parser.add_argument('--source-receipt-sha256',
                        help='independently recorded add-exercise.json digest')
    parser.add_argument('--native-sha256', help='independently recorded blender-parity.json digest')
    parser.add_argument('--media-sha256', help='independently recorded family-review.zip digest')
    parser.add_argument('--media-run', help='read the pinned ZIP from outputs/factory29-<media-run>/<variation>')
    parser.add_argument('--browser-sha256', help='independently recorded browser.json digest')
    parser.add_argument('--browser-run', help='read browser.json from outputs/factory29-<browser-run>/<variation>')
    parser.add_argument('--khronos-sha256', help='independently recorded diagnostic.glb.gltf.json digest')
    args = parser.parse_args()
    for sha in (args.sha256, args.source_receipt_sha256, args.native_sha256, args.media_sha256,
                args.browser_sha256, args.khronos_sha256):
        if sha is not None and not re.fullmatch('[a-f0-9]{64}', sha):
            parser.error('Evidence digests must be lowercase SHA-256')
    try:
        report = check(args.run, args.variation, args.sha256, source_sha=args.source_receipt_sha256,
                       native_sha=args.native_sha256,
                       media_sha=args.media_sha256, media_run=args.media_run,
                       browser_sha=args.browser_sha256, browser_run=args.browser_run, khronos_sha=args.khronos_sha256)
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, AssertionError, struct.error,
            BadZipFile, subprocess.SubprocessError) as error:
        print(encoded(dict(integrity='FAIL', engineering='BLOCKED', error=str(error))).decode())
        return 1
    print(encoded(report).decode())
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
