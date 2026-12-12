"""Pack and reopen an internal animation review using its existing recipe."""

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
from zipfile import BadZipFile, ZIP_STORED, ZipFile

from animation_recipe import ROOT, recipe_references, verify_recipe
from squat_portable import MAX_BYTES, encoded, json_record


SCHEMA = 'fms-animation-review/1'
RECORDS = {'manifest.json', 'recipe.json'}
CURL = 'standing-single-arm-dumbbell-supinated-biceps-curl'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files, recipe):
    return dict(
        schema=SCHEMA, variation_id=recipe['variation_id'],
        approval=dict(engineering=recipe['review']['engineering'],
                      contact=recipe['equipment_contact']['status'],
                      movement=recipe['review']['movement'], appearance=recipe['review']['appearance'],
                      source_rights=recipe['source_rights']['status'], public_ready=False),
        files={name: dict(sha256=digest(data), bytes=len(data)) for name, data in sorted(files.items())},
    )


def review_references(recipe, variation):
    files = recipe_references(recipe, variation)
    if files.keys() & RECORDS:
        raise ValueError('A recipe input uses a reserved archive name')
    if recipe['rig'] is None or recipe['motion'] is None or not {'glb', 'loop'} <= recipe['outputs'].keys():
        raise ValueError('An animation review requires the rig, motion, GLB and recording')
    return files


def read_members(data, variation, expected_sha256=None):
    """Check the envelope and return its exact bytes. No exercise verdict yet."""
    if len(data) > MAX_BYTES or (expected_sha256 is not None and digest(data) != expected_sha256):
        raise ValueError('Review ZIP size or fingerprint differs')
    with ZipFile(BytesIO(data)) as archive:
        entries = archive.infolist()
        names = {entry.filename for entry in entries}
        if (len(entries) != len(names) or not RECORDS <= names or
                sum(entry.file_size for entry in entries) > MAX_BYTES or
                any(entry.is_dir() or entry.compress_type != ZIP_STORED or
                    entry.orig_filename != entry.filename for entry in entries)):
            raise ValueError('Review ZIP contains ambiguous or unsupported members')
        recipe = json_record(archive.read('recipe.json'))
        references = review_references(recipe, variation)
        if names != references.keys() | RECORDS:
            raise ValueError('Review ZIP is missing recipe members or has extra files')
        files = {name: archive.read(name) for name in names - {'manifest.json'}}
        if any(digest(files[name]) != expected['sha256'] for name, expected in references.items()):
            raise ValueError('A review ZIP member differs from its recipe')
        raw_manifest = archive.read('manifest.json')
        stored = json_record(raw_manifest)
        if encoded(stored) != encoded(manifest(files, recipe)):
            raise ValueError('Review ZIP manifest differs from the recipe or file bytes')
        files['manifest.json'] = raw_manifest
    return recipe, files


def reopen(data, variation, expected_sha256=None):
    """Recheck a curl's evidence before returning any of its declared verdicts."""
    recipe, files = read_members(data, variation, expected_sha256)
    if variation == CURL:
        from curl_review import verify_curl
        verify_curl(recipe, files)
    return recipe


def package(recipe_path, variation, root=ROOT):
    from squat_review_archive import archive_bytes

    recipe_bytes = recipe_path.read_bytes()
    recipe = json_record(recipe_bytes)
    verify_recipe(recipe, variation, root)
    references = review_references(recipe, variation)
    files = {name: (root/name).read_bytes() for name in references}
    files['recipe.json'] = recipe_bytes
    record = manifest(files, recipe)
    files['manifest.json'] = (json.dumps(record, indent=2, allow_nan=False) + '\n').encode()
    data = archive_bytes(files)
    reopen(data, variation)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    pack = sub.add_parser('pack')
    pack.add_argument('recipe', type=Path)
    pack.add_argument('zip', type=Path)
    verify = sub.add_parser('verify')
    verify.add_argument('zip', type=Path)
    verify.add_argument('--sha256')
    for command in (pack, verify):
        command.add_argument('--variation', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'pack':
            data = package(args.recipe, args.variation)
            with args.zip.open('xb') as stream:
                stream.write(data)
        else:
            if args.variation == CURL and not args.sha256:
                raise ValueError('Supply the expected curl ZIP fingerprint with --sha256')
            with args.zip.open('rb') as stream:
                data = stream.read(MAX_BYTES + 1)
        recipe = reopen(data, args.variation, getattr(args, 'sha256', None))
        print(json.dumps(dict(integrity='PASS', variation=args.variation, sha256=digest(data),
                              engineering=recipe['review']['engineering'],
                              contact=recipe['equipment_contact']['status'], public_ready=False)))
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError,
            RuntimeError, BadZipFile) as error:
        parser.exit(1, f'Review ZIP NOT VERIFIED. {error}\n')


if __name__ == '__main__':
    main()
