"""Replay a batch of exact local reviews. Never infer a variation from a ZIP."""

import argparse
from contextlib import redirect_stdout
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from subprocess import SubprocessError
import sys
from zipfile import BadZipFile, ZipFile

from animation_recipe_archive import digest, reopen
import carry_review
from exercise_variations import CARRY, CURL, SQUAT
from squat_portable import COMPONENT_NOTICES, MAX_BYTES, fields, json_record, require, verify_archive


def pinned_bytes(path, checksum, limit):
    require(isinstance(checksum, str) and re.fullmatch('[a-f0-9]{64}', checksum), 'Expected an exact SHA-256')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit and digest(raw) == checksum, 'Review size or SHA-256 differs')
    return raw


def recipe_files(recipe):
    rights = recipe['source_rights']
    return dict(motion_sha256=recipe['motion']['source']['sha256'], rig_sha256=recipe['rig']['source']['sha256'],
                rights=rights['status'], motion_license=rights['motion_license'],
                rights_evidence={k: v['sha256'] for k, v in rights['evidence'].items()},
                outputs={k: v['sha256'] for k, v in recipe['outputs'].items()})


def check_zip(key, path, expected):
    require(key in (SQUAT, CARRY, CURL), 'No standalone ZIP receiver for this variation')
    raw = pinned_bytes(Path(path), expected, MAX_BYTES)
    if key == SQUAT:
        manifest, files, _ = verify_archive(raw, expected)
        provenance = json_record(files['provenance.json'])
        notices = ['ATTRIBUTION.md', *('licenses/' + name for name in COMPONENT_NOTICES)]
        return dict(archive_sha256=expected, engineering=manifest['approval']['technical'],
                    motion_sha256=digest(files[manifest['motion']]), rig_sha256=provenance['parent_glb_sha256'],
                    rights='documented', motion_license=provenance['motion']['license'],
                    rights_evidence={name: digest(files[name]) for name in notices},
                    camera=manifest['presentation']['camera'],
                    outputs=dict(glb=digest(files[manifest['model']]),
                                 loop=digest(files[manifest['presentation']['preview']])))
    extra = {}
    if key == CARRY:
        # Includes the original v1/v2 archives. Only the loaded v3/v4 studies
        # are accepted by the separate Exercise Studio playback route.
        carry_review.browser_review(raw, expected, include_assets=False)
        with ZipFile(BytesIO(raw)) as archive:
            recipe = json_record(archive.read('recipe.json'))
            extra['stride'] = json_record(archive.read(recipe['motion']['source']['path']))['schema']
    else:
        # The exact curl branch of reopen invokes verify_curl on the full study.
        recipe = reopen(raw, CURL, expected)
    return dict(archive_sha256=expected, engineering=recipe['review']['engineering'],
                contact=recipe['equipment_contact']['status'], **recipe_files(recipe), **extra)


def check_assessment(key, run, expected):
    # The separate assessment pin binds both the primary archive and original
    # Blender probe. A loose assessment or a diagnostic ZIP alone is insufficient.
    from add_exercise import ASSESSMENT, assess, encoded, folder

    out = folder(run, key)
    path = out / 'assessment.json'
    raw = pinned_bytes(path, expected, 65536)
    record = json_record(raw)
    fields(record, schema=ASSESSMENT, integrity='PASS', engineering='BLOCKED', public_ready=False,
           validated_export=False)
    fields(record['request']['source']['profile'], variation_id=key)
    export = record['export']
    with redirect_stdout(sys.stderr):
        replay = assess(out, folder(export['review_run'], key), export['archive_sha256'],
                        folder(export['native_run'], key), export['native_sha256'])
    require(raw == encoded(replay) + b'\n' == path.read_bytes(), 'Assessment differs from the checked replay')
    review = folder(export['review_run'], key)
    recipe = json_record(pinned_bytes(review / 'recipe.json', export['recipe_sha256'], MAX_BYTES))
    return dict(assessment_sha256=expected, archive_sha256=export['archive_sha256'],
                captures_sha256=export['captures_sha256'], original_probe_sha256=export['native_sha256'],
                engineering=replay['engineering'], gates=replay['gates'], **recipe_files(recipe))


def check_family(key, run, expected, source_sha, native_sha, media_sha):
    from exercise_family_acceptance import check

    pins = [expected, source_sha] + [pin for pin in (native_sha, media_sha) if pin is not None]
    require(all(isinstance(pin, str) and re.fullmatch('[a-f0-9]{64}', pin) for pin in pins),
            'Expected an exact family evidence SHA-256')
    with redirect_stdout(sys.stderr):
        return check(run, key, expected, source_sha=source_sha, native_sha=native_sha, media_sha=media_sha)


def check_batch(packages, assessments, families=()):
    results = []
    for kind, check, inputs in (('zip', check_zip, packages), ('assessment', check_assessment, assessments),
                                ('family', check_family, families)):
        for key, location, expected, *pins in inputs:
            row = dict(variation_id=key, kind=kind, expected_sha256=expected, public_ready=False)
            try:
                evidence = check(key, location, expected, *pins)
                row.update({'integrity': 'PASS'} | evidence)
            except (OSError, ImportError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError,
                    RuntimeError, BadZipFile, SubprocessError, AssertionError, struct.error) as error:
                row.update(integrity='NOT VERIFIED', error=str(error))
            results.append(row)
    require(results, 'Supply at least one review')
    verified = [r for r in results if r['integrity'] == 'PASS']
    blocked = sum(r['engineering'] == 'BLOCKED' for r in verified)
    report = dict(schema='fms-exercise-review-check/1', reviews=results, verified=len(verified),
                  distinct_variations=len({r['variation_id'] for r in verified}), blocked=blocked,
                  public_ready=False)
    return report, 1 if len(verified) != len(results) else 2 if blocked else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--zip', nargs=3, action='append', default=[], metavar=('ID', 'FILE', 'SHA256'))
    parser.add_argument('--assessment', nargs=3, action='append', default=[], metavar=('ID', 'RUN', 'SHA256'))
    parser.add_argument('--family', nargs=6, action='append', default=[],
                        metavar=('ID', 'RUN', 'MANIFEST_SHA', 'SOURCE_RECEIPT_SHA', 'NATIVE_SHA', 'MEDIA_SHA'),
                        help='Replay a factory29 diagnostic. Use - for absent native or media evidence.')
    args = parser.parse_args()
    if not args.zip and not args.assessment and not args.family:
        parser.error('Supply at least one --zip, --assessment or --family with independent digests')
    families = [(*row[:4], *(None if pin == '-' else pin for pin in row[4:])) for row in args.family]
    result, code = check_batch(args.zip, args.assessment, families)
    print(json.dumps(result, indent=2, allow_nan=False))
    sys.exit(code)
