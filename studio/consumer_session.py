"""Keep one original workout row when a private film is suspended or withdrawn."""

import argparse
from base64 import b64encode
from html import escape
import json
import os
from pathlib import Path
import re
from string import Template
import struct
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import consumer_bundle as bundle
import consumer_cache as cache
import consumer_day
import consumer_library as library
from consumer_source import read_limited
from fns_crosswalk import SETUPS
from squat_portable import digest, encoded, fields, json_record, require


SCHEMA = 'fms-consumer-session/1'
MAX_SESSION = 4096
INVALID = (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError,
           RecursionError, BadZipFile, struct.error, RuntimeError, NotImplementedError)
PRIVATE = dict(development_only=True, public_ready=False)
REASONS = {
    'WITHDRAWN': 'Preview access was withdrawn.',
    'CHANGED_CACHE': 'The film library changed. Start a new review.',
    'NOT_VERIFIED': 'The saved recording could not be verified.',
}


def record(match, prescription):
    """Only text and selection identity. Never serialize a grant, history or logging data."""
    return dict(schema=SCHEMA, row=match['row'], displayName=match['displayName'],
                weightMode=match['weightMode'], prescription=prescription,
                film_id=match['selection']['film_id'], cache_sha256=match['cache_sha256'], **PRIVATE)


def begin(reader, row, film_id, workouts):
    require(isinstance(film_id, str), 'Choose a full film ID')
    match = reader.resolve(row, film_id)
    # The cache deliberately omits prescriptions. Project just this line from
    # the independently pinned plan. Text cannot participate in film selection.
    require(digest(workouts) == row['workouts_sha256'], 'Wrong workout revision')
    day = json.loads(workouts)[row['day'] - 1]
    fields(day, day=row['day'])
    movement, text = day['exercises'][row['position']]
    require(movement == row['movementId'] and isinstance(text, str) and text.strip(),
            'Missing or different planned exercise')
    raw = encoded(record(match, text))
    require(len(raw) <= MAX_SESSION, 'Oversized session')
    return raw


def saved_row(raw, expected):
    """Verify the independently retained session digest even for a text-only resume."""
    require(0 < len(raw) <= MAX_SESSION and digest(raw) == expected, 'Wrong session fingerprint')
    saved = json_record(raw)
    fields(saved, schema=SCHEMA, **PRIVATE)
    row = saved['row']
    fields(row, schema=cache.ROW, program='Forged')
    require(row.keys() == {'schema', 'program', 'movements_sha256', 'workouts_sha256', 'day', 'position',
                           'fourthDay', 'movementId', 'equipment'} and
            type(row['day']) is int and 1 <= row['day'] <= 365 and
            type(row['position']) is int and row['position'] >= 0 and
            type(row['fourthDay']) is bool and row['equipment'] in SETUPS and
            all(isinstance(s, str) and s.strip() for s in
                (row['movementId'], saved['displayName'], saved['prescription'])) and
            saved['weightMode'] in ('required', 'optional', 'none') and
            all(isinstance(s, str) and re.fullmatch('[0-9a-f]{64}', s) for s in
                (saved['film_id'], saved['cache_sha256'], row['movements_sha256'], row['workouts_sha256'])),
            'Incomplete session context')
    require(saved.keys() == {'schema', 'row', 'displayName', 'weightMode', 'prescription', 'film_id',
                             'cache_sha256', *PRIVATE} and raw == encoded(saved), 'Unexpected session fields')
    return saved


def resume(raw, expected, current, day=None):
    """The host supplies the current trusted (folder, pin) or None. Never infer it from the session."""
    saved = saved_row(raw, expected)
    if current is None:
        return saved, None, 'WITHDRAWN'
    folder, pin = current
    if pin != saved['cache_sha256']:
        return saved, None, 'CHANGED_CACHE'
    try:
        # Always reopen. A cached handle predating a withdrawal or interrupted
        # replacement is not evidence that the installed library is still valid.
        reader = cache.OfflineCache(Path(folder), pin)
        if day is not None:
            consumer_day.checked(day, saved, reader)
        row = saved['row']
        match, files = reader.open_film(row, saved['film_id'])
        require(encoded(record(match, saved['prescription'])) == raw, 'Saved selection differs')
        data = bundle.stored_zip(files)
        require(len(data) <= library.MAX_PREVIEW_ZIP, 'Oversized session film')
        catalog = encoded(bundle.catalog_for(json_record(files['manifest.json']), data))
        _, plan = bundle.reopen(data, catalog, digest(catalog), row['movementId'], row['equipment'])
        fields(plan['film'], film_id=saved['film_id'], binding=match['selection']['binding'])
        require(all(m['role'] != 'model' for m in plan['members']), 'Video-only session required')
        return saved, (dict(plan, workout=match['selection']), data), None
    except INVALID:
        return saved, None, 'NOT_VERIFIED'


def page(saved, media, reason, *, host=None, day=None):
    """Render the host's workout text independently. Never ship bytes on a refused resume."""
    require((media is None and reason in REASONS) or (media is not None and reason is None),
            'Inconsistent media decision')
    require(day is None or host is not None, 'A day requires the local host')
    here = Path(__file__).parent
    template = Template((here / 'consumer_session.html').read_text(encoding='utf-8'))
    modules = archive = ''
    if media:
        plan, data = media
        names = ('exercise_recording.js', 'consumer_media.js', 'consumer_clock.js',
                 'consumer_preview.js', 'consumer_session.js')
        modules = '\n'.join((here / name).read_text(encoding='utf-8') for name in names)
        context = dict(plan=plan, cache_sha256=saved['cache_sha256'], session_sha256=digest(encoded(saved)))
        if host is None:
            start = 'startSession'
            archive = ('<script type="application/octet-stream" id="archive">' +
                       b64encode(data).decode('ascii') + '</script>')
        else:
            # Only the local host may request a fresh decision. Never embed
            # media or a persistent grant in its page, even on first load.
            start = 'startHostedSession'
            modules += '\n' + (here / 'consumer_host.js').read_text(encoding='utf-8')
            context['visit'] = host
            if day is not None:
                start = 'startWorkoutDay'
                modules += '\n' + (here / 'consumer_day.js').read_text(encoding='utf-8')
        modules += '\n' + start + '(' + encoded(context).decode('ascii').replace('<', r'\u003c') + ');'
    row = saved['row']
    values = dict(
        name=escape(saved['displayName']), day=row['day'], slot=row['position'] + 1,
        equipment=escape(row['equipment']), prescription=escape(saved['prescription']),
        badge='Private technical preview' if media else 'Private · Text only',
        movement=escape(row['movementId']), fourth='on' if row['fourthDay'] else 'off',
        message=REASONS.get(reason, 'Checking the recording…'))
    panel = Template((here / 'consumer_session_panel.html').read_text(encoding='utf-8').rstrip()).substitute(values)
    extra_style = ''
    if day is not None:
        panel, extra_style = consumer_day.layout(day, saved, panel, REASONS.get(reason))
    location = 'Forged plan' if day is not None else f"Day {row['day']} · #{row['position']+1}"
    html = template.substitute(values, script=modules, archive=archive, panel=panel,
                               extra_style=extra_style, location=location)
    if media and host is not None:
        html = html.replace("default-src 'none';", "default-src 'none'; connect-src 'self';", 1)
    sealed = bundle.seal_player(html)
    require(len(sealed) <= library.MAX_PLAYER, 'Oversized session page')
    return sealed


def publish(path, data, suffix, outside):
    target = bundle.destination(path)
    require(target == path.absolute() and target.suffix == suffix and not target.exists()
            and (outside is None or not target.is_relative_to(outside.resolve())),
            'Use a new file outside the cache')
    # On withdrawal the old folder is deliberately unknown. A text-only
    # page must not invalidate an installed library's closed file layout.
    for folder in target.parents:
        if folder == bundle.ROOT:
            break
        require(not (folder / 'cache.json').exists(), 'Keep session files outside installed libraries')
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as scratch:
        stage = Path(scratch) / 'checked'
        stage.write_bytes(data)
        require(stage.read_bytes() == data, 'Incomplete staged file')
        os.link(stage, target)  # Publish complete bytes without replacing an existing file.


def run(args):
    if args.command == 'begin':
        reader = cache.OfflineCache(args.folder, args.cache_sha256)
        row = json_record(read_limited(args.row, cache.MAX_ROW))
        raw = begin(reader, row, args.film_id, read_limited(args.workouts, bundle.MAX_FNS))
        saved_row(raw, digest(raw))
        publish(args.out, raw, '.json', args.folder)
        return dict(integrity='PASS', session_sha256=digest(raw), bytes=len(raw), **PRIVATE)
    raw = read_limited(args.session, MAX_SESSION)
    saved, media, reason = resume(raw, args.session_sha256, args.current)
    result = dict(integrity='PASS' if media else 'NOT VERIFIED', session_sha256=digest(raw),
                  decision='TECHNICAL_PREVIEW' if media else 'TEXT_ONLY', reason=reason, **PRIVATE)
    if media:
        plan, _ = media
        result.update(selection=plan['workout'], film=plan['film'], members=plan['members'], review=plan['review'])
    if args.write_page or args.page:
        content = page(saved, media, reason)
        if args.write_page:
            publish(args.write_page, content, '.html', Path(args.current[0]) if args.current else None)
        else:
            require(read_limited(args.page, library.MAX_PLAYER) == content, 'Page differs from current decision')
        result.update(page_sha256=digest(content), bytes=len(content))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('begin', allow_abbrev=False)
    create.add_argument('folder', type=Path)
    for name in ('cache-sha256', 'row', 'film-id', 'workouts', 'out'):
        create.add_argument('--' + name, action=bundle.SingleValue, required=True,
                            type=Path if name in ('row', 'workouts', 'out') else str)
    load = commands.add_parser('resume', allow_abbrev=False)
    load.add_argument('session', type=Path)
    load.add_argument('--session-sha256', action=bundle.SingleValue, required=True)
    load.add_argument('--current', nargs=2, action=bundle.SingleValue, metavar=('FOLDER', 'CACHE_SHA256'),
                      help='Supply current independent trust. Omit for a withdrawn preview.')
    pages = load.add_mutually_exclusive_group()
    for name in ('page', 'write-page'):
        pages.add_argument('--' + name, type=Path, action=bundle.SingleValue)
    try:
        result = run(parser.parse_args())
    except INVALID as error:
        result = dict(integrity='NOT VERIFIED', decision='TEXT_ONLY',
                      error=str(error) if isinstance(error, ValueError) else 'Check session inputs and destination.',
                      **PRIVATE)
    print(encoded(result).decode('ascii'))
    if result['integrity'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
