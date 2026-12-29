"""Install a verified batch as private MP4s, posters and notices for an offline workout reader."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import consumer_batch as batch
import consumer_bundle as bundle
import consumer_library as library
import consumer_recipes as recipes
from consumer_source import MAX_POSTER, read_limited
from consumer_studio import checked_bytes
from fns_crosswalk import SETUPS
from squat_portable import MAX_BYTES, NOTICES, digest, encoded, fields, json_record, require


SCHEMA = 'fms-consumer-cache/1'
ROW = 'fms-fns-row/1'
MAX_ROW = 2048
MAX_INDEX = 2 * 1024 * 1024
FILES = frozenset({'manifest.json', 'preview.mp4', 'poster.png'} | NOTICES)


def video_bundles(root, pin):
    """Check the whole delivery first, including omitted models and all players.

    Recheck each part as it is consumed. The installed identity is independent
    of the partition, player revision and whether a source included a GLB.
    """
    batch.verify(root, pin)
    record = json_record(checked_bytes(root / 'batch.json', batch.MAX_BATCH, pin, 'batch'))
    media = []
    remaining = MAX_BYTES - batch.ZIP_END
    for part in record['parts']:
        raw = read_limited(batch.regular_file(root / part['folder'] / 'library.json'), library.MAX_INDEX)
        data = batch.archive_bytes(root, part)
        index, plans = library.reopen(data, raw, part['library_sha256'])
        for plan in plans:
            start = plan['start']
            files, _ = bundle.read_members(data[start:start + plan['film']['bundle']['bytes']])
            manifest = json_record(files.pop('manifest.json'))
            video, _ = bundle.package(manifest['binding'], manifest['source'], files, include_model=False)
            remaining -= len(video) + batch.MEMBER_OVERHEAD
            require(remaining >= 0, 'Video library exceeds the offline cache limit')
            media.append(video)
    return index['lookup'], media, record['recipes_sha256']


def project(lookup, media, recipes_sha256):
    """Bind plain files to the same logical video-only library as the ZIP player.

    The library ZIP is reconstructed in memory. No such file or path is
    required on the device. Keep attribution links relative to each film.
    """
    index, data, plans = library.inspect_films(lookup, media, recipes_sha256)
    cache = {key: index[key] for key in (
        'movements_sha256', 'workouts_sha256', 'lookup_sha256', 'lookup', 'setups', 'recipes_sha256',
        'candidates', 'profiles', 'review', 'technique_review', 'development_only', 'public_ready')}
    films = []
    for plan, (start, _) in zip(plans, library.spans(index['films'], len(data)), strict=True):
        plan['start'] = start
        film = plan['film']
        require({m['path'] for m in plan['members']} == FILES, 'Expected a video-only film')
        manifest, = [m for m in plan['members'] if m['role'] == 'manifest']
        offset = start + manifest['start']
        source = json_record(data[offset:offset + manifest['bytes']])['source']
        # Media first, then original notices and the complete v1 source manifest.
        members = [dict({k: v for k, v in m.items() if k != 'start'}, path=film['film_id'] + '/' + m['path'])
                   for m in sorted(plan['members'], key=lambda m: m['role'] == 'manifest')]
        films.append(dict({k: v for k, v in film.items() if k != 'bundle'}, files=members,
                          development_only=True, technique_review='pending', blocker=plan['blocker'],
                          source_sha256=digest(encoded(source)), rights_sha256=digest(encoded(source['rights'])),
                          decoded_sha256=batch.timeline(dict(source=source)), review=plan['review']))
    cache.update(schema=SCHEMA, program='Forged', library_sha256=digest(encoded(index)),
                 films=sorted(films, key=lambda f: f['film_id']))
    require(len(encoded(cache)) <= MAX_INDEX, 'Cache catalog too large')
    return cache, data, plans


def directory(folder, names, subdirs=()):
    """Check the closed layout and case before opening files. Never walk a supplied member path."""
    require(folder.resolve() == folder and folder.is_dir(), 'Invalid or redirected cache directory')
    remaining = set(names) | set(subdirs)
    for item in folder.iterdir():
        require(item.name in remaining and item.resolve() == item and
                (item.is_dir() if item.name in subdirs else item.is_file()), 'Unexpected cache member')
        remaining.remove(item.name)
    require(not remaining, 'Missing cache member')


def read_films(root, films):
    require(isinstance(films, list) and 0 < len(films) <= recipes.MAX_FILMS, 'Invalid cache film count')
    ids = [f['film_id'] for f in films]
    require(all(isinstance(fid, str) and re.fullmatch('[0-9a-f]{64}', fid) for fid in ids)
            and ids == sorted(set(ids)), 'Invalid or duplicate cache film ID')
    directory(root, ['cache.json'], ids)
    limits = {'manifest.json': bundle.MAX_JSON, 'poster.png': MAX_POSTER}
    remaining = MAX_BYTES - batch.ZIP_END
    media = []
    for fid in ids:
        folder = root / fid
        directory(folder, [name for name in FILES if '/' not in name], ['licenses'])
        directory(folder / 'licenses', [name.split('/')[1] for name in FILES if '/' in name])
        files = {}
        remaining -= batch.MEMBER_OVERHEAD
        for name in sorted(FILES):
            limit = min(remaining, limits.get(name, MAX_BYTES))
            require(limit > 0, 'Offline cache too large')
            files[name] = read_limited(batch.regular_file(folder / name), limit)
            remaining -= len(files[name])
        require(json_record(files['manifest.json'])['film_id'] == fid, 'Film in the wrong cache folder')
        video = bundle.stored_zip(files)
        remaining -= len(video) - sum(map(len, files.values()))
        require(remaining >= 0, 'Offline cache too large')
        media.append(video)
    return media


def reopen(root, expected):
    root = root.absolute()
    raw = checked_bytes(root / 'cache.json', MAX_INDEX, expected, 'cache')
    try:
        stored = json_record(raw)
        fields(stored, schema=SCHEMA, program='Forged', development_only=True, public_ready=False,
               movements_sha256=library.MOVEMENTS_SHA256, workouts_sha256=library.WORKOUTS_SHA256,
               lookup_sha256=library.LOOKUP_SHA256, review=recipes.human_gates(), technique_review='pending')
        media = read_films(root, stored['films'])
        cache, data, plans = project(stored['lookup'], media, stored['recipes_sha256'])
        require(encoded(cache) == raw, 'Cache differs from the verified films and workout plan')
        return cache, data, plans
    except (KeyError, TypeError, AttributeError, IndexError, OverflowError, RecursionError,
            BadZipFile, struct.error, NotImplementedError) as error:
        raise ValueError('Invalid cache or film structure') from error


def payload(data, plan):
    """Hand off the immutable bytes just checked, without reopening a pathname after selection."""
    start = plan['start']
    return {m['path']: data[start + m['start']:start + m['start'] + m['bytes']] for m in plan['members']}


def receipt(cache):
    raw = encoded(cache)
    return dict(integrity='PASS', cache_sha256=digest(raw), library_sha256=cache['library_sha256'],
                recipes_sha256=cache['recipes_sha256'], films=len(cache['films']),
                bytes=len(raw) + sum(m['bytes'] for f in cache['films'] for m in f['files']),
                coverage=[library.coverage(cache, fourth) for fourth in (False, True)],
                review=dict(cache['review']), technique_review='pending', development_only=True, public_ready=False)


def install(root, pin, out):
    root = root.resolve()
    target = bundle.destination(out)
    require(target == out.absolute() and not target.exists() and not target.is_relative_to(root),
            'Choose a fresh folder outside the batch without redirection')
    cache, data, plans = project(*video_bundles(root, pin))
    raw = encoded(cache)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temporary:
        stage = Path(temporary) / 'cache'
        stage.mkdir()
        for plan in plans:
            folder = stage / plan['film']['film_id']
            (folder / 'licenses').mkdir(parents=True)
            for name, content in payload(data, plan).items():
                batch.write(folder / name, content)
        batch.write(stage / 'cache.json', raw)
        checked, rebuilt, _ = reopen(stage, digest(raw))
        require(rebuilt == data, 'Cache readback differs from the installed video library')
        require(not target.exists(), 'Cache destination already exists')
        stage.rename(target)
    return dict(receipt(checked), batch_sha256=pin)


def _match(cache, row, film_id):
    """Resolve an app plan row on a reopened snapshot. A legacy session is insufficient."""
    require(isinstance(row, dict) and row.keys() == {
        'schema', 'program', 'movements_sha256', 'workouts_sha256', 'day', 'position', 'fourthDay',
        'movementId', 'equipment'}, 'Expected the complete planned row without overrides')
    fields(row, schema=ROW, program='Forged', movements_sha256=cache['movements_sha256'],
           workouts_sha256=cache['workouts_sha256'])
    day, position, fourth = row['day'], row['position'], row['fourthDay']
    movement, setup = row['movementId'], row['equipment']
    require(type(position) is int and position >= 0 and isinstance(movement, str) and setup in SETUPS,
            'Invalid exercise position, movement or equipment')
    slot = position + 1
    library.planned_slot(cache, day, slot, fourth, movement)
    pair = next((b for b in cache['candidates'] if (b['movementId'], b['equipment']) == (movement, setup)), None)
    name, mode = cache['lookup']['movements'][movement][setup]
    result = dict(schema='fms-consumer-match/1', row=row, displayName=name, weightMode=mode,
                  mapping='candidate' if pair else 'unmapped', development_only=True, public_ready=False,
                  review=cache['review'], technique_review='pending')
    if film_id is not None:
        chosen = library.selected_film(cache, cache['library_sha256'], day, slot, fourth, movement, setup, film_id)
        return dict(result, decision='TECHNICAL_PREVIEW', **chosen)
    if not pair:
        return dict(result, decision='TEXT_ONLY', reason='UNMAPPED')
    profile = cache['profiles'][pair['variation_id']]
    if profile['status'] != 'TECHNICAL_PREVIEW':
        return dict(result, decision='TEXT_ONLY', reason=profile['status'], blocker=profile['blocker'])
    choices = [dict(film_id=f['film_id'], parameters=f['request']['parameters'], presentation=f['presentation'])
               for f in cache['films'] if f['binding'] == pair]
    if not choices:
        return dict(result, decision='TEXT_ONLY', reason='NO_FILM')
    return dict(result, decision='CHOOSE_FILM', choices=choices)


class OfflineCache:
    """A read-only snapshot. Reopen with the current independent pin after an update."""

    def __init__(self, folder, expected):
        self._cache, self._data, self._plans = reopen(folder, expected)
        self._root = folder.absolute()
        self._pin = expected

    def resolve(self, row, film_id=None):
        match = _match(self._cache, row, film_id)
        # Callers may edit a returned record. Keep the checked plan private.
        return dict(deepcopy(match), integrity='PASS', cache_sha256=self._pin)

    def day_rows(self, row):
        """Text bindings only, ordered by the active day containing this exact row."""
        self.resolve(row)
        lookup = self._cache['lookup']
        result = []
        for movement in lookup['days'][row['day'] - 1]['exercises']:
            name, mode = lookup['movements'][movement][row['equipment']]
            result.append(dict(movementId=movement, displayName=name, weightMode=mode))
        return result

    def open_film(self, row, film_id):
        require(film_id is not None, 'Choose a full film ID')
        match = self.resolve(row, film_id)
        plan, = [p for p in self._plans if p['film']['film_id'] == film_id]
        return match, payload(self._data, plan)

    def verify(self, probe=False):
        report = receipt(self._cache)
        if probe:
            probes = {}
            pins = {f['film_id']: f['decoded_sha256'] for f in self._cache['films']}
            for plan in self._plans:
                start, film = plan['start'], plan['film']
                proof = bundle.probe_members(self._data[start:start + film['bundle']['bytes']], plan)
                fields(proof['decoded'], registered=True, sha256=pins[film['film_id']])
                probes[film['film_id']] = proof
            report['probes'] = probes
        return report

    def preview(self, args, row):
        require(args.film_id is not None, 'Choose a full film ID for a preview')
        require(not args.write_preview or not args.write_preview.resolve().is_relative_to(self._root),
                'Save the preview outside the cache')
        match = self.resolve(row, args.film_id)
        match['preview'] = library.preview_for(args, self._data, self._plans, match['selection'])
        return match


def run(args):
    if args.command == 'install':
        return install(args.folder, args.batch_sha256, args.out)
    cache = OfflineCache(args.folder, args.cache_sha256)
    if args.command == 'verify':
        return cache.verify(args.probe)
    row = json_record(read_limited(args.row, MAX_ROW))
    if args.preview or args.write_preview:
        return cache.preview(args, row)
    return cache.resolve(row, args.film_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('install', allow_abbrev=False)
    verify = commands.add_parser('verify', allow_abbrev=False)
    lookup = commands.add_parser('resolve', allow_abbrev=False)
    for sub in (create, verify, lookup):
        sub.add_argument('folder', type=Path)
        sub.add_argument('--batch-sha256' if sub is create else '--cache-sha256',
                         action=bundle.SingleValue, required=True)
    create.add_argument('--out', action=bundle.SingleValue, required=True, type=Path)
    verify.add_argument('--probe', action=bundle.SingleValue, nargs=0, default=False)
    lookup.add_argument('--row', type=Path, action=bundle.SingleValue, required=True)
    lookup.add_argument('--film-id', action=bundle.SingleValue)
    page = lookup.add_mutually_exclusive_group()
    for option in ('--write-preview', '--preview'):
        page.add_argument(option, action=bundle.SingleValue, type=Path)
    try:
        print(encoded(run(parser.parse_args())).decode('ascii'))
    except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError, OverflowError, RuntimeError,
            RecursionError, BadZipFile, struct.error, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, ValueError) else 'Check the cache, source batch or destination.'
        print(encoded(dict(integrity='NOT VERIFIED', decision='TEXT_ONLY', error=reason,
                           development_only=True, public_ready=False)).decode('ascii'))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
