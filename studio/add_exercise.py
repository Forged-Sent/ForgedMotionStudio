"""Prepare or check exact motion-source diagnostics."""

import argparse
from contextlib import redirect_stdout
from pathlib import Path
import re
import sys

from add_exercise_batch import prepare_batch
from animation_recipe import ROOT, fingerprint, verify_file
from animation_recipe_archive import digest
from exercise_family_recipe import SCHEMA as FAMILY_SCHEMA, blocked_quality, family_contract
from exercise_research import research_snapshot
from motion_clips import (CATALOG, FPS, LIBRARY_PATH, LICENSE, OUTPUT, PROFILES, candidate, checked_profile,
                          directory, encoded, open_pack, selected, structure, write)
from squat_portable import MAX_BYTES, fields, json_record, require


SCHEMA = 'fms-add-exercise/1'
ASSESSMENT = 'fms-exercise-assessment/1'


def source(key, research, references, packs):
    """Resolve by exact variation, then verify the reverse file + clip lookup too."""
    raw = LIBRARY_PATH.read_bytes()
    profile = candidate(key, registry=raw)
    spec = checked_profile(profile)
    fields(profile, variation_id=key, generation_state='diagnostic', technique_match='unverified',
           movement_approved=False, public_ready=False)
    rows = [row for row in research['variations'] if row['id'] == key]
    require(len(rows) == 1, 'Expected one exact research variation')
    reference, = rows
    fields(reference, family=profile['reference_family'], equipment=[], review_status='unreviewed')
    if spec.pack not in packs:
        packs[spec.pack] = open_pack(spec.pack)
    g, b, pack = packs[spec.pack]
    fields(pack, license=LICENSE, rig='ue-mannequin', rig_sha256=profile['rig_sha256'])
    fields(pack['notice'], sha256=profile['notice_sha256'])
    fields(pack['source'], sha256=profile['source_sha256'])
    matches = [(i, a) for i, a in enumerate(g['animations']) if a['name'] == spec.clip]
    require(len(matches) == 1, f'Expected one exact source clip for {key}: {spec.clip}')
    (index, animation), = matches
    info = structure(g, b, animation)
    catalog = fingerprint(CATALOG)
    fields(catalog, sha256=research['variations_sha256'])
    fields(fingerprint(LIBRARY_PATH), sha256=digest(raw))
    return dict(profile=profile, license=LICENSE, pack=pack['source'], notice=pack['notice'],
                index=index, animation_sha256=digest(encoded(animation)), fps=info['fps'],
                duration_s=info['duration_s'], targets=info['targets'], rig=pack['rig'],
                mapping_sha256=pack['mapping_sha256'], catalog=catalog, registry_sha256=digest(raw),
                reference_digest=digest(encoded(reference)),
                evidence={rid: references[rid]['sha256'] for rid in reference['reference_ids']})


def recipe(key, *, scratch_root=OUTPUT):
    """Compile immutable inputs from the actual source, without needing any MPFB exports."""
    research, references = research_snapshot()
    identity = source(key, research, references, {})
    motion, receipt = selected(identity['profile'], scratch_root=scratch_root)
    fields(receipt, **{k: identity[k] for k in ('profile', 'index', 'animation_sha256', 'notice',
           'license', 'duration_s', 'fps', 'targets', 'catalog', 'rig', 'mapping_sha256')},
           source=identity['pack'], reference_evidence=identity['evidence'])
    fields(receipt['registry'], sha256=identity['registry_sha256'])
    return dict(schema=SCHEMA, source=identity, normalized_sha256=digest(encoded(motion) + b'\n'),
                frames=len(motion['frames']), format=motion['format'], retarget='pending',
                export='pending', human_review=dict(movement='pending', appearance='pending'),
                validated_export=False, public_ready=False)


def family_recipe(key, *, equipment=None, parameters=None, scratch_root=OUTPUT):
    """Bind existing source intake and rig solvers to a diagnostic quality contract."""
    from fns_crosswalk import BODYWEIGHT, CANDIDATES, MOVEMENTS_SHA256, candidate as fns_candidate
    from motion_clip_geometry import patches
    from motion_clip_review import TOOLS
    from motion_clip_rig import (ATHLETE, ATHLETE_SHA, BODY_NOTICE, BODY_NOTICE_SHA, MAPPING_SHA,
                                 RIG, CanonicalRig, bind_body)

    request = recipe(key, scratch_root=scratch_root)
    identity = request['source']
    profile = identity['profile']
    contract = family_contract(profile, identity, {} if equipment is None else equipment, parameters)
    rig = CanonicalRig(*bind_body())
    regions = patches(rig.skin, contract['policy'], False)
    require(set(regions) == set(contract['support']['floor']) and all(len(ids) for ids in regions.values()),
            'MPFB rig does not supply the required contact patches')
    contract['support']['bind_vertices'] = {name: len(ids) for name, ids in regions.items()}
    # The crosswalk is already the authority for literal FNS IDs. Limit the
    # first recipe scope to its Bodyweight Only candidates for this exact clip.
    matches = [fns_candidate(movement_id, setup) for (movement_id, setup), row in CANDIDATES.items()
               if setup == BODYWEIGHT and row[0] == key]
    require(len(matches) == 1, 'Expected one exact FNS Bodyweight Only candidate')
    return dict(schema=FAMILY_SCHEMA, variation_id=key, source_receipt=request, contract=contract,
                target_rig=dict(id=RIG, joints=len(rig.skin['joints']), mapping_sha256=MAPPING_SHA,
                                source=dict(path=ATHLETE.relative_to(ROOT).as_posix(), sha256=ATHLETE_SHA),
                                rights_notice=dict(path=BODY_NOTICE.relative_to(ROOT).as_posix(),
                                                   sha256=BODY_NOTICE_SHA)),
                fns=dict(catalog_sha256=MOVEMENTS_SHA256, candidate=matches[0]),
                tools=[fingerprint(ROOT / name) for name in (
                    *TOOLS, 'studio/add_exercise.py', 'studio/add_exercise_batch.py',
                    'studio/exercise_family_recipe.py', 'studio/fns_crosswalk.py')],
                normalized_sha256=request['normalized_sha256'],
                quality=blocked_quality(contract['policy']), artifacts={},
                human_review=dict(technique='pending', appearance='pending', safety='pending',
                                  licensing='pending', brand='pending'),
                validated_export=False, public_ready=False)


def folder(run, key):
    require(isinstance(key, str) and key in PROFILES, 'Unknown motion profile')
    path = directory(run) / key
    require(path.resolve() == path and path.is_relative_to(OUTPUT), 'Unexpected motion directory')
    return path


def family_folder(run, key, *, scope='factory28'):
    require(isinstance(key, str) and key in PROFILES, 'Unknown motion profile')
    directory(run)  # Reuse exact run-ID validation without creating legacy directories.
    require(scope in ('factory28', 'factory29'), 'Unknown family recipe scope')
    path = ROOT / 'outputs' / (scope + '-' + run) / key
    require(path.resolve() == path, 'Unexpected family recipe directory')
    return path


def retarget_family(path, record, expected):
    """Consume a current, immutable family receipt with the existing MPFB builder."""
    from heatsy_gltf import load
    from motion_clip_build import build_folder

    key = record['variation_id']
    scope = path.parent.parent
    out = scope / 'retarget' / key
    require(out.resolve() == out and not out.exists(),
            'Diagnostic destination already exists or redirects. Use a fresh run ID for this variation.')
    identity = record['source_receipt']['source']
    profile = identity['profile']
    motion, source_report = selected(profile, scratch_root=scope)
    normalized = encoded(motion) + b'\n'
    fields(record, normalized_sha256=digest(normalized))
    fields(source_report, source=identity['pack'], notice=identity['notice'],
           animation_sha256=identity['animation_sha256'], index=identity['index'],
           reference_evidence=identity['evidence'])
    fields(source_report['registry'], sha256=identity['registry_sha256'])
    with redirect_stdout(sys.stderr):
        geometry = build_folder(out, normalized=normalized, scratch_root=scope)

    names = ('motion.json', 'source.json', 'source-plan.json', 'bake.json', 'retarget.json',
             'parity-samples.json', 'geometry.json', 'diagnostic.glb')
    artifacts = {name: fingerprint(out / name) for name in names}
    fields(artifacts['motion.json'], sha256=record['normalized_sha256'])
    fields(geometry, variation=key, glb_sha256=artifacts['diagnostic.glb']['sha256'],
           motion_sha256=record['normalized_sha256'], source_sha256=artifacts['source.json']['sha256'],
           constraint=record['contract']['constraint'], public_ready=False)
    require(set(geometry['supports']) == set(record['contract']['support']['floor']),
            'Retarget support differs from the family receipt')
    model, _ = load(out / 'diagnostic.glb')
    require(len(model['skins']) == 1 and len(model['skins'][0]['joints']) == record['target_rig']['joints'],
            'Diagnostic skin differs from the family receipt')
    fields(model['asset']['extras']['diagnostic'], variation=key, movement_approved=False,
           motion_sha256=record['normalized_sha256'], public_ready=False,
           retarget_sha256=artifacts['retarget.json']['sha256'])
    require(family_recipe(key, scratch_root=scope) == record and path.read_bytes() == expected,
            'Family receipt or inputs changed during retarget')
    quality = dict(record['quality'])
    for gate, measure in (('contacts', 'contact_pass'), ('skin', 'strain_pass'), ('playback', 'loop_pass')):
        require(type(geometry[measure]) is bool, f'Invalid diagnostic gate: {measure}')
        quality[gate] = 'PASS' if geometry[measure] else 'FAIL'
    result = dict(schema='fms-family-retarget/1', variation_id=key, source_receipt=fingerprint(path),
                  artifacts=artifacts, evidence_scope='diagnostic target geometry',
                  measurements=dict(seam_m=geometry['loop_surface_m'], ranges=geometry['target_range']),
                  quality=quality, human_review=record['human_review'], validated_export=False, public_ready=False)
    manifest = out / 'family-retarget.json'
    write(manifest, result)
    return dict(manifest=fingerprint(manifest), quality=quality)


def prepare(run, key):
    out = folder(run, key)
    record = recipe(key)
    out.mkdir(parents=True)
    write(out / 'add-exercise.json', record)
    return out / 'add-exercise.json'


def verify_native_source(native, review, identity, expected_hash):
    """Tie the separate Blender source probe to the very same action and sampled poses."""
    from heatsy_gltf import load
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_review import read
    from motion_clip_source_native import (PREDICTION, SCHEMA as NATIVE_SCHEMA, TOOLS, component_prediction,
                                           subdivide_rotations, verify_native)

    raw = (native / 'source-native.json').read_bytes()
    require(digest(raw) == expected_hash, 'Original Blender report fingerprint differs')
    report = json_record(raw)
    job = read(native / 'comparison-input.json')
    key = identity['profile']['variation_id']
    for name in ('source.json', 'source-plan.json', 'motion.json', 'bake.json'):
        require((native / name).read_bytes() == (review / name).read_bytes(), 'Source probes differ on ' + name)
    g, b, _ = open_pack(checked_profile(identity['profile']).pack)
    original = dict(g, animations=[g['animations'][identity['index']]])
    control, binary, changed = subdivide_rotations(original, b, SUBDIVISIONS)
    fields(job, schema=NATIVE_SCHEMA, variation=key, clip=identity['profile']['clip'],
           pack=identity['pack'], notice=identity['notice'], animation_sha256=identity['animation_sha256'],
           source=fingerprint(native / 'source.json', native), binary_sha256=digest(b),
           subdivisions=SUBDIVISIONS, rotation_samplers=changed, public_ready=False, movement_approved=False)
    plan = read(review / 'source-plan.json')
    fields(job, tools=[fingerprint(ROOT / path) for path in TOOLS],
           component_prediction=dict(path=PREDICTION, sha256=digest(component_prediction(original, b, plan))))
    verify_file(job['component_prediction'], native)
    verify_native(job, report, plan, native)
    for sample in plan['samples']:
        require(re.fullmatch(r'source-(sample|quarter)-[0-9]+-surface\.f32', sample['surface']),
                'Unexpected native surface')
        verify_file(dict(path=sample['surface'], sha256=sample['sha256']), native)
    for tool in job['tools']:
        verify_file(tool, ROOT)
    for label, doc, blob in (('original', original, b), ('rotation_control', control, binary)):
        model = job[label]
        path = native / model['file']
        stored, actual = load(path)
        require(stored == doc and actual == blob, 'Native probe changed selected animation or skin')
        validator = path.with_suffix('.glb.gltf.json')
        fields(model, sha256=fingerprint(path)['sha256'], validator=fingerprint(validator, native))
        result = read(validator)
        fields(result, status='PASS', glb_sha256=model['sha256'])
        fields(result['issues'], numErrors=0)
    return report


def measurements(source_report, geometry, native):
    """Report failed gates individually. Passing a control cannot repair the original."""
    src = source_report['evidence']
    rows = geometry['samples']
    return dict(source_blender=native['original']['status'], rotation_control=native['rotation_control']['status'],
                source_contact=src['contact_pass'], source_loop=src['loop_pass'],
                mpfb_contact=geometry['contact_pass'], mpfb_strain=geometry['strain_pass'],
                mpfb_loop=geometry['loop_pass'], original_directions=geometry['source_direction_pass'],
                samples=len(rows), holdouts=len(geometry['holdouts']), floor_ticks=geometry['patch_slip']['samples'],
                wrists={side: sum(r['wrists'][side]['strain']['passed'] for r in rows) for side in ('L', 'R')},
                whole_hand={side: sum(r['wrists'][side]['hand_strain']['passed']
                                      for r in rows + geometry['holdouts']) for side in ('L', 'R')})


def loop_witness(first, last):
    """Bound the seam left by *any* single rigid alignment of the endpoint skins.

    A pair distance cannot change under rigid motion. By the triangle
    inequality, one endpoint must miss by at least half its change. Search
    from extremal displacements instead of building an N by N distance table.
    A small lower bound does not establish that an alignment exists.
    """
    from itertools import product
    import numpy as np

    first, last = np.asarray(first, dtype=float), np.asarray(last, dtype=float)
    require(first.shape == last.shape and first.ndim == 2 and first.shape[1] == 3 and len(first) >= 2
            and np.isfinite(first).all() and np.isfinite(last).all(), 'Invalid endpoint surfaces')
    delta = last - first
    axes = np.array([axis for axis in product((-1, 0, 1), repeat=3) if any(axis)])
    seeds = np.unique((axes @ delta.T).argmax(axis=1))
    best = None
    for i in seeds:
        before, after = (np.linalg.norm(points - points[i], axis=1) for points in (first, last))
        change = abs(after - before)
        change[i] = -1.
        j = change.argmax()
        if best is None or change[j] > best[0]:
            best = (float(change[j]), [int(i), int(j)], float(before[j]), float(after[j]))
    change, pair, start, end = best
    return dict(vertices=pair, start_distance_m=start, end_distance_m=end,
                rigid_seam_lower_bound_m=change / 2, sampled_anchors=len(seeds))


def endpoint_evidence(review, name, expected):
    """Use the same float32 vertices the independent consumers received."""
    import numpy as np

    plan = checked_report(review / name, expected)
    endpoints = [plan['samples'][0], plan['samples'][-1]]
    # glTF stores duration as float32. The sampling plan uses exact frame
    # fractions, including a final time such as 37/24 on the source clock.
    fields(plan, fps=FPS)
    end = round(plan['duration_s'] * FPS) / FPS
    require(end > 0 and float(np.float32(end)) == plan['duration_s'] and
            [row['time'] for row in endpoints] == [0., end], 'Incomplete loop endpoints')
    surfaces = []
    for row in endpoints:
        require(re.fullmatch(r'(?:source-)?sample-[0-9]+-surface\.f32', row['surface']), 'Invalid endpoint path')
        path = review / row['surface']
        raw = path.read_bytes()
        require(digest(raw) == row['sha256'] and len(raw) == row['vertices'] * 12,
                'Changed loop endpoint surface')
        surfaces.append(np.frombuffer(raw, dtype='<f4').reshape(-1, 3))
    return dict(loop_witness(*surfaces), plan_sha256=expected['sha256'],
                surface_sha256=[row['sha256'] for row in endpoints])


def checked_report(path, expected):
    """Derive gates only from the very bytes bound to the verified ZIP."""
    raw = path.read_bytes()
    fields(expected, path=path.relative_to(ROOT).as_posix(), sha256=digest(raw))
    return json_record(raw)


def assess(out, review, archive_hash, native, native_hash):
    """Reproduce the diagnostic with the dedicated receiver before reporting any gates."""
    from motion_clip_review import check_archive, local_recipe

    key = out.name
    require(out.name == review.name == native.name and len({out, review, native}) == 3,
            'Expected separate runs for the exact same variation')
    request = recipe(key)
    require((out / 'add-exercise.json').read_bytes() == encoded(request) + b'\n',
            'Exercise recipe differs from current checked inputs')
    identity = request['source']
    with (review / 'diagnostic.zip').open('rb') as stream:
        archive = stream.read(MAX_BYTES + 1)
    require(len(archive) <= MAX_BYTES and digest(archive) == archive_hash, 'Review ZIP fingerprint differs')
    native_result = verify_native_source(native, review, identity, native_hash)
    checked = local_recipe(review)
    check_archive(archive, archive_hash, checked)
    require((review / 'recipe.json').read_bytes() == encoded(checked) + b'\n', 'Changed local export recipe')
    fields(checked, variation_id=key, profile=identity['profile'])
    fields(checked['source_rights'], status='documented', motion_license=identity['license'])
    fields(checked['motion']['source'], sha256=request['normalized_sha256'])
    fields(checked['review'], engineering='BLOCKED', movement='pending', appearance='pending', public_ready=False)
    evidence = checked['review']['evidence']
    fields(evidence['source.json'], sha256=native_result['source']['sha256'])
    fields(evidence['source-plan.json'], sha256=native_result['plan_sha256'])
    source_report = checked_report(review / 'source.json', evidence['source.json'])
    geometry = checked_report(review / 'geometry.json', checked['equipment_contact']['evidence']['geometry'])
    fields(source_report, profile=identity['profile'], animation_sha256=identity['animation_sha256'],
           source=identity['pack'], notice=identity['notice'], index=identity['index'])
    # Revalidate after the long replay, including the reference and rights files.
    require(recipe(key) == request and (out / 'add-exercise.json').read_bytes() == encoded(request) + b'\n',
            'Exercise inputs changed during replay')
    return dict(schema=ASSESSMENT, request=request, engineering='BLOCKED', validated_export=False,
                public_ready=False, integrity='PASS', human_review=request['human_review'],
                gates=measurements(source_report, geometry, native_result),
                endpoint_witnesses={rig: endpoint_evidence(review, name, evidence[name])
                                    for rig, name in [('source', 'source-plan.json'), ('mpfb', 'parity-samples.json')]},
                export=dict(review_run=review.parent.name, native_run=native.parent.name,
                            native_sha256=native_hash, archive_sha256=archive_hash,
                            captures_sha256=checked['capture_archive']['sha256'],
                            recipe_sha256=digest(encoded(checked) + b'\n'), rig=checked['rig'],
                            outputs=checked['outputs'], geometry=checked['equipment_contact']['evidence']['geometry'],
                            retarget=evidence['retarget.json']),
                checker=fingerprint(Path(__file__)))


def check(run, key, review, archive_hash, native, native_hash):
    out = folder(run, key)
    record = assess(out, folder(review, key), archive_hash, folder(native, key), native_hash)
    path = out / 'assessment.json'
    if path.exists():
        require(path.read_bytes() == encoded(record) + b'\n', 'Stored assessment differs from replay')
    else:
        write(path, record)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='show registered diagnostic recipe choices')
    for command in ('prepare', 'prepare-batch', 'check'):
        sub = commands.add_parser(command, allow_abbrev=False)
        sub.add_argument('run')
        if command == 'prepare-batch':
            sub.add_argument('variations', nargs='+', choices=PROFILES, metavar='EXACT_VARIATION')
            sub.add_argument('--family-recipe', action='store_true',
                             help='prepare versioned source, rig and family quality receipts under outputs/factory28-*')
            sub.add_argument('--retarget', action='store_true',
                             help='build diagnostic MPFB GLB and geometry in outputs/factory29-* (requires --family-recipe)')
        else:
            sub.add_argument('variation', choices=PROFILES)
        if command == 'check':
            sub.add_argument('--review', required=True)
            sub.add_argument('--sha256', required=True, help='independently recorded diagnostic ZIP SHA-256')
            sub.add_argument('--native', required=True)
            sub.add_argument('--native-sha256', required=True,
                             help='independently recorded original source-native.json SHA-256')
    args = parser.parse_args()
    if args.command == 'list':
        print(encoded(dict(schema='fms-add-exercise-choices/1', source_status='unchecked',
                           validated_export=False, public_ready=False,
                           choices=[dict(variation_id=key, clip=profile.clip, asset=profile.asset,
                                         contact=profile.contact, grip=profile.grip, equipment=[],
                                         generation_state='diagnostic')
                                    for key, profile in sorted(PROFILES.items())])).decode())
        return 0
    if args.command == 'prepare-batch':
        if args.retarget and not args.family_recipe:
            parser.error('--retarget requires --family-recipe')
        scope = 'factory29' if args.retarget else 'factory28'
        receipt_run = scope + '-' + args.run if args.family_recipe else None
        try:
            directory(args.run)
            scratch = ROOT / 'outputs' / (scope + '-' + args.run)
            if args.retarget:
                require(scratch.resolve() == scratch, 'Unexpected retarget scope')
            report = prepare_batch(args.run, args.variations,
                                   profiles=PROFILES,
                                   folder=(lambda run, key: family_folder(run, key, scope=scope))
                                   if args.family_recipe else folder,
                                   recipe=(lambda key: family_recipe(key, scratch_root=scratch)) if args.retarget
                                   else family_recipe if args.family_recipe else recipe,
                                   receipt_run=receipt_run, retarget=retarget_family if args.retarget else None,
                                   progress=lambda line: print(line, file=sys.stderr, flush=True))
        except ValueError as error:
            parser.error(str(error))
        print(encoded(report).decode())
        return 0 if report['status'] == 'PASS' else 1
    if args.command == 'prepare':
        try:
            path = prepare(args.run, args.variation)
        except FileExistsError:
            print('Recipe destination already exists. Use a fresh run ID or prepare-batch to verify reuse.',
                  file=sys.stderr)
            return 1
        except (OSError, ImportError, ValueError) as error:
            print(f'{args.variation}: recipe preparation failed: {error}', file=sys.stderr)
            return 1
        print(path, fingerprint(path)['sha256'], 'source checked, diagnostic only')
        return 0
    inputs = (args.review, args.sha256, args.native, args.native_sha256)
    if not all(inputs) or not all(re.fullmatch('[a-f0-9]{64}', h) for h in inputs[1::2]):
        parser.error('check requires both runs and both independent SHA-256 values')
    try:
        path = check(args.run, args.variation, *inputs)
    except (OSError, ImportError, ValueError) as error:
        print(f'{args.variation}: evidence check failed: {error}', file=sys.stderr)
        return 1
    print(path, fingerprint(path)['sha256'], 'integrity PASS, exercise BLOCKED')
    return 2


if __name__ == '__main__':
    sys.exit(main())
