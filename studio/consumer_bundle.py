"""Build and reopen a private FMS video bundle for an exact FNS workout key."""

import argparse
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

from animation_recipe import ROOT
from consumer_decode import registered_timeline
import consumer_recipes as recipes
from consumer_source import MAX_POSTER, audit_run, measure_film, read_limited, verified_inputs
from fns_crosswalk import MOVEMENTS_SHA256, crosswalk, select_preview
from squat_portable import MAX_BYTES, NOTICES, digest, encoded, json_record, require


BUNDLE = 'fms-consumer-bundle/1'
CATALOG = 'fms-consumer-catalog/1'
MAX_JSON = 64 * 1024
MAX_INSPECTION = 80 * 1024  # Local companion with frame hashes, never a ZIP member.
MAX_FNS = 1024 * 1024
MAX_DOWNLOAD = 33 * 1024 * 1024  # Same whole-download limit as exercise_films.js.
REGULAR_FILE = 0o100644 << 16
# These are the entire allowed path vocabulary, including case. Keep original
# notice paths so the attribution's relative references still work.
ROLES = {
    'preview.mp4': ('video', 'video/mp4'),
    'poster.png': ('poster', 'image/png'),
    'model.glb': ('model', 'model/gltf-binary'),
    **{name: ('attribution' if name == 'ATTRIBUTION.md' else 'license',
              'text/markdown' if name.endswith('.md') else 'text/plain') for name in sorted(NOTICES)},
}
LAYOUTS = (set(ROLES), set(ROLES) - {'model.glb'})


def stored_zip(files):
    """Same deterministic stored layout as Studio, without importing Blender's scientific stack."""
    stream = BytesIO()
    with ZipFile(stream, 'w', allowZip64=False) as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = REGULAR_FILE
            archive.writestr(info, data)
    return stream.getvalue()


def file_record(path, role, mime, data):
    return dict(path=path, role=role, mime=mime, bytes=len(data), sha256=digest(data))


def manifest_for(binding, source, assets):
    """Reconstruct the whole manifest on both paths. Never inherit an input readiness flag."""
    recipe = recipes.recipe_for(binding, source)
    require(set(assets) in LAYOUTS, 'Missing or unexpected consumer asset')
    records = []
    for path, (role, mime) in ROLES.items():
        if path in assets:
            record = file_record(path, role, mime, assets[path])
            require(record['bytes'] > 0 and record['sha256'] == source['files_sha256'][path],
                    'Content differs from verified source for ' + path)
            records.append(record)
    return dict(schema=BUNDLE, film_id=recipe['film_id'], source_sha256=recipe['source_sha256'], source=source,
                movements_sha256=MOVEMENTS_SHA256, binding=binding, status=recipe['status'],
                development_only=True, public_ready=False, files=records, review=recipe['review'])


def catalog_for(manifest, data):
    bundle = file_record(digest(data) + '.zip', 'bundle', 'application/zip', data)
    film = dict(film_id=manifest['film_id'], binding=manifest['binding'], status=manifest['status'],
                request=manifest['source']['request'], presentation=manifest['source']['presentation'],
                manifest_sha256=digest(encoded(manifest)), bundle=bundle, public_ready=False)
    return dict(schema=CATALOG, movements_sha256=MOVEMENTS_SHA256, films=[film],
                development_only=True, public_ready=False)


def package(binding, source, assets, include_model):
    payload = {k: v for k, v in assets.items() if include_model or k != 'model.glb'}
    require(('model.glb' in payload) == include_model, 'Requested model is missing')
    manifest = manifest_for(binding, source, payload)
    data = stored_zip({**payload, 'manifest.json': encoded(manifest)})
    require(len(data) <= MAX_BYTES, 'Oversized consumer bundle')
    return data, encoded(catalog_for(manifest, data))


def stored_spans(data, entries, directory):
    """Preflight the entire fixed v1 layout before asking ZipFile to read even one payload."""
    cursor = 0
    central = directory
    spans = {}
    for entry in sorted(entries, key=lambda item: item.filename):
        name = entry.filename.encode('ascii')  # Already in the closed path vocabulary.
        # Stored ZIP version 2.0, no flags, midnight on 1 January 1980 (DOS date 33).
        # Compare both sizes and the CRC across the two headers. ZipFile.read
        # uses central sizes and can otherwise ignore a contradictory local size.
        header = struct.pack('<4s5H3I2H', b'PK\x03\x04', 20, 0, ZIP_STORED, 0, 33, entry.CRC,
                             entry.file_size, entry.file_size, len(name), 0)
        require(entry.header_offset == cursor and data.startswith(header + name, cursor),
                'Noncanonical stored member header')
        # The directory repeats the local fields from version-needed through
        # extra length. Require Unix ZIP 2.0, no comment, disk or internal
        # attributes, and exactly this regular file, offset and lexical order.
        record = (struct.pack('<4sH', b'PK\x01\x02', 0x0314) + header[4:]
                  + struct.pack('<3H2I', 0, 0, 0, REGULAR_FILE, cursor) + name)
        require(data.startswith(record, central), 'Noncanonical ZIP directory member')
        central += len(record)
        start = cursor + len(header) + len(name)
        cursor = start + entry.file_size
        require(cursor <= directory, 'Stored member overlaps ZIP directory')
        spans[entry.filename] = start
    require(cursor == directory and central == len(data) - 22, 'Gap in stored ZIP')
    return spans


def read_members(data, *, download=False):
    """Bound the central directory before constructing ZipInfo objects. Never extract."""
    limit = MAX_DOWNLOAD if download else MAX_BYTES
    counts = (3,) if download else (len(ROLES), len(ROLES) + 1)
    require(22 <= len(data) <= limit and data[-22:-18] == b'PK\x05\x06', 'Invalid size or ZIP footer')
    disk, start, count, total, size, offset, comment = struct.unpack_from('<4H2IH', data, len(data) - 18)
    # A ZIP64 locator immediately before the end record can override the
    # ordinary counts and directory bounds inside ZipFile. V1 never uses it.
    require(data[-42:-38] != b'PK\x06\x07' and disk == start == comment == 0
            and count == total and count in counts and size <= 4096
            and offset + size == len(data) - 22, 'Unsupported ZIP directory or duplicate members')
    with ZipFile(BytesIO(data)) as archive:
        entries = archive.infolist()
        names = {e.filename for e in entries}
        require(len(names) == len(entries) == count, 'Duplicate ZIP members')
        if download:
            limits = {'catalog.json': MAX_JSON, 'preview.html': MAX_JSON}
            other = names - limits.keys()
            require(len(other) == 1 and re.fullmatch(r'[0-9a-f]{64}\.zip', next(iter(other))),
                    'Missing or unexpected Studio download path')
        else:
            require('manifest.json' in names and names - {'manifest.json'} in LAYOUTS,
                    'Missing or unexpected ZIP path')
            limits = {'manifest.json': MAX_JSON, 'poster.png': MAX_POSTER}
        require(all(e.orig_filename == e.filename and e.compress_type == ZIP_STORED
                    and 0 < e.compress_size == e.file_size <= limits.get(e.filename, MAX_BYTES) and not e.flag_bits
                    and not e.extra and not e.comment for e in entries)
                and sum(e.file_size for e in entries) <= limit, 'Invalid stored payload')
        spans = stored_spans(data, entries, offset)
        files = {e.filename: archive.read(e) for e in entries}
        # Canonical byte equality rules out differences between central and local
        # headers, special files, gaps, prefix data, and ambiguous member spans.
        require(stored_zip(files) == data, 'Noncanonical ZIP structure')
        for name, start in spans.items():
            require(data[start:start + len(files[name])] == files[name], 'Invalid stored member span')
        return files, spans


def reopen(data, catalog, expected_catalog_sha256, movement_id, equipment):
    """Reopen offline using the trusted catalog digest and the caller's actual workout key."""
    require(0 < len(catalog) <= MAX_JSON and digest(catalog) == expected_catalog_sha256,
            'Consumer catalog fingerprint differs')
    require(0 < len(data) <= MAX_BYTES, 'Empty or oversized consumer bundle')
    binding = select_preview(movement_id, equipment)
    try:
        index = json_record(catalog)
        film, = index['films']
        require(index['schema'] == CATALOG and film['binding'] == binding, 'Wrong catalog or workout key')
        require(film['bundle']['sha256'] == digest(data), 'Bundle differs from trusted catalog')
        assets, spans = read_members(data)
        raw = assets.pop('manifest.json')
        stored = json_record(raw)
        require(stored['schema'] == BUNDLE, 'Unsupported consumer bundle schema')
        manifest = manifest_for(binding, stored['source'], assets)
        require(encoded(manifest) == raw, 'Consumer manifest differs from verified inputs')
        require(encoded(catalog_for(manifest, data)) == catalog, 'Catalog differs from verified bundle')
        # The offline page receives trusted byte ranges, never a ZIP-selected script,
        # URL, file path or verdict. A separate browser digest covers the entire ZIP.
        records = [file_record('manifest.json', 'manifest', 'application/json', raw), *manifest['files']]
        plan = dict(film=film, blocker=manifest['source']['blocker'], review=manifest['review'],
                    members=[dict(start=spans[r['path']], **r) for r in records])
        return manifest, plan
    except (BadZipFile, KeyError, TypeError, IndexError, AttributeError, OverflowError, struct.error,
            RecursionError, NotImplementedError) as error:
        raise ValueError('Invalid consumer catalog or archive') from error


def player_html(plan, *, preview=None, inspection=None):
    """Inline the same frame transport used by Exercise Studio for a file://-only page."""
    here = Path(__file__).parent
    template = (here / 'consumer_player.html').read_text(encoding='utf-8')
    transport = (here / 'exercise_recording.js').read_text(encoding='utf-8')
    media = (here / 'consumer_media.js').read_text(encoding='utf-8')
    clock = (here / 'consumer_clock.js').read_text(encoding='utf-8')
    module = archive = controls = ''
    factory = 'filmClock'
    if inspection is not None:
        require(preview is None, 'Inspection requires the original ZIP')
        video, = [m['sha256'] for m in plan['members'] if m['role'] == 'video']
        pin = registered_timeline(video)
        table = inspection['timeline']
        require(inspection['registered'] is True and table['video_sha256'] == video
                and digest(encoded(table)) == inspection['sha256'] == pin, 'Wrong inspection timeline')
        plan = dict(plan, timeline=table, timeline_sha256=pin)
        controls = (here / 'consumer_inspection.html').read_text(encoding='utf-8')
        module = '\n'.join((here / name).read_text(encoding='utf-8')
                           for name in ('consumer_pixels.mjs', 'consumer_inspection.mjs'))
        factory = 'inspectionClock'
    if preview is not None:
        selection, data = preview
        require(digest(data) == plan['film']['bundle']['sha256'], 'Preview archive differs')
        plan = dict(plan, workout=selection)
        module = (here / 'consumer_preview.js').read_text(encoding='utf-8')
        archive = '<script type="application/octet-stream" id="archive">' + b64encode(data).decode('ascii') + '</script>'
    # No HTML or JS from the opened file. Prevent a literal closing script tag
    # even if a future trusted label contains one.
    payload = encoded(plan).decode('ascii').replace('<', r'\u003c')
    html = (template.replace('/* CLOCK_FACTORY */', factory)
            .replace('<!-- INSPECTION_CONTROLS -->', controls)
            .replace('/* STUDIO_TRANSPORT */', transport)
            .replace('/* CONSUMER_MEDIA */', media).replace('/* CONSUMER_CLOCK */', clock)
            .replace('/* PREVIEW_READER */', module).replace('<!-- PREVIEW_ARCHIVE -->', archive)
            .replace('/* VERIFIED_PLAN */null', payload))
    return seal_player(html)


def seal_player(html):
    # Pin the executable module (including the plan) independently of the inert
    # ZIP. This guards against edits under the original policy. The external
    # page check is still necessary because the policy is part of the file.
    for tag, opening in [('script', '<script type="module">'), ('style', '<style>')]:
        require(html.count(opening) == 1, 'Unexpected player template')
        block = html.split(opening, 1)[1].split('</' + tag + '>', 1)[0]
        fingerprint = b64encode(bytes.fromhex(digest(block.encode()))).decode('ascii')
        html = html.replace(tag + "-src 'unsafe-inline'", tag + "-src 'sha256-" + fingerprint + "'")
    return html.encode()


def verify_player(plan, html):
    require(player_html(plan) == html, 'Player differs from trusted Studio code and verified film')
    return digest(html)


def inspect_player(plan, proof, path, *, write=False):
    """Only a fresh probe of the verified ZIP can supply the companion's expected pixels."""
    require(isinstance(proof, dict) and isinstance(proof.get('decoded'), dict),
            'Missing decoded frame evidence')
    page = player_html(plan, inspection=proof['decoded'])
    require(len(page) <= MAX_INSPECTION, 'Inspection page too large')
    if write:
        path = destination(path)
        require(path.suffix == '.html', 'Choose a new HTML file')
        with path.open('xb') as stream:
            stream.write(page)
    require(read_limited(path, MAX_INSPECTION) == page, 'Inspection page differs from verified film and probe')
    return digest(page)


def probe_members(data, plan):
    """Recheck the two verified slices the offline page will actually play."""
    media = {r['role']: data[r['start']:r['start'] + r['bytes']] for r in plan['members']
             if r['role'] in ('video', 'poster')}
    return measure_film(plan['film']['presentation'], media['video'], media['poster'])


def destination(path):
    target = path.resolve()
    require(any(target.is_relative_to(ROOT / folder) for folder in ('work', 'outputs')),
            'Choose a fresh destination inside work/ or outputs/')
    return target


def selection(args):
    if args.selection is None:
        return None
    path, expected, film_id = args.selection
    raw = read_limited(Path(path), recipes.MAX_CATALOG)
    return recipes.select_recipe(raw, expected, film_id, args.movement_id, args.equipment)


def match_selection(selected, manifest):
    if selected is not None:
        require(encoded(selected) == encoded(recipes.recipe_for(manifest['binding'], manifest['source'])),
                'Verified film differs from the selected recipe')


def delivery_files(binding, source, assets, include_model, selected):
    """One in-memory delivery for the CLI and Studio. Reopen before exposing any file."""
    data, catalog = package(binding, source, assets, include_model)
    expected = digest(catalog)
    manifest, plan = reopen(data, catalog, expected, binding['movementId'], binding['equipment'])
    match_selection(selected, manifest)
    bundle_name = plan['film']['bundle']['path']
    outputs = {bundle_name: data, 'catalog.json': catalog, 'preview.html': player_html(plan)}
    receipt = dict(integrity='PASS', catalog_sha256=expected, player_sha256=digest(outputs['preview.html']),
                   film=plan['film'], review=manifest['review'], public_ready=False)
    return outputs, receipt


def receive_download(data, expected, movement_id, equipment, *, selected=None, probe=False):
    """Verify an unopened Studio download against an independent whole-file pin."""
    require(0 < len(data) <= MAX_DOWNLOAD and digest(data) == expected, 'Studio download size or SHA-256 differs')
    select_preview(movement_id, equipment)
    try:
        files, _ = read_members(data, download=True)
    except (BadZipFile, NotImplementedError, OverflowError, struct.error) as error:
        raise ValueError('Invalid Studio download') from error
    catalog = files.pop('catalog.json')
    supplied_page = files.pop('preview.html')
    (name, media), = files.items()
    require(name == digest(media) + '.zip', 'Studio media ZIP name differs from its content')
    # The external download pin covers this exact catalog. No path, script
    # or claimed verdict in the download selects a local file or tool.
    pin = digest(catalog)
    manifest, plan = reopen(media, catalog, pin, movement_id, equipment)
    match_selection(selected, manifest)
    page = player_html(plan)
    require(supplied_page == page, 'Player differs from trusted Studio code and verified film')
    source = manifest['source']
    proof = probe_members(media, plan) if probe else None
    receipt = dict(schema='fms-consumer-receipt/1', integrity='PASS', download_sha256=expected,
                   catalog_sha256=pin, player_sha256=digest(page), film=plan['film'],
                   source_sha256=manifest['source_sha256'], review_sha256=source['review_sha256'],
                   motion_sha256=source['motion']['sha256'], rights_sha256=digest(encoded(source['rights'])),
                   timeline_sha256=registered_timeline(source['files_sha256']['preview.mp4']),
                   files=manifest['files'], probe=proof, review=manifest['review'],
                   technique_review='pending', development_only=True, public_ready=False)
    return {plan['film']['bundle']['path']: media, 'catalog.json': catalog, 'preview.html': page}, receipt


def publish_delivery(path, outputs):
    """Expose all three verified files together, even when a write or readback fails."""
    target = destination(path)
    require(not path.is_symlink() and not target.exists(), 'Choose a fresh delivery directory')
    media, = outputs.keys() - {'catalog.json', 'preview.html'}
    require(len(outputs) == 3 and media == digest(outputs[media]) + '.zip', 'Invalid delivery names')
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temporary:
        folder = Path(temporary) / 'film'
        folder.mkdir()
        for name, content in outputs.items():
            with (folder / name).open('xb') as stream:
                stream.write(content)
        require({p.name for p in folder.iterdir()} == outputs.keys(), 'Unexpected delivery contents')
        for name, content in outputs.items():
            member = folder / name
            require(member.resolve() == member and member.is_file()
                    and read_limited(member, len(content)) == content, 'Export readback differs')
        require(not target.exists(), 'Delivery destination already exists')
        folder.rename(target)


def export(args):
    report = crosswalk(read_limited(args.movements, MAX_FNS))
    binding = select_preview(args.movement_id, args.equipment)
    require(binding in report['pairs'], 'Missing candidate in FNS source')
    selected = selection(args)
    expected_review = selected['source']['review_sha256'] if selected else args.review_sha256
    source, assets, proof = verified_inputs(binding['variation_id'], read_limited(args.review, MAX_BYTES),
                                            expected_review, read_limited(args.poster, MAX_POSTER))
    outputs, receipt = delivery_files(binding, source, assets, args.include_model, selected)
    publish_delivery(args.out, outputs)
    return dict(**receipt, probe=proof)


def write_report(path, report):
    raw = encoded(report)
    target = destination(path)
    with target.open('xb') as stream:
        stream.write(raw)
    require(target.read_bytes() == raw, 'Report readback differs')
    return digest(raw)


class SingleValue(argparse.Action):
    """Do not silently discard the first setup, identity, digest or destination."""
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not self.default:
            raise ValueError('Repeated option ' + option_string)
        setattr(namespace, self.dest, True if self.nargs == 0 else values)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    listing = commands.add_parser('list', allow_abbrev=False, help='Audit the read-only FNS catalog')
    inventory = commands.add_parser('inventory', allow_abbrev=False, help='Inspect source, rights and contact requirements')
    inventory.add_argument('--diagnostic', action='append', default=[], nargs=3,
                           metavar=('VARIATION', 'ZIP', 'SHA256'), help='Attach a checked carry or curl review')
    coverage = commands.add_parser('coverage', allow_abbrev=False, help='Measure private film coverage of the FNS plan')
    coverage.add_argument('--workouts', action=SingleValue, type=Path, required=True)
    coverage.add_argument('--recipes', action=SingleValue, nargs=2, required=True, metavar=('RECIPES', 'SHA256'))
    compile_films = commands.add_parser('recipes', allow_abbrev=False, help='Check a batch and export a recipe catalog')
    compile_films.add_argument('--film', nargs=6, action='append', required=True,
                               metavar=('MOVEMENT', 'SETUP', 'VARIATION', 'REVIEW', 'SHA256', 'POSTER'))
    audit = commands.add_parser('audit-run', allow_abbrev=False, help='Measure a Studio squat run without granting export')
    audit.add_argument('--run', action=SingleValue, required=True)
    audit.add_argument('--receipt-sha256', action=SingleValue, required=True)
    audit.add_argument('--arm-path', action=SingleValue, required=True)
    audit.add_argument('--seconds', action=SingleValue, type=int, required=True)
    pack = commands.add_parser('pack', allow_abbrev=False, help='Export a verified Studio camera and its matching still')
    verify = commands.add_parser('verify', allow_abbrev=False, help='Reopen without access to Studio builds or FNS')
    receive = commands.add_parser('receive', allow_abbrev=False, help='Check an unopened Studio film download offline')
    receive.add_argument('download', type=Path)
    receive.add_argument('--download-sha256', action=SingleValue, required=True, help='Independently trusted whole ZIP SHA-256')
    receive.add_argument('--out', action=SingleValue, type=Path, help='Write the verified film to a new directory')
    for sub in (listing, inventory, coverage, compile_films, pack):
        sub.add_argument('--movements', action=SingleValue, type=Path, required=True)
        sub.add_argument('--out', action=SingleValue, type=Path, required=sub in (pack, compile_films))
    for sub in (pack, verify, receive):
        sub.add_argument('--movement-id', action=SingleValue, required=True)
        sub.add_argument('--equipment', action=SingleValue, required=True)
    pack.add_argument('--review', action=SingleValue, type=Path, required=True)
    study = pack.add_mutually_exclusive_group(required=True)
    study.add_argument('--review-sha256', action=SingleValue)
    for sub in (study, verify, receive):
        sub.add_argument('--selection', action=SingleValue, nargs=3, metavar=('RECIPES', 'SHA256', 'FILM_ID'),
                         help='Require an exact film from a separately trusted recipe catalog')
    pack.add_argument('--poster', action=SingleValue, type=Path, required=True)
    pack.add_argument('--include-model', action=SingleValue, nargs=0, default=False)
    verify.add_argument('zip', type=Path)
    verify.add_argument('--catalog', action=SingleValue, type=Path, required=True)
    verify.add_argument('--catalog-sha256', action=SingleValue, required=True)
    for sub in (verify, receive):
        sub.add_argument('--probe', action=SingleValue, nargs=0, default=False,
                         help='Decode and measure the verified video and poster again')
    page = verify.add_mutually_exclusive_group()
    page.add_argument('--player', action=SingleValue, type=Path, help='Check the page against this reader before opening it')
    page.add_argument('--write-player', action=SingleValue, type=Path, help='Create a fresh offline page from this reader')
    page.add_argument('--inspection', action=SingleValue, type=Path,
                      help='Reprobe the ZIP and verify a separate offline frame inspection page')
    page.add_argument('--write-inspection', action=SingleValue, type=Path,
                      help='Reprobe the ZIP and create a new offline frame inspection page')
    try:
        args = parser.parse_args()
        if args.command in ('list', 'inventory', 'coverage', 'recipes'):
            result = crosswalk(read_limited(args.movements, MAX_FNS))
            if args.command == 'inventory':
                from consumer_inventory import inventory_for
                result = inventory_for(result, args.diagnostic)
            elif args.command == 'coverage':
                from consumer_inventory import coverage_for
                path, expected = args.recipes
                result = coverage_for(result, read_limited(args.workouts, MAX_FNS),
                                      read_limited(Path(path), recipes.MAX_CATALOG), expected)
            elif args.command == 'recipes':
                result = recipes.compile_catalog(result, args.film)
            if args.out:
                checksum = write_report(args.out, result)
                if args.command == 'recipes':
                    result = dict(recipes_sha256=checksum, distinct_variations=result['distinct_variations'],
                                  films=[dict(film_id=r['film_id'], binding=r['binding'],
                                              presentation=r['source']['presentation'],
                                              request=r['source']['request']) for r in result['recipes']],
                                  public_ready=False)
                elif args.command in ('inventory', 'coverage'):
                    result = dict(result['summary'], **{args.command + '_sha256': checksum}, public_ready=False)
                else:
                    result = dict(result['summary'], crosswalk_sha256=checksum)
        elif args.command == 'audit-run':
            result = audit_run(args.run, args.receipt_sha256, args.arm_path, args.seconds)
        elif args.command == 'pack':
            result = export(args)
        elif args.command == 'receive':
            selected = selection(args)
            outputs, result = receive_download(read_limited(args.download, MAX_DOWNLOAD), args.download_sha256,
                                               args.movement_id, args.equipment, selected=selected, probe=args.probe)
            if args.out:
                publish_delivery(args.out, outputs)
        else:
            selected = selection(args)
            data = read_limited(args.zip, MAX_BYTES)
            manifest, plan = reopen(data, read_limited(args.catalog, MAX_JSON),
                                    args.catalog_sha256, args.movement_id, args.equipment)
            match_selection(selected, manifest)
            inspection = args.inspection or args.write_inspection
            proof = probe_members(data, plan) if args.probe or inspection else None
            player = args.player
            if args.write_player:
                player = destination(args.write_player)
                require(player.suffix == '.html', 'Choose a new HTML file')
                with player.open('xb') as stream:
                    stream.write(player_html(plan))
            result = dict(integrity='PASS', probe=proof, film=plan['film'], review=manifest['review'], public_ready=False,
                          player_sha256=verify_player(plan, read_limited(player, MAX_JSON)) if player else None)
            if inspection:
                result['inspection_sha256'] = inspect_player(plan, proof, inspection,
                                                             write=args.write_inspection is not None)
        if args.command in ('pack', 'verify', 'receive') and args.selection:
            # Receipts identify the chosen catalog. The film and ZIP remain
            # portable across catalogs containing the same verified recipe.
            result['recipes_sha256'] = args.selection[1]
        print(encoded(result).decode('ascii'))
    except (ValueError, OSError, TypeError, KeyError, IndexError, OverflowError, AttributeError,
            RecursionError, RuntimeError, ImportError, struct.error, subprocess.SubprocessError, BadZipFile) as error:
        if isinstance(error, FileExistsError):
            reason = 'Destination already exists. Choose a new path.'
        elif isinstance(error, ImportError):
            reason = 'Run audit requires the local Studio builder dependencies. Use the regular Studio Python.'
        elif isinstance(error, OSError):
            reason = 'Cannot access the selected file, destination or local tool.'
        elif isinstance(error, ValueError):
            reason = str(error)
        else:
            reason = 'Invalid input or incomplete media verification.'
        print(encoded(dict(integrity='NOT VERIFIED', public_ready=False, error=reason)).decode('ascii'))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
