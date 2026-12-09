"""Serve the local Studio and its supported air-squat builds on loopback."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Lock
from urllib.parse import urlsplit

API = '/api/squat-builds'
OPEN_REVIEW = '/api/open-review'
DUMBBELL = '/api/equipment/dumbbell'
ROOT = Path(__file__).resolve().parents[1]


class Builds:
    def __init__(self):
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='squat-build')
        self.lock = Lock()
        self.jobs = {}

    def start(self, seconds, arm_path='low-arm'):
        from squat_timing import build_id, recipe_for
        key = build_id(recipe_for(seconds, arm_path))
        with self.lock:
            existing = self.jobs.get(key)
            if existing and existing['state'] in ('queued','building'):
                return existing.copy()
            job = dict(id=key, arm_path=arm_path, duration_s=seconds, state='queued',
                       stage_code='queued', stage='Waiting for the local builder')
            self.jobs[key] = job
            self.worker.submit(self.execute, key, seconds, arm_path)
            return job.copy()

    def execute(self, key, seconds, arm_path):
        def progress(code, stage):
            if code not in ('parent', 'timing', 'geometry', 'native', 'render', 'encode', 'package'):
                raise ValueError('Unrecognized build progress stage.')
            with self.lock:
                self.jobs[key].update(state='building', stage_code=code, stage=stage)
        try:
            # Each request runs the currently fingerprinted sources. A server
            # left open across edits must never qualify bytes with old imports.
            failure, result = None, None
            if not (ROOT/'studio/squat_timed_build.py').is_file():
                raise ValueError('Generating a squat requires the Studio build sources and dependencies listed in studio/README.md.')
            cmd = [sys.executable, '-u', 'studio/squat_timed_build.py', '--seconds', str(seconds),
                   '--arm-path', arm_path, '--events']
            with subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding='utf-8', errors='replace',
                                  env=dict(os.environ, PYTHONIOENCODING='utf-8', OPENBLAS_NUM_THREADS='1')) as child:
                for line in child.stdout:
                    if line.startswith('STUDIO '):
                        event = json.loads(line[7:])
                        if 'stage' in event:
                            progress(event['stage_code'], event['stage'])
                        elif 'result' in event:
                            result = event['result']
                        elif 'error' in event:
                            failure = event['error']
                    elif line.startswith('ModuleNotFoundError:') and failure is None:
                        failure = (line.partition(':')[2].strip() + '. Check the Python build dependencies in '
                                   f'studio/README.md for this interpreter ({sys.executable}).')
                if (child.wait() or not result or result.get('id') != key or result.get('duration_s') != seconds
                        or result.get('arm_path') != arm_path):
                    raise RuntimeError(failure or 'Local builder exited without a matching completed build.')
            with self.lock:
                self.jobs[key].update(result, state='ready', stage_code='ready', stage='Verified build ready')
        except Exception as error:
            with self.lock:
                self.jobs[key].update(state='failed', stage_code='failed', stage=str(error))

    def status(self, key):
        with self.lock:
            return self.jobs.get(key, {}).copy()


class Studio(SimpleHTTPRequestHandler):
    def json_response(self, status, value):
        data = json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get('Host') in {f'127.0.0.1:{port}', f'localhost:{port}'}

    def do_POST(self):
        if self.server.review is not None or self.path not in (API, OPEN_REVIEW, DUMBBELL):
            return self.json_response(404, {'error':'Unknown local Studio route.'})
        if not self.local_host() or self.headers.get('Origin') != 'http://' + self.headers['Host']:
            return self.json_response(403, {'error':'Open this action from the local Studio.'})
        if self.path == OPEN_REVIEW:
            return self.open_review()
        if self.path == DUMBBELL:
            if self.headers.get('Content-Length', '0') != '0':
                return self.json_response(400, {'error': 'The standalone dumbbell uses its fixed geometry.'})
            # Fresh sources and one publication at a time, including a double click
            # in two tabs. This small build needs neither a queue nor a job poller.
            with self.server.equipment_lock:
                command = [sys.executable, 'studio/dumbbell_inspection.py']
                try:
                    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                            errors='replace', timeout=300)
                    if result.returncode:
                        raise ValueError(result.stderr.strip().splitlines()[-1] if result.stderr.strip()
                                         else 'The dumbbell build failed.')
                    return self.json_response(200, json.loads(result.stdout))
                except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                    return self.json_response(422, {'error': str(error)})
        if self.headers.get_content_type() != 'application/json':
            return self.json_response(415, {'error':'Expected an application/json build request.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 256:
                raise ValueError('Invalid build request size.')
            data = json.loads(self.rfile.read(length))
            if (not isinstance(data, dict) or set(data) not in ({'variation','duration_s'}, {'variation','duration_s','arm_path'})
                    or data['variation'] != 'air-squat'):
                raise ValueError('Select the supported air-squat fixture.')
            job = self.server.builds.start(data['duration_s'], data.get('arm_path', 'low-arm'))
        except (ValueError, UnicodeError) as error:
            return self.json_response(400, {'error':str(error)})
        self.json_response(202, job)

    def open_review(self):
        from squat_portable import MAX_BYTES, browser_review
        if self.headers.get_content_type() != 'application/zip':
            return self.json_response(415, {'error':'Choose a timed review ZIP.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= MAX_BYTES:
                raise ValueError('Choose a nonempty review ZIP up to 32 MiB.')
            data = self.rfile.read(length)
            if len(data) != length:
                raise ValueError('The selected ZIP could not be read in full.')
            selection = browser_review(data, self.headers.get('X-Review-SHA256'))
        except ValueError as error:
            return self.json_response(400, {'error':str(error)})
        self.json_response(200, selection)

    def do_GET(self):
        if not self.local_host():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path.startswith('/api/'):
            match = re.fullmatch(API + r'/([0-9a-f]{64})', path)
            job = self.server.builds.status(match[1]) if match and self.server.builds else None
            return self.json_response(200, job) if job else self.json_response(404, {'error':'Build request not found.'})
        super().do_GET()

    def send_head(self):
        # The build server serves Studio inputs and completed outputs on this
        # machine. Scratch builds, private reference cache and Git stay local.
        path = urlsplit(self.path).path
        if self.local_host() and self.server.review is not None and path.startswith('/portable-review/'):
            name = path.removeprefix('/portable-review/')
            data = self.server.review.get(name)
            if data is None:
                self.send_error(404)
                return None
            self.send_response(200)
            self.send_header('Content-Type', self.guess_type(name))
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            return BytesIO(data)
        file = Path(self.translate_path(self.path)).resolve()
        if not self.local_host() or not file.is_relative_to(ROOT):
            self.send_error(403)
            return None
        parts = file.relative_to(ROOT).parts
        if self.server.review is not None and (not parts or parts[0] not in {'studio','node_modules','favicon.ico'}):
            self.send_error(404)
            return None
        if (any(part.startswith('.') for part in parts)
                or parts and parts[0] not in {'index.html','favicon.ico','studio','outputs','node_modules',
                                              'docs','reference-library','motions','pipeline','LICENSE','assets'}):
            self.send_error(403)
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404)
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, help='Authoring defaults to 8000. Each ZIP review gets a free local port.')
    parser.add_argument('--review-zip', type=Path, help='Open one downloaded timed squat ZIP for read-only review.')
    parser.add_argument('--sha256', help='Match a ZIP fingerprint received separately.')
    args = parser.parse_args()
    review = None
    if args.review_zip:
        from squat_portable import load_review
        try:
            manifest, review, digest = load_review(args.review_zip, args.sha256)
        except (OSError, ValueError) as error:
            parser.exit(1, f'Cannot open review ZIP: {error}\n')
        review['session.json'] = json.dumps(dict(archive_sha256=digest,
            camera=manifest['presentation']['camera'], expected_hash_matched=bool(args.sha256))).encode()
    elif args.sha256:
        parser.error('--sha256 requires a review ZIP')
    port = args.port if args.port is not None else (0 if review is not None else 8000)
    with ThreadingHTTPServer(('127.0.0.1', port), partial(Studio, directory=ROOT)) as server:
        server.review = review
        server.equipment_lock = Lock()
        server.builds = Builds() if review is None else None
        route = 'studio/?fixture=portable-review' if review is not None else ''
        print(f'Forged Motion Studio http://127.0.0.1:{server.server_port}/{route}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if server.builds:
                server.builds.worker.shutdown(cancel_futures=True)


if __name__ == '__main__':
    main()
