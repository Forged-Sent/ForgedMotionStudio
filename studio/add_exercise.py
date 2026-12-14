"""Prepare or check a research candidate. This command cannot register a builder."""

import argparse
from pathlib import Path
import re
import sys

from animation_recipe import ROOT, fingerprint, verify_file
from animation_recipe_archive import digest
from exercise_research import indexed, research_index
from exercise_research_sources import provenance
from motion_clips import (CATALOG, LIBRARY_PATH, OUTPUT, PROFILES, candidate, checked_profile,
                          directory, encoded, open_pack, selected, structure, write)
from squat_portable import MAX_BYTES, fields, json_record, require


SCHEMA = 'fms-add-exercise/1'
ASSESSMENT = 'fms-exercise-assessment/1'
STATUS_FIELDS = {'action', 'generation_state', 'movement_approved', 'appearance_approved', 'human_approved',
                 'public_ready', 'validated_export', 'engineering', 'human_review', 'technique_match'}

# An editorial family and a retarget policy are different vocabularies.
# Neither a catalog edit nor a similar animation title can select a policy.
POLICIES = {
    'stance-flight': ('jumping-jack', 'jump', 'no-hand-load', ['sole.L', 'sole.R']),
    'palm-toe-support': ('push-up', 'push', 'palm-support', ['palm.L', 'palm.R', 'toe.L', 'toe.R']),
}


def asset_reference(asset):
    path = asset.get('file')
    return f"{path}#{asset['clip']}" if asset.get('clip') else path


def source(key, research, references, packs):
    """Resolve by exact variation, then verify the reverse file + clip lookup too."""
    profile = candidate(key)
    spec = checked_profile(profile)
    fields(profile, variation_id=key, generation_state='diagnostic', technique_match='unverified',
           movement_approved=False, public_ready=False)
    rows = [row for row in research['variations'] if row['id'] == key]
    require(len(rows) == 1, 'Expected one exact research variation')
    reference, = rows
    fields(reference, family=profile['reference_family'], equipment=[], review_status='unreviewed')
    require((reference['family'], spec.family, spec.grip, profile['required_surfaces']) == POLICIES.get(spec.contact),
            'Unsupported reference family, motion family or support policy')
    variation = indexed(CATALOG.read_bytes())[key]
    require(not variation.keys() & STATUS_FIELDS and digest(encoded(variation)) == profile['reference_sha256'],
            'Unexpected variation or supplied exercise status')

    # Library.motion_for_ref returns the first match. Reject ambiguous aliases
    # and duplicate JSON keys before accepting a source for developer intake.
    raw = LIBRARY_PATH.read_bytes()
    library = json_record(raw)
    fields(library, format='opengym3d-asset-library/1')
    assets = library['assets']
    pack_index, = [a for a in assets if a['id'] == 'motion/cc0/pack-index']
    fields(pack_index, type='reference', license='CC0-1.0', commercial_use=True)
    path = spec.pack.path.relative_to(ROOT / 'motions').as_posix()
    matches = [a for a in assets if a['id'] == spec.asset or
               (a['type'] == 'motion' and asset_reference(a) == path + '#' + spec.clip)]
    require(len(matches) == 1 and digest(encoded(matches[0])) == profile['asset_record_sha256'],
            'Missing or ambiguous motion asset')
    asset, = matches
    fields(asset, type='motion', id=spec.asset, file=path, clip=spec.clip, format='glb',
           license='CC0-1.0', commercial_use=True)
    require(not (asset.keys() | pack_index.keys()) & (STATUS_FIELDS | {'approval'}),
            'An asset cannot supply exercise status')
    require(isinstance(asset['source'], str) and asset['source'].strip(), 'Missing source provenance')
    if spec.pack not in packs:
        packs[spec.pack] = open_pack(spec.pack)
    g, b, pack = packs[spec.pack]
    fields(pack, license=asset['license'], rig=asset['rig'], rig_sha256=profile['rig_sha256'])
    fields(pack['notice'], sha256=profile['notice_sha256'])
    fields(pack['source'], sha256=profile['source_sha256'])
    (index, animation), = [(i, a) for i, a in enumerate(g['animations']) if a['name'] == spec.clip]
    info = structure(g, b, animation)
    catalog = fingerprint(CATALOG)
    fields(catalog, sha256=research['variations_sha256'])
    return dict(profile=profile, license=asset['license'], pack=pack['source'], notice=pack['notice'],
                index=index, animation_sha256=digest(encoded(animation)), fps=info['fps'],
                duration_s=info['duration_s'], targets=info['targets'], rig=pack['rig'],
                mapping_sha256=pack['mapping_sha256'], catalog=catalog, registry_sha256=digest(raw),
                reference_digest=digest(encoded(reference)),
                evidence={rid: references[rid]['sha256'] for rid in reference['reference_ids']})


def recipe(key):
    """Compile immutable inputs from the actual source, without needing any MPFB exports."""
    research = research_index()
    identity = source(key, research, provenance(research), {})
    motion, receipt = selected(identity['profile'])
    fields(receipt, **{k: identity[k] for k in ('profile', 'index', 'animation_sha256', 'notice',
           'license', 'duration_s', 'fps', 'targets', 'catalog', 'rig', 'mapping_sha256')},
           source=identity['pack'])
    fields(receipt['registry'], sha256=identity['registry_sha256'])
    return dict(schema=SCHEMA, source=identity, normalized_sha256=digest(encoded(motion) + b'\n'),
                frames=len(motion['frames']), format=motion['format'], retarget='pending',
                export='pending', human_review=dict(movement='pending', appearance='pending'),
                validated_export=False, public_ready=False)


def folder(run, key):
    require(isinstance(key, str) and key in PROFILES, 'Unknown motion profile')
    path = directory(run) / key
    require(path.resolve() == path and path.is_relative_to(OUTPUT), 'Unexpected motion directory')
    return path


def prepare(run, key):
    record = recipe(key)
    out = folder(run, key)
    out.mkdir(parents=True)
    write(out / 'add-exercise.json', record)
    return out / 'add-exercise.json'


def verify_native_source(native, review, identity, expected_hash):
    """Tie the separate Blender source probe to the very same action and sampled poses."""
    from heatsy_gltf import load
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_review import read
    from motion_clip_source_native import subdivide_rotations, verify_native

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
    fields(job, schema='fms-source-native/1', variation=key, clip=identity['profile']['clip'],
           pack=identity['pack'], notice=identity['notice'], animation_sha256=identity['animation_sha256'],
           source=fingerprint(native / 'source.json', native), binary_sha256=digest(b),
           subdivisions=SUBDIVISIONS, rotation_samplers=changed, public_ready=False, movement_approved=False)
    plan = read(review / 'source-plan.json')
    verify_native(job, report, plan)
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
                wrists={side: sum(r['wrists'][side]['strain']['passed'] for r in rows) for side in ('L', 'R')})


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
    parser.add_argument('command', choices=('prepare', 'check'))
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--review')
    parser.add_argument('--sha256', help='independently recorded diagnostic ZIP SHA-256')
    parser.add_argument('--native')
    parser.add_argument('--native-sha256', help='independently recorded original source-native.json SHA-256')
    args = parser.parse_args()
    inputs = (args.review, args.sha256, args.native, args.native_sha256)
    if args.command == 'prepare':
        if any(value is not None for value in inputs):
            parser.error('prepare accepts only a new run and exact variation ID')
        path = prepare(args.run, args.variation)
        print(path, fingerprint(path)['sha256'], 'source checked, diagnostic only')
        return 0
    if not all(inputs) or not all(re.fullmatch('[a-f0-9]{64}', h) for h in inputs[1::2]):
        parser.error('check requires both runs and both independent SHA-256 values')
    path = check(args.run, args.variation, *inputs)
    print(path, fingerprint(path)['sha256'], 'integrity PASS, exercise BLOCKED')
    return 2


if __name__ == '__main__':
    sys.exit(main())
