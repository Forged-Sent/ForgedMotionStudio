"""Compile a private authoring catalog and export an explicit selection through the batch receiver."""

import argparse
from base64 import b64encode
from collections import Counter
from itertools import product
from pathlib import Path
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import consumer_batch as batch
import consumer_bundle as bundle
from consumer_inventory import inventory_for
import consumer_library as library
import consumer_recipes as recipes
from consumer_source import read_limited
from consumer_studio import FilmProblem, StudioReviews
from exercise_variations import SOURCES, catalog, request_for
from fns_crosswalk import SETUPS, crosswalk
from squat_portable import MAX_BYTES, digest, encoded, fields, json_record, require


SCHEMA = 'fms-authoring-catalog/1'
SELECTION = 'fms-authoring-selection/1'
MAX_INDEX = 4 * 1024 * 1024
MAX_SELECTION = 64 * 1024


def research_rows():
    """Retain reference IDs and evidence identity. Reference rights never become motion rights."""
    from exercise_research import research_snapshot

    index, refs = research_snapshot()
    rows = {}
    for item in index['variations']:
        key = item['id']
        evidence = {rid: refs[rid]['sha256'] for rid in item['reference_ids']}
        rows[key] = dict(name=item['name'], family=item['family'], equipment=item['equipment'],
                         inspected=item['inspected_references'], references_sha256=evidence,
                         gaps=len(item['missing_evidence']), conflicts=len(item['source_conflicts']),
                         status=item['reference_status'], rights='external', redistribution_approved=False)
    return dict(variations_sha256=index['variations_sha256'], evidence_sha256=digest(encoded([index, refs])),
                families=len(index['families']), references=len(refs)), rows


def settings_for(row, profile):
    """Only emit importable settings for an exact request with checked local inputs and tools."""
    if row['action'] != 'generate':
        return []
    key = row['variation_id']
    builder = profile.get('source', {}).get('builder')
    if builder:
        fields(builder, schema=SOURCES, variation_id=key, capability_sha256=row['capability_sha256'])
    params = row['parameters']
    choices = []
    for values in product(*(spec['choices'] for spec in params.values())):
        settings = dict(zip(params, values, strict=True))
        request = request_for(key, settings)
        reason = profile.get('input_problem', 'inputs')
        pin = None
        if builder and profile['scope'] != 'NOT VERIFIED':
            check, = [c for c in builder['checks'] if c['arm_path'] == settings.get('arm_path')]
            if builder['missing_tools']:
                reason = 'missing tools · ' + ', '.join(builder['missing_tools'])
            elif check['state'] == 'checked':
                pin = check['inputs_sha256']
                require(check['input_count'] > 0 and re.fullmatch('[0-9a-f]{64}', pin), 'Invalid build inputs')
                reason = None
            else:
                reason = check.get('problem') or check['state']
        choices.append(dict(parameters=settings, problem=reason, inputs_sha256=pin,
                            request=request if pin else None))
    return choices


def declared_contacts(key, research):
    """A missing pack must not hide the installed solver's requirements or imply a measurement."""
    try:
        from motion_clips import CONTACTS, POLICIES, PROFILES
    except ImportError:
        return None  # The motion module itself requires the scientific dependencies.
    motion = PROFILES[key]
    require((research['family'], motion.family, motion.grip, motion.constraint) == POLICIES[motion.contact],
            'Reference family conflicts with declared contact policy')
    return dict(family=motion.family, equipment={}, contact_profile=motion.contact,
                required_surfaces=list(CONTACTS[motion.contact]), constraint=motion.constraint)


def variations_for(report, references, reviews):
    """Join on complete IDs only. Neither source family names nor research labels are Studio adapters."""
    profiles = {p['variation_id']: p for p in inventory_for(report, reviews)['variations']}
    studio = {r['variation_id']: r for r in catalog()['variations']}
    require(profiles.keys() == report['profiles'].keys() and studio.keys() <= profiles.keys(),
            'Incomplete authoring profiles')
    rows = {}
    for key in sorted(references.keys() | profiles.keys()):
        research, profile, adapter = references.get(key), profiles.get(key), studio.get(key)
        if adapter:
            fields(profile, capability_sha256=adapter['capability_sha256'], equipment=adapter['equipment'])
            policy = recipes.requirements(key)
            if research:
                require(policy['family'] == research['family'], 'Studio and reference families disagree for ' + key)
        else:
            require(research is not None, 'Missing reference for source profile')
            policy = declared_contacts(key, research) if profile else None
        if policy:
            if 'requirements' in profile:
                fields(profile, requirements=policy)
            profile['requirements'] = policy
        if profile and research:
            require(sorted(profile['equipment']) == sorted(research['equipment']),
                    'Reference and motion equipment disagree for ' + key)
        rows[key] = dict(variation_id=key, name=adapter['display_name'] if adapter else research['name'],
                         research=research, profile=profile,
                         settings=settings_for(adapter, profile) if adapter else [],
                         mapping=profile['mapping'] if profile else 'unmapped',
                         status=profile['status'] if profile else 'RESEARCH_ONLY',
                         public_ready=False)
    return rows


def film_for(row, variations, installed):
    """A registration can survive a missing ZIP. A selectable export cannot."""
    binding, source = row['binding'], row['source']
    key = binding['variation_id']
    profile = variations[key]['profile']
    require(binding in profile['bindings'], 'Missing exact film binding')
    issue = None
    if profile['private_export'] != 'REQUIRES_REGISTERED_REVIEW':
        issue = profile.get('input_problem', 'inputs')
    else:
        try:
            batch.inputs(row, installed.locate(row))
        except FilmProblem as error:
            issue = str(error)
        if not issue and not all(shutil.which(tool) for tool in ('ffmpeg', 'ffprobe')):
            issue = 'decoder'
    return dict(film_id=row['film_id'], binding=binding, problem=issue, source_sha256=row['source_sha256'],
                rights_sha256=row['rights_sha256'], review_sha256=source['review_sha256'],
                motion_sha256=source['motion']['sha256'], timeline_sha256=batch.timeline(row),
                renderer=source['renderer'], tools_sha256=digest(encoded(source['tools'])),
                media_sha256={name: source['files_sha256'][name] for name in ('model.glb', 'poster.png', 'preview.mp4')},
                contact_samples=source['evidence']['samples'], evidence_sha256=digest(encoded(source['evidence'])),
                parameters=source['request']['parameters'], presentation=source['presentation'],
                review=row['review'], technique_review=row['technique_review'], public_ready=False)


def compile_catalog(movements, workouts, recipe_input, runs, reviews=()):
    """Check every recipe against current policy and the independent digest, even for direct callers."""
    book = recipes.read_catalog(*recipe_input) if recipe_input is not None else None
    report = crosswalk(movements)
    lookup = library.project(movements, workouts)
    installed = StudioReviews(runs)
    revision, references = research_rows()
    variations = variations_for(report, references, reviews)
    rows = book['recipes'] if book else []
    films = [film_for(row, variations, installed) for row in rows]
    counts = [Counter(key for day in lookup['days'] if library.active(day, enabled)
                      for key in day['exercises']) for enabled in (False, True)]
    uses = {key: dict(standard=counts[0][key], fourth_day=counts[1][key]) for key in report['movement_ids']}
    ready = [f for f in films if f['problem'] is None]
    settings = [s for v in variations.values() for s in v['settings'] if s['request']]
    summary = dict(report['summary'], research=len(references), profiles=len(report['profiles']),
                   diagnostic_reviews=len(reviews),
                   variations=len(variations), research_only=len(variations) - len(report['profiles']),
                   checked_settings=len(settings), builders=len({s['request']['variation_id'] for s in settings}),
                   catalog_films=len(films), selectable_films=len(ready),
                   selectable_variations=len({f['binding']['variation_id'] for f in ready}))
    index = dict(schema=SCHEMA, movements_sha256=report['movements_sha256'], workouts_sha256=library.WORKOUTS_SHA256,
                 crosswalk_sha256=digest(encoded(report)), recipes_sha256=recipe_input[1] if book else None,
                 research=revision, summary=summary, variations=variations, films=films, setups=list(SETUPS),
                 pairs=report['pairs'], slots=uses, review=recipes.human_gates(), technique_review='pending',
                 development_only=True, public_ready=False)
    return index, book


def selection(raw, expected, index):
    """Reconstruct every choice from the current catalog. No paths, implicit setup or model defaults."""
    require(0 < len(raw) <= MAX_SELECTION and digest(raw) == expected, 'Selection size or SHA-256 differs')
    requested = json_record(raw).get('films')
    require(isinstance(requested, list) and 0 < len(requested) <= recipes.MAX_FILMS, 'Choose 1 to 100 films')
    available = {row['film_id']: row for row in index['films']}
    chosen = {}
    for item in requested:
        require(isinstance(item, dict) and isinstance(item.get('film_id'), str)
                and type(item.get('include_model')) is bool, 'Invalid film or model choice')
        fid, model = item['film_id'], item['include_model']
        require(fid in available and fid not in chosen, 'Unknown or duplicate film')
        row = available[fid]
        require(row['problem'] is None, 'Film unavailable. ' + str(row['problem']))
        binding = row['binding']
        chosen[fid] = dict(film_id=fid, movementId=binding['movementId'], equipment=binding['equipment'],
                           variation_id=binding['variation_id'], include_model=model)
    ordered = [chosen[fid] for fid in sorted(chosen)]
    canonical = dict(schema=SELECTION, catalog_sha256=digest(encoded(index)), films=ordered)
    require(encoded(canonical) == raw, 'Selection differs from the exact catalog, variation, movement or setup')
    return chosen


def files_for(index):
    raw = encoded(index)
    require(len(raw) <= MAX_INDEX, 'Oversized authoring catalog')
    here = Path(__file__).parent
    template = (here / 'consumer_authoring.html').read_text(encoding='utf-8')
    script = (here / 'consumer_authoring.js').read_text(encoding='utf-8')
    # The JSON is text, including any </script> in a reference label. Only local code runs.
    data = b64encode(raw).decode('ascii')
    html = template.replace('/*SCRIPT*/', script).replace('/*PIN*/', digest(raw)).replace('/*DATA*/', data)
    return {'catalog.json': raw, 'index.html': html.encode('utf-8')}


def verify(folder, expected, files):
    root = folder.absolute()
    require(root == root.resolve() and digest(files['catalog.json']) == expected,
            'Catalog inputs or independent SHA-256 changed. Build a fresh catalog.')
    batch.contents(root, files)
    for name, data in files.items():
        require(read_limited(root / name, len(data)) == data, 'Authoring file differs. ' + name)


def publish(path, files):
    target = bundle.destination(path)
    require(target == path.absolute() and not target.exists(), 'Choose a new authoring folder')
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as scratch:
        stage = Path(scratch) / 'catalog'
        stage.mkdir()
        for name, data in files.items():
            batch.write(stage / name, data)
        verify(stage, digest(files['catalog.json']), files)
        stage.rename(target)


def export_selection(book, chosen, movements, workouts, runs, out):
    """Both the terminal and Studio export the same exact subset through the measured batch reader."""
    rows = [r for r in book['recipes'] if r['film_id'] in chosen]
    require(len(rows) == len(chosen), 'Incomplete selection')
    raw = encoded(recipes.catalog_for(rows))
    options = argparse.Namespace(out=out, movements=movements, workouts=workouts,
                                 run=runs, source=[], all_models=False, limit_bytes=MAX_BYTES,
                                 model=[fid for fid, item in chosen.items() if item['include_model']])
    return batch.export_book(options, raw, digest(raw))


def execute(args):
    recipe_input = None
    if args.recipes:
        path, pin = args.recipes
        recipe_input = read_limited(Path(path), recipes.MAX_CATALOG), pin
    index, book = compile_catalog(read_limited(args.movements, bundle.MAX_FNS),
                                  read_limited(args.workouts, bundle.MAX_FNS), recipe_input, args.run, args.diagnostic)
    files = files_for(index)
    result = dict(integrity='PASS', catalog_sha256=digest(files['catalog.json']),
                  page_sha256=digest(files['index.html']), summary=index['summary'],
                  development_only=True, public_ready=False)
    if args.command == 'build':
        publish(args.out, files)
    else:
        folder, pin = args.catalog
        verify(Path(folder), pin, files)
        if args.command == 'export':
            path, expected = args.selection
            chosen = selection(read_limited(Path(path), MAX_SELECTION), expected, index)
            root = Path(folder).resolve()
            require(not args.out.resolve().is_relative_to(root), 'Export outside the authoring folder')
            result.update(selection_sha256=expected,
                          batch=export_selection(book, chosen, args.movements, args.workouts, args.run, args.out))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('build', 'verify', 'export'):
        sub = commands.add_parser(command, allow_abbrev=False)
        for option in ('movements', 'workouts'):
            sub.add_argument('--' + option, type=Path, action=bundle.SingleValue, required=True)
        sub.add_argument('--recipes', nargs=2, metavar=('FILE', 'SHA256'), action=bundle.SingleValue,
                         required=command == 'export')
        sub.add_argument('--run', action='append', default=[], help='Additional exact Studio run ID')
        sub.add_argument('--diagnostic', nargs=3, metavar=('VARIATION', 'ZIP', 'SHA256'), action='append',
                         default=[], help='Attach a sealed carry or curl review without enabling export')
        if command != 'verify':
            sub.add_argument('--out', type=Path, action=bundle.SingleValue, required=True)
        if command != 'build':
            sub.add_argument('--catalog', nargs=2, metavar=('FOLDER', 'SHA256'), action=bundle.SingleValue, required=True)
        if command == 'export':
            sub.add_argument('--selection', nargs=2, metavar=('FILE', 'SHA256'), action=bundle.SingleValue, required=True)
    try:
        print(encoded(execute(parser.parse_args())).decode('ascii'))
    except (OSError, ImportError, ValueError, TypeError, AttributeError, IndexError, KeyError, RecursionError,
            RuntimeError, OverflowError, AssertionError, BadZipFile, struct.error, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, ValueError) else 'Check catalog inputs, local files and tools.'
        print(encoded(dict(integrity='NOT VERIFIED', public_ready=False, error=reason)).decode('ascii'))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
