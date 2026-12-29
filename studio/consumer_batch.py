"""Export a complete pinned recipe catalog as size-bounded, independently playable libraries."""

import argparse
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import consumer_bundle as bundle
from consumer_decode import registered_timeline
import consumer_library as library
import consumer_recipes as recipes
from consumer_source import MAX_POSTER, read_limited, verified_inputs
from consumer_studio import FilmProblem, StudioReviews, checked_bytes
from squat_portable import MAX_BYTES, digest, encoded, fields, json_record, require


SCHEMA = 'fms-consumer-batch/1'
MAX_BATCH = 512 * 1024
# V1 library members are uncompressed <64 hex digits>.zip, with no extras.
ZIP_END = 22
MEMBER_OVERHEAD = 30 + 46 + 2 * 68


def partition(items, limit, size):
    """Next fit in canonical film order. Include both headers and the directory footer."""
    require(type(limit) is int and 0 < limit <= MAX_BYTES, 'Invalid library byte limit')
    group, used = [], ZIP_END
    for item in items:
        cost = MEMBER_OVERHEAD + size(item)
        require(ZIP_END + cost <= limit, 'One film exceeds the library byte limit')
        if used + cost > limit:
            yield group
            group, used = [], ZIP_END
        group.append(item)
        used += cost
    if group:
        yield group


def timeline(row):
    return registered_timeline(row['source']['files_sha256']['preview.mp4'])


def source_paths(rows, runs, sources):
    """No input path comes from a recipe. An explicit set replaces automatic lookup entirely."""
    if sources:
        by_review = {pin: (Path(archive), Path(still)) for pin, archive, still in sources}
        require(not runs and len(sources) == len(by_review)
                and by_review.keys() == {r['source']['review_sha256'] for r in rows},
                'Supply each distinct review SHA-256, ZIP and still exactly once')
        return [by_review[row['source']['review_sha256']] for row in rows]
    installed = StudioReviews(runs)
    paths = []
    for i, row in enumerate(rows, 1):
        try:
            paths.append(installed.locate(row))
        except FilmProblem as error:
            raise ValueError(f'Film {i} cannot resolve Studio review ({error}). Supply exact --source inputs.') from error
    return paths


def inputs(row, paths):
    source = row['source']
    return (checked_bytes(paths[0], MAX_BYTES, source['review_sha256'], 'review'),
            checked_bytes(paths[1], MAX_POSTER, source['files_sha256']['poster.png'], 'poster'))


def preflight(rows, args):
    require(type(args.limit_bytes) is int and 0 < args.limit_bytes <= MAX_BYTES, 'Invalid library byte limit')
    available = {row['film_id'] for row in rows}
    selected = set(args.model)
    require(len(selected) == len(args.model) and selected <= available and not (selected and args.all_models),
            'Specify distinct full model film IDs from this catalog')
    for row in rows:
        timeline(row)
    paths = source_paths(rows, args.run, args.source)
    # Check even the final still before opening the first ZIP or launching FFmpeg.
    for i, (row, pair) in enumerate(zip(rows, paths, strict=True), 1):
        try:
            inputs(row, pair)
        except FilmProblem as error:
            raise ValueError(f'Film {i} failed preflight ({error})') from error
    return paths, available if args.all_models else selected


def pack_films(rows, paths, models, measurements):
    for i, (row, pair) in enumerate(zip(rows, paths, strict=True), 1):
        try:
            # Recheck the bytes actually consumed. Never retain a verdict from preflight.
            archive, still = inputs(row, pair)
            binding, fid = row['binding'], row['film_id']
            source, assets, proof = verified_inputs(binding['variation_id'], archive,
                                                     row['source']['review_sha256'], still)
            fields(row, source=source)
            fields(proof['decoded'], registered=True, sha256=timeline(row))
            measurements[fid] = digest(encoded(proof))
            data, _ = bundle.package(binding, source, assets, fid in models)
            del archive, still, assets, proof
            yield row, data
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError(f'Film {i} could not be read or decoded') from error
        except ValueError as error:
            raise ValueError(f'Film {i} rejected. {error}') from error


def write(path, data):
    with path.open('xb') as stream:
        stream.write(data)
    require(read_limited(path, len(data)) == data, 'Batch file readback differs')


def part_name(number):
    return f'part-{number:03d}'


def describe_part(number, index, plans, html):
    films = sorted([dict(film_id=p['film']['film_id'], bytes=p['film']['bundle']['bytes'],
                         include_model=any(m['role'] == 'model' for m in p['members']))
                    for p in plans], key=lambda r: r['film_id'])
    return dict(folder=part_name(number), films=films, archive=index['archive'],
                recipes_sha256=index['recipes_sha256'], library_sha256=digest(encoded(index)),
                player_sha256=digest(html))


def write_part(root, number, group, lookup, limit):
    subset = recipes.catalog_for([row for row, _ in group])
    index, data, _ = library.inspect_films(lookup, [media for _, media in group], digest(encoded(subset)))
    require(len(data) == ZIP_END + sum(MEMBER_OVERHEAD + len(media) for _, media in group)
            and len(data) <= limit, 'Unexpected stored library size')
    raw = encoded(index)
    index, plans = library.reopen(data, raw, digest(raw))
    html = library.player_html(index, plans)
    folder = root / part_name(number)
    folder.mkdir()
    write(folder / index['archive']['path'], data)
    write(folder / 'library.json', raw)
    write(folder / 'preview.html', html)
    return describe_part(number, index, plans, html)


def check_partition(rows, parts, limit):
    """Reject repeated, omitted or reordered films before opening any part."""
    for i, part in enumerate(parts, 1):
        fields(part, folder=part_name(i))
        require(isinstance(part['films'], list) and 0 < len(part['films']) <= recipes.MAX_FILMS,
                'Invalid library film count')
        for film in part['films']:
            require(type(film['bytes']) is int and film['bytes'] > 0 and type(film['include_model']) is bool,
                    'Invalid batch film record')
    films = [film for part in parts for film in part['films']]
    require([f['film_id'] for f in films] == [r['film_id'] for r in rows],
            'Batch must contain each recipe once in film ID order')
    require([part['films'] for part in parts] == list(partition(films, limit, lambda f: f['bytes'])),
            'Noncanonical library partition')
    for part in parts:
        fields(part['archive'], bytes=ZIP_END + sum(MEMBER_OVERHEAD + f['bytes'] for f in part['films']))
    return films


def catalog(book, parts, limit, lookup):
    """Bind order, boundaries, complete film membership and human gates across libraries."""
    rows = book['recipes']
    films = check_partition(rows, parts, limit)
    # Count each planned slot once across all volumes, even if cameras span parts.
    union = dict(lookup=lookup, films=rows)
    return dict(schema=SCHEMA, recipes_sha256=digest(encoded(book)), movements_sha256=book['movements_sha256'],
                workouts_sha256=library.WORKOUTS_SHA256, lookup_sha256=library.LOOKUP_SHA256,
                limit_bytes=limit, parts=parts, films=len(rows), distinct_variations=book['distinct_variations'],
                models=sum(f['include_model'] for f in films),
                decoded_sha256={r['film_id']: timeline(r) for r in rows},
                coverage=[library.coverage(union, fourth) for fourth in (False, True)],
                review=recipes.human_gates(), technique_review='pending', public_ready=False, development_only=True)


def regular_file(path):
    require(path.resolve() == path and path.is_file(), 'Expected a regular batch file without redirection')
    return path


def contents(folder, expected):
    """Accept only the exact closed directory layout, including case. Refuse redirected members."""
    remaining = set(expected)
    for path in folder.iterdir():
        require(path.name in remaining, 'Unexpected batch member')
        if path.name.startswith('part-'):
            require(path.resolve() == path and path.is_dir(), 'Invalid batch folder')
        else:
            regular_file(path)
        remaining.remove(path.name)
    require(not remaining, 'Missing batch member')


def read_part(root, number, record, limit, rows):
    # Folder names are computed, never looked up from the supplied catalog.
    folder = root / part_name(number)
    checksum = record['archive']['sha256']
    require(re.fullmatch('[0-9a-f]{64}', checksum), 'Invalid library archive identity')
    name = checksum + '.zip'
    contents(folder, ['library.json', 'preview.html', name])
    raw = read_limited(folder / 'library.json', library.MAX_INDEX)
    data = read_limited(folder / name, limit)
    index, plans = library.reopen(data, raw, record['library_sha256'])
    html = read_limited(folder / 'preview.html', library.MAX_PLAYER)
    require(html == library.player_html(index, plans), 'Batch player differs from verified library')
    actual = describe_part(number, index, plans, html)
    require(encoded(record) == encoded(actual), 'Batch part differs from verified library')
    members = [rows[f['film_id']] for f in actual['films']]
    require(digest(encoded(recipes.catalog_for(members))) == index['recipes_sha256'],
            'Library does not match its complete recipe subset')
    return actual, index, plans


def archive_bytes(root, part):
    archive = part['archive']
    path = regular_file(root / part['folder'] / archive['path'])
    return checked_bytes(path, archive['bytes'], archive['sha256'], 'library')


def probe_parts(root, checked, plans_by_part, rows):
    """Only decode after the entire batch, including every player, passed offline readback."""
    probes = {}
    for part, plans in zip(checked, plans_by_part, strict=True):
        data = archive_bytes(root, part)
        for p in plans:
            fid = p['film']['film_id']
            start = p['start']
            proof = bundle.probe_members(data[start:start + p['film']['bundle']['bytes']], p)
            fields(proof['decoded'], registered=True, sha256=timeline(rows[fid]))
            probes[fid] = digest(encoded(proof))
    return probes


def verify(root, expected, probe=False, *, selection=None):
    try:
        return verify_directory(root.resolve(), expected, probe, selection)
    except (KeyError, TypeError, IndexError, AttributeError, OverflowError, RecursionError) as error:
        raise ValueError('Invalid batch catalog or library structure') from error


def verify_directory(root, expected, probe, selection):
    raw = read_limited(regular_file(root / 'batch.json'), MAX_BATCH)
    require(digest(raw) == expected, 'Batch catalog SHA-256 differs')
    stored = json_record(raw)
    fields(stored, schema=SCHEMA, development_only=True, public_ready=False,
           review=recipes.human_gates(), technique_review='pending')
    parts, limit = stored['parts'], stored['limit_bytes']
    require(isinstance(parts, list) and 1 <= len(parts) <= recipes.MAX_FILMS
            and type(limit) is int and 0 < limit <= MAX_BYTES, 'Invalid part count or library byte limit')
    contents(root, ['batch.json', 'recipes.json', *(part_name(n + 1) for n in range(len(parts)))])
    book = recipes.read_catalog(read_limited(root / 'recipes.json', recipes.MAX_CATALOG), stored['recipes_sha256'])
    check_partition(book['recipes'], parts, limit)
    rows = {r['film_id']: r for r in book['recipes']}
    checked, plans_by_part, chosen = [], [], None
    for number, record in enumerate(parts, 1):
        part, index, plans = read_part(root, number, record, limit, rows)
        checked.append(part)
        plans_by_part.append(plans)
        if selection is not None and any(f['film_id'] == selection.film_id for f in part['films']):
            chosen = part, index, plans
    actual = catalog(book, checked, limit, index['lookup'])
    require(encoded(actual) == raw, 'Batch differs from verified recipes and libraries')
    result = dict(integrity='PASS', batch_sha256=expected, recipes_sha256=actual['recipes_sha256'],
                  films=actual['films'], distinct_variations=actual['distinct_variations'], models=actual['models'],
                  parts=len(parts), archive_bytes=sum(p['archive']['bytes'] for p in checked),
                  probe_sha256=None, development_only=True, public_ready=False)
    if selection is not None:
        require(chosen is not None, 'No exact film in this batch')
        part, index, plans = chosen
        result.update(part=part['folder'], **library.selection_for(selection, index, part['library_sha256']))
    if probe:
        result['probe_sha256'] = probe_parts(root, checked, plans_by_part, rows)
    if selection is not None and (selection.write_preview or selection.preview):
        require(not selection.write_preview or not selection.write_preview.resolve().is_relative_to(root),
                'Save a preview outside the verified batch')
        result['preview'] = library.preview_for(selection, archive_bytes(root, part), plans, result['selection'])
    return result


def export(args):
    path, pin = args.recipes
    return export_book(args, read_limited(Path(path), recipes.MAX_CATALOG), pin)


def export_book(args, raw, pin):
    """Run the same preflight, staged export and measured reopen for an in-memory selection."""
    target = bundle.destination(args.out)
    require(not target.exists(), 'Choose a fresh batch directory')
    lookup = library.project(read_limited(args.movements, bundle.MAX_FNS), read_limited(args.workouts, bundle.MAX_FNS))
    book = recipes.read_catalog(raw, pin)
    rows = book['recipes']
    paths, models = preflight(rows, args)
    measurements = {}
    films = pack_films(rows, paths, models, measurements)
    groups = partition(films, args.limit_bytes, lambda item: len(item[1]))
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temporary:
        root = Path(temporary) / 'batch'
        root.mkdir()
        write(root / 'recipes.json', raw)
        parts = [write_part(root, i, group, lookup, args.limit_bytes) for i, group in enumerate(groups, 1)]
        record = catalog(book, parts, args.limit_bytes, lookup)
        batch = encoded(record)
        write(root / 'batch.json', batch)
        result = verify(root, digest(batch), probe=True)
        require(result['probe_sha256'] == measurements, 'Reopened media differ from source measurements')
        require(not target.exists(), 'Batch destination already exists')
        root.rename(target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('export', allow_abbrev=False)
    for name in ('movements', 'workouts', 'out'):
        create.add_argument('--' + name, action=bundle.SingleValue, type=Path, required=True)
    create.add_argument('--recipes', action=bundle.SingleValue, nargs=2, required=True, metavar=('CATALOG', 'SHA256'))
    create.add_argument('--limit-bytes', action=bundle.SingleValue, type=int, default=MAX_BYTES)
    inputs = create.add_mutually_exclusive_group()
    inputs.add_argument('--run', action='append', default=[], help='Also search this exact Studio run ID')
    inputs.add_argument('--source', nargs=3, action='append', default=[], metavar=('REVIEW_SHA256', 'ZIP', 'POSTER'))
    models = create.add_mutually_exclusive_group()
    models.add_argument('--model', action='append', default=[], metavar='FILM_ID', help='Include the GLB for this film')
    models.add_argument('--all-models', action=bundle.SingleValue, nargs=0, default=False)
    check = commands.add_parser('verify', allow_abbrev=False)
    select = commands.add_parser('select', allow_abbrev=False)
    for sub in (check, select):
        sub.add_argument('folder', type=Path)
        sub.add_argument('--batch-sha256', action=bundle.SingleValue, required=True)
        sub.add_argument('--probe', action=bundle.SingleValue, nargs=0, default=False)
    library.selection_arguments(select)
    try:
        args = parser.parse_args()
        if args.command == 'export':
            result = export(args)
        else:
            result = verify(args.folder, args.batch_sha256, args.probe,
                            selection=args if args.command == 'select' else None)
        print(encoded(result).decode('ascii'))
    except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError, OverflowError, RuntimeError,
            BadZipFile, struct.error, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, ValueError) else 'Check batch files, source inputs and decoder.'
        print(encoded(dict(integrity='NOT VERIFIED', public_ready=False, error=reason)).decode('ascii'))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
