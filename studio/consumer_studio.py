"""Opt-in loopback access to registered private films. No client paths or server writes."""

from contextlib import contextmanager
from pathlib import Path
import re
import shutil
import struct
import subprocess
from threading import Lock
from zipfile import BadZipFile

from animation_recipe import ROOT
from consumer_bundle import MAX_FNS, delivery_files, stored_zip
from consumer_recipes import MAX_CATALOG, MAX_FILMS, read_catalog
from consumer_source import MAX_POSTER, read_limited, verified_inputs
from exercise_variations import SQUAT, SourceProblem, check_local_sources
from fns_crosswalk import crosswalk
from squat_portable import MAX_BYTES, digest, encoded
from squat_timing import build_id, recipe_for


SCHEMA = 'fms-studio-films/1'


class FilmProblem(ValueError):
    """Only fixed problem codes cross the loopback boundary."""


@contextmanager
def checking(code):
    try:
        yield
    except FilmProblem:
        raise
    except SourceProblem as error:
        raise FilmProblem('notices' if error.group == 'notices' else 'motion') from error
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError,
            ImportError, AssertionError, struct.error, RuntimeError, BadZipFile, subprocess.SubprocessError) as error:
        raise FilmProblem(code) from error


def checked_bytes(path, limit, pin, role):
    with checking(role + '-missing'):
        if path.resolve() != path.absolute():
            raise FilmProblem('location')
        if not path.is_file():
            raise FilmProblem(role + '-missing')
        # An empty or oversized existing file also fails the identity check.
        try:
            data = read_limited(path, limit)
        except ValueError as error:
            raise FilmProblem(role + '-changed') from error
    if digest(data) != pin:
        raise FilmProblem(role + '-changed')
    return data


def choice(recipe, pin):
    source = recipe['source']
    return dict(recipes_sha256=pin, film_id=recipe['film_id'], binding=recipe['binding'],
                request=source['request'], camera=source['presentation']['camera'],
                review_sha256=source['review_sha256'], files_sha256={
                    name: source['files_sha256'][name] for name in ('preview.mp4', 'model.glb', 'poster.png')})


class StudioReviews:
    """Resolve producer-owned files for the loopback server and offline batch exporter."""

    def __init__(self, runs=()):
        if (len(runs) > MAX_FILMS or len(set(runs)) != len(runs)
                or any(not re.fullmatch('[0-9a-f]{32}', run) for run in runs)):
            raise ValueError('Supply distinct Studio run IDs.')
        root = ROOT / 'outputs/squat-builds'
        self.roots = [root, *(root / 'runs' / run for run in runs)]

    def locate(self, row):
        """Resolve only producer-owned paths. Never search for a replacement by display name."""
        if row['binding']['variation_id'] != SQUAT:
            raise FilmProblem('recipes')
        source = row['source']
        params = source['request']['parameters']
        camera = source['presentation']['camera']
        key = build_id(recipe_for(params['duration_s'], params['arm_path']))
        if source['build_id'] != key or camera not in ('front', 'side'):
            raise FilmProblem('recipes')
        name = f"air-squat-{camera}-{source['review_sha256'][:16]}.zip"
        with checking('review-missing'):
            paths = [base / key / name for base in self.roots if (base / key / name).is_file()]
            if not paths:
                raise FilmProblem('review-missing')
            if len(paths) != 1:
                raise FilmProblem('ambiguous')
            review = paths[0]
            poster = review.with_name(camera + '-bottom.png')
            if review.resolve() != review or poster.resolve() != poster:
                raise FilmProblem('location')
        return review, poster


class FilmLibrary(StudioReviews):
    def __init__(self, movements, recipes, pin, runs=()):
        super().__init__(runs)
        if not re.fullmatch('[0-9a-f]{64}', pin):
            raise ValueError('Supply one recipe catalog SHA-256.')
        self.movements, self.recipes, self.pin = Path(movements), Path(recipes), pin
        self.lock = Lock()

    def entries(self):
        # Never cache a verdict across opening a film, switching camera or retrying.
        with checking('movements'):
            report = crosswalk(read_limited(self.movements, MAX_FNS))
        with checking('recipes'):
            book = read_catalog(read_limited(self.recipes, MAX_CATALOG), self.pin)
            if any(row['binding'] not in report['pairs'] or row['binding']['variation_id'] != SQUAT
                   for row in book['recipes']):
                raise FilmProblem('recipes')
            return [(choice(row, self.pin), row) for row in book['recipes']]

    def listing(self):
        return dict(schema=SCHEMA, public_ready=False, films=[item for item, _ in self.entries()])

    @contextmanager
    def selected_review(self, request, actions):
        """Resolve a single current selection and keep its bytes within this operation."""
        if (not isinstance(request, dict) or request.keys() != {'action', 'selection', 'include_model'}
                or request['action'] not in actions or type(request['include_model']) is not bool
                or (request['action'] != 'export' and request['include_model'])):
            raise FilmProblem('selection')
        with checking('selection'):
            wanted = encoded(request['selection'])
            matches = [row for item, row in self.entries() if encoded(item) == wanted]
            if len(matches) != 1:
                raise FilmProblem('selection')
            row = matches[0]
        if not self.lock.acquire(blocking=False):
            raise FilmProblem('busy')
        try:
            review, poster = self.locate(row)
            archive = checked_bytes(review, MAX_BYTES, row['source']['review_sha256'], 'review')
            yield row, archive, poster
        finally:
            self.lock.release()

    @staticmethod
    def export_inputs(source, poster):
        still = checked_bytes(poster, MAX_POSTER, source['files_sha256']['poster.png'], 'poster')
        with checking('decoder'):
            if not all(shutil.which(tool) for tool in ('ffprobe', 'ffmpeg')):
                raise FilmProblem('decoder')
        return still

    def check(self, request):
        """A recording can open even when the inputs for making a new download are unavailable."""
        with self.selected_review(request, ('check',)) as (row, _, poster):
            problem = None
            try:
                self.export_inputs(row['source'], poster)
                with checking('verification'):
                    check_local_sources(SQUAT)
            except FilmProblem as error:
                problem = str(error)
            return dict(schema='fms-film-inputs/1', export_problem=problem, public_ready=False)

    def deliver(self, request):
        """Recheck every input. A previous source check is never an authorization."""
        with self.selected_review(request, ('review', 'export')) as (row, archive, poster):
            if request['action'] == 'review':
                # The browser reopens this snapshot through the ordinary Studio receiver.
                return archive, {}
            source = row['source']
            still = self.export_inputs(source, poster)
            with checking('verification'):
                actual, assets, _ = verified_inputs(SQUAT, archive, source['review_sha256'], still)
            with checking('package'):
                files, receipt = delivery_files(row['binding'], actual, assets, request['include_model'], row)
                # A single download keeps the HTML, catalog and unopened inner ZIP together.
                return stored_zip(files), {'X-Film-Catalog': receipt['catalog_sha256'],
                                           'X-Film-Player': receipt['player_sha256'],
                                           'X-Film-Bundle': receipt['film']['bundle']['sha256']}
