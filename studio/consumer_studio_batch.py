"""Opt-in Studio transfer of an independently pinned authoring selection."""

from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import consumer_authoring as author
import consumer_batch as batch
import consumer_bundle as bundle
import consumer_library as library
import consumer_recipes as recipes
from consumer_source import read_limited
from consumer_studio import FilmProblem, checking
from squat_portable import MAX_BYTES, digest, encoded, fields, json_record, require


class MissingOriginal(FilmProblem):
    """Identify a film only by its trusted catalog ID. Never send a local filename."""

    def __init__(self, film, code):
        self.film_id = film
        super().__init__(code)


def download(root, result, chosen):
    """Transfer exactly one measured batch. Bind each final read to the in-memory receipt."""
    fields(result, integrity='PASS', development_only=True, public_ready=False, films=len(chosen),
           models=sum(item['include_model'] for item in chosen.values()))
    require(isinstance(result['probe_sha256'], dict) and result['probe_sha256'].keys() == chosen.keys(),
            'Missing media probes')
    if result['parts'] != 1:
        raise FilmProblem('size')

    files = {}

    def add(name, maximum, expected):
        data = read_limited(batch.regular_file(root / name), maximum)
        require(digest(data) == expected, 'Staged batch changed')
        files[name] = data
        return data

    record = json_record(add('batch.json', batch.MAX_BATCH, result['batch_sha256']))
    add('recipes.json', recipes.MAX_CATALOG, result['recipes_sha256'])
    part, = record['parts']
    fields(part, folder='part-001')
    delivered = [{k: film[k] for k in ('film_id', 'include_model')} for film in part['films']]
    wanted = [dict(film_id=fid, include_model=chosen[fid]['include_model']) for fid in sorted(chosen)]
    require(encoded(delivered) == encoded(wanted), 'Batch differs from the requested films or model choices')
    archive = part['archive']['sha256']
    require(re.fullmatch('[a-f0-9]{64}', archive), 'Invalid archive digest')
    catalog = add('part-001/library.json', library.MAX_INDEX, part['library_sha256'])
    page = add('part-001/preview.html', library.MAX_PLAYER, part['player_sha256'])
    name = 'part-001/' + archive + '.zip'
    media = add(name, MAX_BYTES, archive)
    packed = bundle.stored_zip(files)
    if len(packed) > bundle.MAX_DOWNLOAD:
        raise FilmProblem('size')
    with ZipFile(BytesIO(packed)) as zipped:
        spans = bundle.stored_spans(packed, zipped.infolist(), zipped.start_dir)
        require(zipped.namelist() == sorted(files) and all(zipped.read(k) == v for k, v in files.items()),
                'Batch download differs from verified bytes')
    # The offline page already embeds the canonical JSON plan. Point at that exact array in
    # this transfer only. Studio never executes a downloaded page or reads a user ZIP directory.
    index, plans = library.reopen(media, catalog, part['library_sha256'])
    payload = library.player_json(plans).encode('ascii')
    require(page == library.player_html(index, plans) and page.count(payload) == 1, 'Unknown player layout')
    start = spans['part-001/preview.html'] + page.index(payload)
    return packed, {'X-Plan-Start': str(start), 'X-Plan-Bytes': str(len(payload)),
                    'X-Plan-SHA256': digest(payload), 'X-Library-Start': str(spans[name]),
                    'X-Library-Bytes': str(len(media)), 'X-Library-SHA256': archive}


class StudioBatch:
    def __init__(self, films, workouts, folder, pin, runs=(), reviews=()):
        if not re.fullmatch('[0-9a-f]{64}', pin):
            raise ValueError('Supply one authoring catalog SHA-256.')
        self.films, self.workouts = films, Path(workouts)
        self.folder, self.pin = Path(folder).absolute(), pin
        self.runs, self.reviews = runs, reviews

    def snapshot(self):
        """The saved catalog can show original choices during an outage. It cannot issue media."""
        with checking('snapshot'):
            raw = read_limited(batch.regular_file(self.folder / 'catalog.json'), author.MAX_INDEX)
            require(digest(raw) == self.pin, 'Catalog changed')
            index = json_record(raw)
            fields(index, schema=author.SCHEMA, recipes_sha256=self.films.pin, development_only=True,
                   public_ready=False, review=recipes.human_gates(), technique_review='pending')
            author.verify(self.folder, self.pin, author.files_for(index))
            return index

    def current(self, index):
        """Even a change to an unselected input invalidates the original snapshot."""
        with checking('movements'):
            movements = read_limited(self.films.movements, bundle.MAX_FNS)
            require(digest(movements) == index['movements_sha256'], 'Movement file changed')
        with checking('workouts'):
            workouts = read_limited(self.workouts, bundle.MAX_FNS)
            require(digest(workouts) == index['workouts_sha256'], 'Plan changed')
        with checking('recipes'):
            raw = read_limited(self.films.recipes, recipes.MAX_CATALOG)
            recipes.read_catalog(raw, self.films.pin)
        with checking('inputs'):
            live, book = author.compile_catalog(movements, workouts, (raw, self.films.pin), self.runs, self.reviews)
            expected = {row['film_id']: row['problem'] for row in index['films']}
            for row in live['films']:
                fid, issue = row['film_id'], row['problem']
                if fid in expected and issue and issue != expected[fid]:
                    raise MissingOriginal(fid, issue)
            require(encoded(live) == encoded(index), 'Installed inputs changed')
            return book

    def deliver(self, raw, expected):
        if not 0 < len(raw) <= author.MAX_SELECTION or digest(raw) != expected:
            raise FilmProblem('selection')
        if not self.films.lock.acquire(blocking=False):
            raise FilmProblem('busy')
        try:
            index = self.snapshot()
            with checking('selection'):
                chosen = author.selection(raw, expected, index)
            book = self.current(index)
            with checking('package'):
                # The client never chooses a path. No published folder or cached success survives a request.
                work = bundle.ROOT / 'work'
                require(work.resolve() == work, 'Expected local work directory')
                work.mkdir(exist_ok=True)
                with TemporaryDirectory(dir=work, prefix='studio-batch-') as scratch:
                    root = Path(scratch) / 'batch'
                    result = author.export_selection(book, chosen, self.films.movements, self.workouts, self.runs, root)
                    data, headers = download(root, result, chosen)
                # A registration, original or diagnostic may disappear during a long decode.
                self.current(self.snapshot())
            headers.update({'X-Batch-SHA256': result['batch_sha256'], 'X-Authoring-SHA256': self.pin,
                            'X-Batch-Films': str(result['films']), 'X-Batch-Models': str(result['models'])})
            return data, headers
        finally:
            self.films.lock.release()
