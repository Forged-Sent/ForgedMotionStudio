"""One local workout session with a persistent, one-way preview withdrawal."""

import argparse
from base64 import b64encode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import uuid4

import consumer_bundle as bundle
import consumer_cache as cache
import consumer_day as day
import consumer_session as session
from consumer_batch import regular_file
from consumer_source import read_limited
from squat_portable import digest, encoded, fields, json_record, require


SCHEMA = 'fms-consumer-host/1'
MAX_RECORD = session.MAX_SESSION + 512
ACTIVE = 'active'
WITHDRAWN = 'withdrawn'
MARKER = 'access'


def prepare(folder, pin, row, film_id, workouts, out, *, include_day=False):
    """Only an explicit new installation can create an active marker."""
    root = bundle.destination(out)
    require(root == out.absolute() and not root.exists() and not root.is_relative_to(folder.resolve()),
            'Choose a fresh host folder outside the installed cache')
    for parent in root.parents:
        if parent == bundle.ROOT:
            break
        require(not any((parent / name).exists() for name in ('host.json', 'cache.json')),
                'Keep host records separate from other installations')
    reader = cache.OfflineCache(folder, pin)
    raw = session.begin(reader, row, film_id, workouts)
    marker = uuid4().bytes
    data = dict(schema=SCHEMA, cache_sha256=pin, session=json_record(raw), session_sha256=digest(raw),
                marker_sha256=digest(marker), **session.PRIVATE)
    if include_day:
        data.update(schema=day.SCHEMA, day=day.project(reader, data['session'], workouts))
    record = encoded(data)
    key = digest(record)
    root.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root.parent) as scratch:
        stage = Path(scratch) / 'host'
        stage.mkdir()
        (stage / 'host.json').write_bytes(record)
        (stage / MARKER).write_bytes(marker)
        result = Host(stage, key).status(folder)
        require(result['decision'] == 'TECHNICAL_PREVIEW', 'Host readback failed')
        require(not root.exists(), 'Host folder already exists')
        stage.rename(root)
    return result


class Host:
    """The external pin authenticates the original row. It never grants playback by itself."""

    def __init__(self, root, key):
        self.root = bundle.destination(root)
        require(self.root == root.absolute(), 'Redirected host folder')
        self.key = key
        data = self.record()
        self.raw = encoded(data['session'])
        self.session_pin = data['session_sha256']
        self.saved = session.saved_row(self.raw, self.session_pin)
        self.day = day.checked(data['day'], self.saved) if data['schema'] == day.SCHEMA else None
        self.cache_pin = data['cache_sha256']
        require(self.cache_pin == self.saved['cache_sha256'], 'Wrong installation for session')
        self.marker_pin = data['marker_sha256']
        require(isinstance(self.marker_pin, str) and re.fullmatch('[0-9a-f]{64}', self.marker_pin),
                'Invalid host marker digest')
        self.lock = Lock()

    def record(self):
        raw = read_limited(regular_file(self.root / 'host.json'), MAX_RECORD + day.MAX_DAY)
        require(digest(raw) == self.key, 'Host record differs')
        data = json_record(raw)
        fields(data, **session.PRIVATE)
        keys = {'schema', 'marker_sha256', 'session', 'session_sha256', 'cache_sha256', *session.PRIVATE}
        if data['schema'] == day.SCHEMA:
            keys.add('day')
        else:
            require(data['schema'] == SCHEMA and len(raw) <= MAX_RECORD, 'Unexpected host schema or size')
        require(data.keys() == keys and encoded(data) == raw, 'Unexpected host fields')
        return data

    def state(self):
        # Trust the pinned value, never the filename. A withdrawn installation
        # retains no copy of the random value that enabled this particular row.
        self.record()
        cache.directory(self.root, ['host.json', MARKER])
        marker = read_limited(regular_file(self.root / MARKER), 16)
        if marker == b'withdrawn':
            return WITHDRAWN
        require(len(marker) == 16 and digest(marker) == self.marker_pin, 'Host marker differs')
        return ACTIVE

    def withdraw(self):
        # The same immutable host pin remains valid for text after this
        # transition. No media or cache access is needed, even for a retry.
        with self.lock:
            if self.state() == ACTIVE:
                with TemporaryDirectory(dir=self.root.parent) as scratch:
                    stage = Path(scratch) / MARKER
                    stage.write_bytes(b'withdrawn')
                    if self.state() == ACTIVE:
                        stage.replace(self.root / MARKER)
            require(self.state() == WITHDRAWN, 'Withdrawal could not be confirmed')
        return dict(host_sha256=self.key, decision='TEXT_ONLY', reason='WITHDRAWN', **session.PRIVATE)

    def resume(self, folder):
        try:
            if self.state() == WITHDRAWN:
                return self.saved, None, 'WITHDRAWN'
            result = session.resume(self.raw, self.session_pin, (folder, self.cache_pin), self.day)
            # A withdrawal during cache reconstruction must win.
            if self.state() == WITHDRAWN:
                return self.saved, None, 'WITHDRAWN'
            return result
        except session.INVALID:
            return self.saved, None, 'NOT_VERIFIED'

    def status(self, folder):
        saved, media, reason = self.resume(folder)
        result = dict(host_sha256=self.key, session_sha256=self.session_pin, cache_sha256=self.cache_pin,
                      row=dict(saved['row']), film_id=saved['film_id'], reason=reason,
                      decision='TECHNICAL_PREVIEW' if media else 'TEXT_ONLY', **session.PRIVATE)
        if self.day:
            result.update(schema=day.SCHEMA, day_sha256=digest(encoded(self.day)),
                          exercises=len(self.day['exercises']))
        if media:
            plan, _ = media
            result.update(selection=plan['workout'], review=plan['review'], technique_review='pending',
                          manifest_sha256=plan['film']['manifest_sha256'])
        return result


class Workout(BaseHTTPRequestHandler):
    """Serve only one fixed session. No filesystem routes, user paths or request bodies."""

    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def reply(self, status, data=b'', mime='text/plain'):
        self.send_response(status)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        if data:
            self.wfile.write(data)

    def local(self):
        return (self.headers.get_all('Host') == [self.server.authority]
                and self.headers.get_all('Origin') in (None, ['http://' + self.server.authority])
                and self.headers.get_all('Content-Length', ['0']) == ['0']
                and 'Transfer-Encoding' not in self.headers)

    def do_GET(self):
        if not self.local() or self.path != '/':
            return self.reply(404)
        saved, media, reason = self.server.host.resume(self.server.folder)
        html = session.page(saved, media, reason, host=self.server.visit, day=self.server.host.day)
        self.reply(200, html, 'text/html')

    def do_POST(self):
        if (not self.local() or self.headers.get_all('Origin') != ['http://' + self.server.authority]
                or self.headers.get_all('X-FMS-Visit') != [self.server.visit]):
            return self.reply(403)
        host = self.server.host
        try:
            if self.path == '/withdraw':
                host.withdraw()
                return self.reply(204)
            if self.path == '/current':
                return self.reply(204 if host.state() == ACTIVE else 410)
            if self.path == '/film':
                _, media, reason = host.resume(self.server.folder)
                if not media:
                    return self.reply(410 if reason == 'WITHDRAWN' else 409)
                # Use exactly the same bounded base64 and ZIP reader as the
                # standalone page. Serialize the final check with withdrawal.
                content = b64encode(media[1])
                with host.lock:
                    if host.state() == ACTIVE:
                        return self.reply(200, content)
                    return self.reply(410)
        except session.INVALID:
            return self.reply(409)
        self.reply(404)


def local_server(host, folder):
    server = ThreadingHTTPServer(('127.0.0.1', 0), Workout)
    server.host = host
    server.folder = folder
    server.visit = uuid4().hex
    server.authority = '127.0.0.1:' + str(server.server_port)
    return server


def run(args):
    if args.command == 'prepare':
        row = json_record(read_limited(args.row, cache.MAX_ROW))
        return prepare(args.folder, args.cache_sha256, row, args.film_id,
                       read_limited(args.workouts, bundle.MAX_FNS), args.out, include_day=args.include_day)
    host = Host(args.folder, args.host_sha256)
    if args.command == 'withdraw':
        return host.withdraw()
    result = host.status(args.cache)
    if args.command == 'status':
        return result
    with local_server(host, args.cache) as server:
        print(encoded(dict(result, url='http://' + server.authority + '/')).decode('ascii'), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('prepare', 'serve', 'status', 'withdraw'):
        cmd = commands.add_parser(name, allow_abbrev=False)
        if name == 'prepare':
            cmd.add_argument('--include-day', action='store_true',
                             help='Show the other prescribed exercises as text. Open this one film on request.')
        cmd.add_argument('folder', type=Path, help='Installed cache' if name == 'prepare' else 'Host folder')
        options = ['cache-sha256', 'row', 'film-id', 'workouts', 'out'] if name == 'prepare' else ['host-sha256']
        if name in ('serve', 'status'):
            options.append('cache')
        for option in options:
            kind = Path if option in ('row', 'workouts', 'out', 'cache') else str
            cmd.add_argument('--' + option, action=bundle.SingleValue, type=kind, required=True)
    args = parser.parse_args()
    try:
        result = run(args)
    except session.INVALID:
        print(encoded(dict(decision='TEXT_ONLY', reason='NOT_VERIFIED', **session.PRIVATE)).decode('ascii'))
        raise SystemExit(1)
    if result:
        print(encoded(result).decode('ascii'))
        if args.command == 'status' and result['decision'] != 'TECHNICAL_PREVIEW':
            raise SystemExit(1)


if __name__ == '__main__':
    main()
