"""Build or verify a private offline library of unchanged consumer ZIPs for the Forged plan."""

import argparse
from pathlib import Path
import re
import struct
import subprocess
from zipfile import BadZipFile

import consumer_bundle as bundle
from consumer_inventory import WORKOUTS_SHA256, plan_days
import consumer_recipes as recipes
from consumer_source import read_limited
from fns_crosswalk import CANDIDATES, MOVEMENTS_SHA256, SETUPS, candidate, crosswalk, profiles, select_preview
from squat_portable import MAX_BYTES, digest, encoded, fields, json_record, require


SCHEMA = 'fms-consumer-library/1'
# Independent projection of the two pinned content files. An offline receiver
# cannot trust a new plan slot, setup or display name just because it was rehashed.
LOOKUP_SHA256 = '73e1cda0bb8f364cad6bd00ca9eb49ff03cfcc7f18430ec56edd357163c40b7b'
MAX_INDEX = 1024 * 1024
MAX_PLAYER = 2 * 1024 * 1024
MAX_PREVIEW_ZIP = 1024 * 1024


def project(movements, workouts):
    report = crosswalk(movements)
    names = {key: {} for key in report['movement_ids']}
    for row in report['pairs']:
        names[row['movementId']][row['equipment']] = [row['displayName'], row['weightMode']]
    days = [dict(templateDay=d['templateDay'], sessionType=d['sessionType'],
                 exercises=[item[0] for item in d['exercises']]) for d in plan_days(workouts, names)]
    lookup = dict(movements=names, days=days)
    require(digest(encoded(lookup)) == LOOKUP_SHA256, 'Unexpected Forged plan or equipment lookup')
    return lookup


def active(day, fourth_day):
    # Same decision as planDayFor, after date -> plan index resolution.
    return day['sessionType'] != 'Rest' and (day['templateDay'] != 6 or fourth_day)


def planned_slot(index, day, slot, fourth_day, movement_id):
    """Positions are one-based plan positions after the app resolves the date."""
    days = index['lookup']['days']
    require(type(day) is int and 1 <= day <= len(days) and type(fourth_day) is bool, 'Invalid day or fourth day')
    entry = days[day - 1]
    require(active(entry, fourth_day), 'Rest day or fourth day switched off')
    require(type(slot) is int and 1 <= slot <= len(entry['exercises'])
            and entry['exercises'][slot - 1] == movement_id, 'Movement does not match the planned slot')


def select(index, day, slot, fourth_day, movement_id, equipment, film_id):
    """Select only from a reopened library."""
    planned_slot(index, day, slot, fourth_day, movement_id)
    binding = select_preview(movement_id, equipment)
    matches = [f for f in index['films'] if f['binding'] == binding and f['film_id'] == film_id]
    require(len(matches) == 1, 'No exact film for this slot and equipment')
    return matches[0]


def coverage(index, fourth_day):
    days = index['lookup']['days']
    pairs = {(f['binding']['movementId'], f['binding']['equipment']) for f in index['films']}
    uses = {setup: [] for setup in SETUPS}
    slots = count = 0
    for day, entry in enumerate(days, 1):
        if active(entry, fourth_day):
            count += 1
            for position, movement in enumerate(entry['exercises'], 1):
                slots += 1
                for setup in SETUPS:
                    if (movement, setup) in pairs:
                        uses[setup].append([day, position])
    return dict(fourth_day=fourth_day, train_days=count, active_slots=slots, preview_positions=uses,
                approved_slots=0)


def inspect_films(lookup, media, recipes_sha256):
    """Recover each single-film catalog from its bytes, then recheck the complete registered recipe set."""
    require(digest(encoded(lookup)) == LOOKUP_SHA256, 'Forged lookup differs')
    require(1 <= len(media) <= recipes.MAX_FILMS and sum(map(len, media)) <= MAX_BYTES, 'Invalid library size')
    records, plans, archives = [], [], {}
    for data in media:
        assets, _ = bundle.read_members(data)
        manifest = json_record(assets['manifest.json'])
        del assets
        binding = manifest['binding']
        movement, setup = binding['movementId'], binding['equipment']
        catalog = encoded(bundle.catalog_for(manifest, data))
        checked, plan = bundle.reopen(data, catalog, digest(catalog), movement, setup)
        require(lookup['movements'][movement][setup] == [binding['displayName'], binding['weightMode']],
                'Film differs from the equipment lookup')
        records.append(recipes.recipe_for(binding, checked['source']))
        path = plan['film']['bundle']['path']
        require(path not in archives, 'Duplicate bundle')
        archives[path] = data
        plans.append(plan)
    # Reconstruct in canonical order. A second model option for one film is
    # still a duplicate, and a valid subset cannot stand in for the whole book.
    book = encoded(recipes.catalog_for(records))
    require(len(book) <= recipes.MAX_CATALOG and digest(book) == recipes_sha256,
            'Library does not match the complete recipe catalog')
    plans.sort(key=lambda p: p['film']['bundle']['path'])
    archive = bundle.stored_zip(archives)
    require(len(archive) <= MAX_BYTES, 'Oversized library ZIP')
    index = dict(schema=SCHEMA, movements_sha256=MOVEMENTS_SHA256, workouts_sha256=WORKOUTS_SHA256,
                 lookup_sha256=LOOKUP_SHA256, lookup=lookup, setups=list(SETUPS), recipes_sha256=recipes_sha256,
                 candidates=[candidate(*key) for key in sorted(CANDIDATES)], profiles=profiles(),
                 review=recipes.human_gates(), technique_review='pending',
                 archive=bundle.file_record(digest(archive) + '.zip', 'library', 'application/zip', archive),
                 films=[p['film'] for p in plans], development_only=True, public_ready=False)
    return index, archive, plans


def spans(films, length):
    """V1 stores only <sha256>.zip members in lexical order, with no ZIP extras or descriptors."""
    require(isinstance(films, list) and 1 <= len(films) <= recipes.MAX_FILMS, 'Invalid library film count')
    offset = 0
    for film in films:
        record = film['bundle']
        size = record['bytes']
        require(type(size) is int and 0 < size <= MAX_BYTES and re.fullmatch(r'[0-9a-f]{64}\.zip', record['path']),
                'Invalid library member')
        start = offset + 30 + len(record['path'])
        offset = start + size
        require(offset <= length, 'Library member exceeds ZIP')
        yield start, offset


def reopen(data, raw, expected):
    """No extraction or outer directory parsing. Compare every byte with the canonical reconstructed ZIP."""
    require(0 < len(raw) <= MAX_INDEX and digest(raw) == expected, 'Library catalog size or SHA-256 differs')
    require(0 < len(data) <= MAX_BYTES, 'Invalid library ZIP size')
    try:
        stored = json_record(raw)
        fields(stored, schema=SCHEMA, development_only=True, public_ready=False,
               movements_sha256=MOVEMENTS_SHA256, workouts_sha256=WORKOUTS_SHA256, lookup_sha256=LOOKUP_SHA256)
        fields(stored['archive'], sha256=digest(data), bytes=len(data))
        offsets = list(spans(stored['films'], len(data)))
        media = [data[start:end] for start, end in offsets]
        index, archive, plans = inspect_films(stored['lookup'], media, stored['recipes_sha256'])
        require(archive == data and encoded(index) == raw, 'Library differs from verified films and plan')
        for plan, (start, _) in zip(plans, offsets):
            plan['start'] = start
        return index, plans
    except (BadZipFile, KeyError, TypeError, IndexError, AttributeError, OverflowError, struct.error,
            RecursionError, NotImplementedError) as error:
        raise ValueError('Invalid library catalog or archive') from error


def player_json(value):
    """Canonical JSON safe to embed in the offline player."""
    return encoded(value).decode('ascii').replace('<', r'\u003c')


def player_html(index, plans):
    here = Path(__file__).parent
    scripts = ['exercise_recording.js', 'consumer_media.js', 'consumer_clock.js',
               'consumer_lookup.js', 'consumer_library.js']
    script = '\n'.join((here / name).read_text(encoding='utf-8') for name in scripts)
    template = (here / 'consumer_library.html').read_text(encoding='utf-8')
    context = {key: index[key] for key in ('lookup', 'setups', 'archive', 'candidates', 'profiles')}
    payload = player_json(dict(**context, plans=plans))
    html = template.replace('/* READER */', script).replace('/* LIBRARY */null', payload).encode()
    require(len(html) <= MAX_PLAYER, 'Library player too large')
    return html


def slot_preview(data, plans, selection):
    """Reduce one exact selection from a reopened library to a portable video-only page."""
    chosen, = [p for p in plans if p['film']['film_id'] == selection['film_id']]
    binding = selection['binding']
    require(binding == chosen['film']['binding'], 'Selection differs from film')
    start = chosen['start']
    original = data[start:start + chosen['film']['bundle']['bytes']]
    require(digest(original) == chosen['film']['bundle']['sha256'], 'Selected library member differs')
    files, _ = bundle.read_members(original)
    source = json_record(files.pop('manifest.json'))['source']
    # Rebuild through the ordinary v1 writer, even when a library includes
    # optional models. Keep all notices, never embed the plan or another film.
    media, catalog = bundle.package(binding, source, files, include_model=False)
    require(len(media) <= MAX_PREVIEW_ZIP, 'Video bundle too large for a single page')
    pin = digest(catalog)
    manifest, plan = bundle.reopen(media, catalog, pin, binding['movementId'], binding['equipment'])
    require(manifest['film_id'] == selection['film_id'] and
            all(r['role'] != 'model' for r in plan['members']), 'Unexpected preview contents')
    html = bundle.player_html(plan, preview=(selection, media))
    require(len(html) <= MAX_PLAYER, 'Preview page too large')
    receipt = dict(schema='fms-consumer-preview/1', selection=selection, catalog_sha256=pin,
                   bundle=plan['film']['bundle'], members=plan['members'], player_sha256=digest(html),
                   bytes=len(html), development_only=True, public_ready=False)
    return html, receipt


def build(args):
    lookup = project(read_limited(args.movements, bundle.MAX_FNS), read_limited(args.workouts, bundle.MAX_FNS))
    path, pin = args.recipes
    book = recipes.read_catalog(read_limited(Path(path), recipes.MAX_CATALOG), pin)
    require(len(args.bundle) == len(book['recipes']), 'Supply one ZIP per recipe')
    media, remaining = [], MAX_BYTES
    for path in args.bundle:
        data = read_limited(path, remaining)
        remaining -= len(data)
        media.append(data)
    index, archive, _ = inspect_films(lookup, media, pin)
    return archive, encoded(index)


def selection_for(args, index, expected):
    """Resolve a single exact workout after checking its complete library."""
    require(args.fourth_day in ('on', 'off'), 'Choose whether to include the fourth day')
    return selected_film(index, expected, args.day, args.slot, args.fourth_day == 'on',
                         args.movement_id, args.equipment, args.film_id)


def selected_film(index, expected, day, slot, fourth, movement, equipment, film_id):
    film = select(index, day, slot, fourth, movement, equipment, film_id)
    selection = dict(schema='fms-consumer-selection/1', library_sha256=expected,
                     program='Forged', day=day, slot=slot, fourth_day=fourth,
                     binding=film['binding'], film_id=film['film_id'],
                     development_only=True, public_ready=False)
    return dict(film=film, selection=selection)


def preview_for(args, data, plans, selection):
    html, receipt = slot_preview(data, plans, selection)
    page = args.preview
    if args.write_preview:
        page = bundle.destination(args.write_preview)
        require(page.suffix == '.html', 'Choose a new HTML file')
        with page.open('xb') as stream:
            stream.write(html)
    require(html == read_limited(page, MAX_PLAYER), 'Page differs from verified workout selection')
    return receipt


def run(args):
    building = args.command == 'build'
    if building:
        data, raw = build(args)
        expected = digest(raw)
    else:
        raw = read_limited(args.catalog, MAX_INDEX)
        expected = args.catalog_sha256
        data = read_limited(args.zip, MAX_BYTES)
    index, plans = reopen(data, raw, expected)
    result = dict(integrity='PASS', library_sha256=expected, archive=index['archive'], public_ready=False,
                  films=len(plans), coverage=[coverage(index, fourth) for fourth in (False, True)],
                  player_sha256=None, probes=None)
    if args.command == 'select':
        result.update(selection_for(args, index, expected))
    if building or args.probe:
        result['probes'] = {p['film']['film_id']: bundle.probe_members(
            data[p['start']:p['start'] + p['film']['bundle']['bytes']], p) for p in plans}
    if building or args.player:
        html = player_html(index, plans)
        result['player_sha256'] = digest(html)
        if building:
            out = bundle.destination(args.out)
            out.mkdir(parents=True, exist_ok=False)
            for name, content in [(index['archive']['path'], data), ('library.json', raw), ('preview.html', html)]:
                with (out / name).open('xb') as stream:
                    stream.write(content)
                require((out / name).read_bytes() == content, 'Library readback differs')
        else:
            require(html == read_limited(args.player, MAX_PLAYER), 'Player differs from the verified library')
    if args.command == 'select' and (args.write_preview or args.preview):
        result['preview'] = preview_for(args, data, plans, result['selection'])
    return result


def selection_arguments(lookup):
    for name in ('day', 'slot'):
        lookup.add_argument('--' + name, action=bundle.SingleValue, type=int, required=True)
    lookup.add_argument('--fourth-day', action=bundle.SingleValue, choices=('off', 'on'), required=True)
    for name in ('movement-id', 'equipment', 'film-id'):
        lookup.add_argument('--' + name, action=bundle.SingleValue, required=True)
    page = lookup.add_mutually_exclusive_group()
    page.add_argument('--write-preview', action=bundle.SingleValue, type=Path,
                      help='Write a new single-file offline preview for this exact workout slot')
    page.add_argument('--preview', action=bundle.SingleValue, type=Path,
                      help='Compare an offline preview with this exact workout slot before opening it')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('build', allow_abbrev=False)
    for name in ('movements', 'workouts', 'out'):
        create.add_argument('--' + name, action=bundle.SingleValue, type=Path, required=True)
    create.add_argument('--recipes', action=bundle.SingleValue, nargs=2, required=True, metavar=('RECIPES', 'SHA256'))
    create.add_argument('--bundle', action='append', required=True, type=Path)
    verify = commands.add_parser('verify', allow_abbrev=False)
    lookup = commands.add_parser('select', allow_abbrev=False)
    for sub in (verify, lookup):
        sub.add_argument('zip', type=Path)
        sub.add_argument('--catalog', action=bundle.SingleValue, type=Path, required=True)
        sub.add_argument('--catalog-sha256', action=bundle.SingleValue, required=True)
        sub.add_argument('--player', action=bundle.SingleValue, type=Path)
        sub.add_argument('--probe', action=bundle.SingleValue, nargs=0, default=False)
    selection_arguments(lookup)
    try:
        print(encoded(run(parser.parse_args())).decode('ascii'))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError,
            BadZipFile, OverflowError, struct.error, NotImplementedError, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, ValueError) else 'Check inputs, decoder and fresh destination.'
        print(encoded(dict(integrity='NOT VERIFIED', public_ready=False, error=reason)).decode('ascii'))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
