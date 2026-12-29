"""Serve the local Studio, authoring and diagnostic review on loopback."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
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
from uuid import uuid4

API = '/api/squat-builds'
OPEN_REVIEW = '/api/open-review'
DUMBBELL = '/api/equipment/dumbbell'
ANIMATION_BUILDS = '/api/animation-builds'
ANIMATION_REVIEWS = '/api/animation-reviews'
CURL_REVIEW = ANIMATION_REVIEWS + '/curl'
EXERCISES = '/api/exercises'
EXERCISE_RESEARCH = '/api/exercise-research'
EXERCISE_REQUESTS = '/api/exercise-requests'
EXERCISE_RUNS = '/api/exercise-runs'
EXERCISE_REVIEWS = '/api/exercise-reviews'
EXERCISE_FILMS = '/api/exercise-films'
EXERCISE_BATCH = '/api/exercise-batch'
SELECTION_PIN = 'X-Selection-SHA256'
INPUT_PIN = 'X-Exercise-Inputs-SHA256'
TIMED_ZIP = re.compile(r'outputs/squat-builds/([0-9a-f]{64})/air-squat-(front|side)-([0-9a-f]{16})\.zip')
ROOT = Path(__file__).resolve().parents[1]


class Builds:
    def __init__(self):
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='squat-build')
        self.lock = Lock()
        self.jobs = {}

    @staticmethod
    def fail(job, error):
        """Keep private worker paths and subprocess output out of the shared form."""
        message = str(error)
        if 'request' in job:
            # Include the run ID in the local log so a detailed failure can be
            # diagnosed even after the browser reconnects to another run.
            try:
                print(f"Exercise run {job['run']}: {error}", file=sys.stderr)
            except (OSError, ValueError):
                pass  # A closed console cannot keep a failed job in progress.
            step = {
                'parent':'preparing the squat model',
                'timing':'writing the animation',
                'geometry':'checking the model and motion',
                'native':'checking the export in Blender',
                'validation':'validating the 3D files',
                'render':'recording the camera views',
                'encode':'encoding the recordings',
                'package':'verifying the review files',
                'ready':'rechecking the completed review',
            }.get(job.get('stage_code'), 'checking the local build inputs')
            message = f"Stopped while {step}. See the Studio server log for run {job['run'][:8]}."
        job.pop('review', None)
        job.update(state='failed', stage_code='failed', stage=message)

    def start(self, seconds, arm_path='low-arm'):
        from exercise_variations import SQUAT, request_for
        return self._queue(request_for(SQUAT, dict(duration_s=seconds, arm_path=arm_path)), legacy=True)

    def start_animation(self, seconds):
        from exercise_variations import CARRY, request_for
        return self._queue(request_for(CARRY, dict(duration_s=seconds)), legacy=True)

    def start_legacy(self, variation, data):
        from exercise_variations import legacy_request
        return self._queue(legacy_request(variation, data), legacy=True)

    def start_exercise(self, data, *, inputs_sha256=None):
        from exercise_variations import check_rebuild_inputs, validate_request
        request = validate_request(data)
        if inputs_sha256 is not None:
            check_rebuild_inputs(request, inputs_sha256)
        return self._queue(request, legacy=False, inputs_sha256=inputs_sha256)

    def _queue(self, request, *, legacy, inputs_sha256=None):
        """Dispatch a validated request. Only the server selects storage and job IDs."""
        from exercise_variations import CARRY, RUN, SQUAT
        from squat_timing import build_id, recipe_for
        variation = request['variation_id']
        settings = request['parameters']
        seconds = settings['duration_s']
        job = dict(state='queued', stage='Waiting for the local builder')
        if not legacy:
            run = uuid4().hex
            job.update(schema=RUN, run=run, request=request)
            if inputs_sha256 is not None:
                job['inputs_sha256'] = inputs_sha256
        elif variation == SQUAT:
            run = build_id(recipe_for(seconds, settings['arm_path']))
            job.update(id=run, stage_code='queued', **settings)
        else:
            run = 'carry-' + uuid4().hex[:16]
            job.update(run=run)
        if variation == SQUAT:
            task = (self.execute, run, seconds, settings['arm_path'])
        elif variation == CARRY:
            task = (self.execute_animation, run, seconds)
        else:
            raise ValueError('No builder for this variation')
        with self.lock:
            existing = self.jobs.get(run)
            if existing and legacy and variation == SQUAT and existing['state'] in ('queued', 'building'):
                return existing.copy()
            self.jobs[run] = job
            self.worker.submit(*task, *(() if legacy else (request,)))
            return deepcopy(job)

    def check_inputs(self, run, variation, request):
        """A queued job can outlive the source snapshot that admitted it."""
        from exercise_variations import CARRY, carry_inputs, check_local_sources, check_rebuild_inputs, missing_tools
        if request:
            with self.lock:
                pin = self.jobs[run].get('inputs_sha256')
            if pin is not None:
                check_rebuild_inputs(request, pin)
                return
        check_local_sources(variation)
        if request and missing_tools(variation):
            raise ValueError('Missing local build tools')
        if variation == CARRY:
            carry_inputs()

    @staticmethod
    def verified_delivery(job, receipt):
        from exercise_variations import delivery
        options = {'inputs_sha256':job['inputs_sha256']} if 'inputs_sha256' in job else {}
        return delivery(job['run'], job['request'], receipt, **options)

    def execute(self, key, seconds, arm_path, request=None):
        def progress(code, stage):
            if code not in ('parent', 'timing', 'geometry', 'native', 'render', 'encode', 'package'):
                raise ValueError('Unrecognized build progress stage.')
            with self.lock:
                self.jobs[key].update(state='building', stage_code=code, stage=stage)
        try:
            from exercise_variations import SQUAT
            self.check_inputs(key, SQUAT, request)
            # Each request runs the currently fingerprinted sources. A server
            # left open across edits must never qualify bytes with old imports.
            failure, result = None, None
            if not (ROOT/'studio/squat_timed_build.py').is_file():
                raise ValueError('Generating a squat requires the Studio build sources and dependencies listed in studio/README.md.')
            cmd = [sys.executable, '-u', 'studio/squat_timed_build.py', '--seconds', str(seconds),
                   '--arm-path', arm_path, '--events']
            expected = key
            if request:
                from squat_timing import build_id, recipe_for
                expected = build_id(recipe_for(seconds, arm_path))
                cmd.extend(['--exercise-run', key])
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
                if (child.wait() or not result or result.get('id') != expected or result.get('duration_s') != seconds
                        or result.get('arm_path') != arm_path):
                    raise RuntimeError(failure or 'Local builder exited without a matching completed build.')
            if request:
                result = dict(review=self.verified_delivery(self.jobs[key], result), _receipt=result)
            with self.lock:
                self.jobs[key].update(result, state='ready', stage_code='ready', stage='Verified build ready')
        except Exception as error:
            with self.lock:
                self.fail(self.jobs[key], error)

    def status(self, key):
        with self.lock:
            job = deepcopy(self.jobs.get(key, {}))
        receipt = job.pop('_receipt', None)
        if 'request' in job and job['state'] == 'ready':
            from exercise_variations import check_local_sources
            try:
                check_local_sources(job['request']['variation_id'])
                if receipt is None or job['run'] != key or self.verified_delivery(job, receipt) != job['review']:
                    raise ValueError('The completed exercise delivery changed.')
            except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError,
                    IndexError, ImportError, OverflowError) as error:
                self.fail(job, error)
        if 'request' in job and job['state'] == 'building':
            from exercise_variations import stage_progress
            # A missing progress file cannot override the worker's actual
            # state. Do the optional directory reads outside the job lock.
            try:
                progress = stage_progress(job)
                if progress:
                    job['progress'] = progress
            except (OSError, ImportError):
                pass
        return job

    def execute_animation(self, run, seconds, request=None):
        try:
            from exercise_variations import CARRY
            self.check_inputs(run, CARRY, request)
            name = 'carry-' + run if request else run
            command = [sys.executable, '-u', 'studio/athlete_carry_loaded.py', name, '--generate', '--seconds', str(seconds)]
            env = dict(os.environ, PYTHONIOENCODING='utf-8', OPENBLAS_NUM_THREADS='1')
            with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding='utf-8', errors='replace', env=env) as child:
                stages = {'Retargeting':'geometry', 'Recording':'render', 'Checking':'validation',
                          'Reopening':'native', 'Verifying':'package'}
                last = ''
                for line in child.stdout:
                    last = line.strip() or last
                    stage = stages.get(last.partition(' ')[0])
                    if stage:
                        with self.lock:
                            self.jobs[run].update(state='building', stage=last)
                            if request:
                                self.jobs[run]['stage_code'] = stage
                code = child.wait()
            if code != 2:
                raise ValueError(last or f'Carry build exited with {code}')
            result = json.loads(last)
            if (result.get('run') != name or result.get('variation') != CARRY or
                    result.get('engineering') != 'BLOCKED' or result.get('contact') != 'BLOCKED' or
                    result.get('public_ready') is not False or
                    not re.fullmatch(r'[a-f0-9]{64}', result.get('archive_sha256', ''))):
                raise ValueError('The builder exited without a matching review package')
            review = {}
            if request:
                review = dict(review=self.verified_delivery(self.jobs[run], result), _receipt=result, stage_code='ready')
            with self.lock:
                self.jobs[run].update(review, state='ready', stage='Verified review package ready')
        except Exception as error:
            with self.lock:
                self.fail(self.jobs[run], error)


class Studio(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript'}

    def copyfile(self, source, outputfile):
        # Entering Exercise Studio cancels the library's in-flight previews.
        # Only handle an interrupted socket write. Keep file read errors and
        # all verification failures visible.
        while block := source.read(64 * 1024):
            try:
                outputfile.write(block)
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                self.close_connection = True
                self.log_message('File transfer interrupted by client')
                return

    def json_response(self, status, value):
        data = json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get('Host') in {f'127.0.0.1:{port}', f'localhost:{port}'}

    def do_HEAD(self):
        if self.path.startswith((EXERCISES, EXERCISE_RESEARCH, EXERCISE_FILMS, EXERCISE_BATCH)):
            return self.do_GET()
        super().do_HEAD()

    def do_POST(self):
        if self.server.review is not None or self.path not in (
                API, OPEN_REVIEW, DUMBBELL, ANIMATION_BUILDS, ANIMATION_REVIEWS, CURL_REVIEW,
                EXERCISE_REQUESTS, EXERCISE_RUNS, EXERCISE_REVIEWS, EXERCISE_FILMS, EXERCISE_BATCH):
            return self.json_response(404, {'error':'Unknown local Studio route.'})
        if not self.local_host() or self.headers.get('Origin') != 'http://' + self.headers['Host']:
            return self.json_response(403, {'error':'Open this action from the local Studio.'})
        if self.path in (EXERCISE_FILMS, EXERCISE_BATCH):
            return self.exercise_films()
        if self.path == OPEN_REVIEW:
            return self.open_review()
        if self.path in (ANIMATION_REVIEWS, CURL_REVIEW, EXERCISE_REVIEWS):
            return self.open_animation_review()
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
            if not 0 < length <= (1024 if self.path in (EXERCISE_REQUESTS, EXERCISE_RUNS) else 256):
                raise ValueError('Invalid build request size.')
            from exercise_variations import request_record
            data = request_record(self.rfile.read(length))
            pins = self.headers.get_all(INPUT_PIN, [])
            if pins and (self.path != EXERCISE_RUNS or len(pins) != 1):
                raise ValueError('Supply one build input fingerprint only for an exercise run.')
            if self.path == EXERCISE_REQUESTS:
                from exercise_variations import validate_request
                return self.json_response(200, validate_request(data))
            if self.path == EXERCISE_RUNS:
                return self.json_response(202, self.server.builds.start_exercise(data, inputs_sha256=pins[0] if pins else None))
            from exercise_variations import CARRY, SQUAT
            job = self.server.builds.start_legacy(CARRY if self.path == ANIMATION_BUILDS else SQUAT, data)
        except (ValueError, UnicodeError, RecursionError) as error:
            return self.json_response(400, {'error':str(error)})
        self.json_response(202, job)

    def exercise_films(self):
        from consumer_studio import FilmProblem
        from squat_portable import digest, encoded, json_record

        batch = self.path == EXERCISE_BATCH
        library = getattr(self.server, 'authoring' if batch else 'films', None)
        try:
            if library is None:
                raise FilmProblem('setup')
            limit = 2048
            if batch:
                from consumer_authoring import MAX_SELECTION
                limit = MAX_SELECTION
                if self.command != 'POST':
                    data = encoded(library.snapshot())
                    return self.film_response(data, 'application/json', {'X-Authoring-SHA256': library.pin})
            if self.command != 'POST':
                return self.json_response(200, library.listing())
            pins = self.headers.get_all(SELECTION_PIN, [])
            if (len(pins) != int(batch) or self.headers.get_content_type() != 'application/json' or
                    len(self.headers.get_all('Content-Type', [])) != 1 or
                    len(self.headers.get_all('Content-Length', [])) != 1 or 'Transfer-Encoding' in self.headers
                    or INPUT_PIN in self.headers):
                raise FilmProblem('selection')
            length = int(self.headers['Content-Length'])
            if not 0 < length <= limit:
                raise FilmProblem('selection')
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise FilmProblem('selection')
            if batch:
                data, headers = library.deliver(raw, pins[0])
            else:
                request = json_record(raw)
                if isinstance(request, dict) and request.get('action') == 'check':
                    result = library.check(request)
                    return self.json_response(200, dict(result, request_sha256=digest(raw)))
                data, headers = library.deliver(request)
        except FilmProblem as error:
            problem = dict(problem=str(error), integrity='NOT VERIFIED', public_ready=False)
            if batch and hasattr(error, 'film_id'):
                problem['film_id'] = error.film_id
            return self.json_response(422, problem)
        except (ValueError, RecursionError, OverflowError):
            return self.json_response(400, dict(problem='selection', integrity='NOT VERIFIED', public_ready=False))
        headers.update({'X-Film-Request': digest(raw), 'X-Film-SHA256': digest(data)})
        return self.film_response(data, 'application/zip', headers)

    def film_response(self, data, mime, headers):
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != 'HEAD':
            self.copyfile(BytesIO(data), self.wfile)

    def open_animation_review(self):
        from animation_recipe_archive import MAX_BYTES
        if self.path == CURL_REVIEW:
            from curl_review import browser_review as curl_review
            browser_review = partial(curl_review, source_root=ROOT)
        elif self.path == EXERCISE_REVIEWS:
            from exercise_variations import open_package
            browser_review = partial(open_package, variation=self.headers.get('X-Exercise-Variation'))
        else:
            from carry_review import browser_review

        if self.headers.get_content_type() != 'application/zip':
            return self.json_response(415, {'error':'Choose an animation review ZIP.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= MAX_BYTES:
                raise ValueError('Choose a nonempty review ZIP up to 32 MiB.')
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError('The selected ZIP could not be read in full.')
            selection = browser_review(body, self.headers.get('X-Review-SHA256'))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as error:
            return self.json_response(400, {'error':str(error)})
        return self.json_response(200, selection)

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
        if self.server.review is None:
            if path.startswith((EXERCISES, EXERCISE_RUNS, EXERCISE_RESEARCH, EXERCISE_FILMS, EXERCISE_BATCH)) and self.path != path:
                return self.json_response(400, {'error':'Exercise lookups do not accept extra parameters.'})
            if path in (EXERCISE_FILMS, EXERCISE_BATCH):
                return self.exercise_films()
            if path == EXERCISE_RESEARCH:
                from exercise_research import research_index
                from exercise_research_sources import with_sources
                try:
                    research = with_sources(research_index())
                except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
                    return self.json_response(422, {'error':'Could not verify the local research index.'})
                return self.json_response(200, research)
            if path == EXERCISES or path.startswith(EXERCISES + '/'):
                from exercise_variations import catalog, capability, local_sources
                if path == EXERCISES:
                    return self.json_response(200, catalog())
                key = path[len(EXERCISES) + 1:]
                try:
                    row = local_sources(key.removesuffix('/sources')) if key.endswith('/sources') else capability(key)
                except ValueError as error:
                    return self.json_response(404, {'error':str(error)})
                try:
                    return self.json_response(200, row)
                except ConnectionError:
                    # A reload can close the tab's source check while the
                    # parent files are still being read. No job was created.
                    self.log_message('Exercise lookup closed by client')
                    return
            match = re.fullmatch(EXERCISE_RUNS + r'/([a-f0-9]{32})', path)
            if match:
                job = self.server.builds.status(match[1])
                return self.json_response(200, job) if job else self.json_response(404, {'error':'Unknown or expired exercise run.'})
            match = re.fullmatch(ANIMATION_BUILDS + r'/(carry-[a-f0-9]{16})', path)
            if match:
                job = self.server.builds.status(match[1])
                return self.json_response(200, job) if job else self.json_response(404, {'error':'Build request not found.'})
            match = re.fullmatch(ANIMATION_REVIEWS + r'/(carry-[a-z0-9-]{1,64})', path)
            if match:
                from carry_review import open_run
                try:
                    return self.json_response(200, open_run(match[1]))
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
                    return self.json_response(422, {'error':str(error)})
        if path.startswith('/api/'):
            match = re.fullmatch(API + r'/([0-9a-f]{64})', path)
            job = self.server.builds.status(match[1]) if match and self.server.builds else None
            return self.json_response(200, job) if job else self.json_response(404, {'error':'Build request not found.'})
        super().do_GET()

    def timed_zip(self, file, key, camera, prefix):
        """Serve the verified bytes, including earlier revisions at their original URLs."""
        from squat_portable import MAX_BYTES, verify_archive
        try:
            with file.open('rb') as stream:
                data = stream.read(MAX_BYTES + 1)
            manifest, _, checksum = verify_archive(data)
            if (manifest['identity']['build_id'] != key or manifest['presentation']['camera'] != camera
                    or not checksum.startswith(prefix)):
                raise ValueError('The ZIP contains a different timed recipe, camera or revision.')
            # A bare historical URL identifies its own revision. A download from
            # the open viewer also identifies the recording and evidence it used.
            for header, member in [('X-Review-Recording', camera + '.mp4'),
                                   ('X-Review-Validation', 'validation.json'),
                                   ('X-Review-Provenance', 'provenance.json')]:
                expected = self.headers.get(header)
                if expected is not None and manifest['files'][member]['sha256'] != expected:
                    raise ValueError(f'The packaged {member} differs from the open review.')
        except FileNotFoundError:
            self.send_error(404)
            return None
        except (OSError, ValueError) as error:
            self.json_response(422, {'error': f'{error} Build again to restore the {camera} ZIP.'})
            return None
        self.send_response(200)
        self.send_header('Content-Type', 'application/zip')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        return BytesIO(data)

    def portable_member(self, name, data):
        size = len(data)
        start, stop = 0, size
        video = name in ('front.mp4', 'side.mp4')
        # The ZIP has already been verified in memory. Chromium uses a byte
        # range even for its first MP4 request to decide whether it can seek.
        byte_range = None
        if video and self.command == 'GET' and not self.headers.get('If-Range'):
            byte_range = re.fullmatch(r'bytes=([0-9]{0,16})-([0-9]{0,16})', self.headers.get('Range', ''))
        partial = byte_range is not None and any(byte_range.groups())
        if partial:
            first, last = byte_range.groups()
            if first:
                start = int(first)
                if last:
                    stop = min(size, int(last) + 1)
            else:
                start = max(0, size - int(last))
            if start >= stop:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return None
        self.send_response(206 if partial else 200)
        self.send_header('Content-Type', self.guess_type(name))
        self.send_header('Content-Length', str(stop - start))
        self.send_header('Cache-Control', 'no-store')
        if video:
            self.send_header('Accept-Ranges', 'bytes')
        if partial:
            self.send_header('Content-Range', f'bytes {start}-{stop - 1}/{size}')
        self.end_headers()
        return BytesIO(data[start:stop])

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
            return self.portable_member(name, data)
        requested = Path(self.translate_path(self.path))
        file = requested.resolve()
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
        match = TIMED_ZIP.fullmatch(requested.relative_to(ROOT).as_posix())
        if match:
            return self.timed_zip(file, *match.groups())
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404)
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--port', type=int, help='Authoring defaults to 8000. Each ZIP review gets a free local port.')
    packages = parser.add_mutually_exclusive_group()
    packages.add_argument('--review-zip', type=Path, help='Open one downloaded timed squat ZIP for read-only review.')
    packages.add_argument('--curl-review-zip', type=Path, help='Open one sealed curl ZIP for read-only review. Requires --sha256.')
    parser.add_argument('--sha256', help='Match a ZIP fingerprint received separately.')
    parser.add_argument('--film-library', nargs=3, action='append', metavar=('MOVEMENTS', 'RECIPES', 'SHA256'),
                        help='Enable private films with a read-only movement file and pinned recipe catalog.')
    parser.add_argument('--film-run', action='append', default=[], help='Also look in this Studio squat run ID.')
    parser.add_argument('--authoring', nargs=3, action='append', metavar=('WORKOUTS', 'FOLDER', 'SHA256'),
                        help='Connect a pinned authoring catalog to the private film library for batch download.')
    parser.add_argument('--authoring-diagnostic', nargs=3, action='append', default=[],
                        metavar=('VARIATION', 'ZIP', 'SHA256'), help='Recheck a diagnostic included in that catalog.')
    args = parser.parse_args()
    films = authoring = None
    if args.film_library or args.film_run:
        if len(args.film_library or []) != 1 or args.review_zip or args.curl_review_zip:
            parser.error('Use one --film-library in authoring mode only.')
        from consumer_studio import FilmLibrary
        try:
            films = FilmLibrary(*args.film_library[0], runs=args.film_run)
        except ValueError as error:
            parser.error(str(error))
    if args.authoring or args.authoring_diagnostic:
        if not films or len(args.authoring or []) != 1:
            parser.error('Use one --authoring together with --film-library.')
        from consumer_studio_batch import StudioBatch
        try:
            authoring = StudioBatch(films, *args.authoring[0], args.film_run, args.authoring_diagnostic)
        except ValueError as error:
            parser.error(str(error))
    review = None
    route = 'studio/exercise_export.html' if authoring else ''
    if args.review_zip:
        from squat_portable import load_review
        try:
            manifest, review, digest = load_review(args.review_zip, args.sha256)
        except (OSError, ValueError) as error:
            parser.exit(1, f'Cannot open review ZIP: {error}\n')
        review['session.json'] = json.dumps(dict(archive_sha256=digest,
            camera=manifest['presentation']['camera'], expected_hash_matched=bool(args.sha256))).encode()
        route = 'studio/?fixture=portable-review'
    elif args.curl_review_zip:
        from curl_review import load_review
        checksum = (args.sha256 or '').strip().lower()
        if not re.fullmatch(r'[0-9a-f]{64}', checksum):
            parser.error('--curl-review-zip requires the supplied 64-digit --sha256 fingerprint')
        try:
            selection, archive = load_review(args.curl_review_zip, checksum)
        except (OSError, ValueError) as error:
            parser.exit(1, f'Cannot open curl review ZIP: {error}\n')
        review = {'curl.json': json.dumps(selection, allow_nan=False).encode(), 'review.zip': archive}
        route = f'studio/curl_review.html?sha256={checksum}'
    elif args.sha256:
        parser.error('--sha256 requires --review-zip or --curl-review-zip')
    port = args.port if args.port is not None else (0 if review is not None else 8000)
    with ThreadingHTTPServer(('127.0.0.1', port), partial(Studio, directory=ROOT)) as server:
        server.review = review
        server.films = films
        server.authoring = authoring
        server.equipment_lock = Lock()
        server.builds = Builds() if review is None else None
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
