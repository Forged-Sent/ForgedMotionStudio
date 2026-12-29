"""Prepare, run and reopen local Studio reviews. No registration or consumer media delivery."""

import argparse
from base64 import b64encode
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import consumer_authoring as author
import consumer_batch as batch
import consumer_bundle as bundle
import consumer_recipes as recipes
from consumer_source import audit_run, read_limited
from consumer_studio import checked_bytes
from exercise_variations import (CARRY, ROOT, SQUAT, capability, check_rebuild_inputs, delivery,
                                 validate_request)
from fns_crosswalk import candidate
from squat_portable import MAX_BYTES, digest, encoded, fields, json_record, require
from squat_timing import build_id, recipe_for


OPTIONS = 'fms-review-options/1'
PLAN = 'fms-review-plan/1'
RECEIPT = 'fms-review-builds/1'
MAX_PLAN = 256 * 1024
MAX_RECEIPT = 2 * 1024 * 1024


def restrictions():
    return dict(development_only=True, public_ready=False, technique_review='pending', review=recipes.human_gates())


def options_for(index):
    """Project the existing no-film catalog. Keep unavailable and unmapped profiles visible."""
    fields(index, schema=author.SCHEMA, recipes_sha256=None, films=[], **restrictions())
    groups = []
    for key, row in sorted(index['variations'].items()):
        profile = row['profile']
        if not profile:
            continue
        fields(profile, variation_id=key, status=row['status'], review=recipes.human_gates(),
               technique_review='pending', public_ready=False)
        bindings = [p for p in index['pairs'] if p['variation_id'] == key]
        fields(profile, bindings=bindings)
        for binding in bindings:
            require(binding == candidate(binding['movementId'], binding['equipment']), 'Unexpected candidate')
        jobs = []
        for setting in row['settings']:
            if not setting['request'] or not bindings:
                continue
            require(callable(READERS.get(key)), 'Missing local review reader for ' + key)
            request = validate_request(setting['request'])
            cap = capability(key)
            fields(request, variation_id=key, parameters=setting['parameters'], equipment=profile['equipment'])
            fields(setting, problem=None)
            fields(profile, requirements=recipes.requirements(key), capability_sha256=cap['capability_sha256'])
            fields(profile['source'], revision_sha256=cap['source_revision_sha256'], rig=cap['rig'])
            fields(profile['rights'], motion_license=cap['motion_license'])
            fields(profile, rights_sha256=digest(encoded(profile['rights'])))
            require(cap['motion_license'] and profile['scope'] != 'NOT VERIFIED'
                    and re.fullmatch('[a-f0-9]{64}', setting['inputs_sha256']), 'Missing checked inputs')
            jobs.append(dict(request=request, inputs_sha256=setting['inputs_sha256'], status=row['status'],
                             requirements=profile['requirements'], rights_sha256=profile['rights_sha256'],
                             source_revision_sha256=cap['source_revision_sha256']))
        groups.append(dict(variation_id=key, name=row['name'], bindings=bindings, status=row['status'],
                           blocker=profile['blocker'], scope=profile['scope'], source=profile.get('source'),
                           rights=profile.get('rights'), requirements=profile.get('requirements'), jobs=jobs,
                           unavailable=[dict(parameters=s['parameters'], reason=s['problem'])
                                        for s in row['settings'] if s['request'] is None]))
    return dict(schema=OPTIONS, authoring_sha256=digest(encoded(index)), movements_sha256=index['movements_sha256'],
                workouts_sha256=index['workouts_sha256'], crosswalk_sha256=index['crosswalk_sha256'],
                summary=index['summary'], groups=groups, **restrictions())


def files_for(options):
    raw = encoded(options)
    require(len(raw) <= author.MAX_INDEX, 'Oversized review options')
    here = Path(__file__).parent
    template = (here / 'consumer_builds.html').read_text(encoding='utf-8')
    script = (here / 'consumer_builds.js').read_text(encoding='utf-8')
    html = template.replace('/*SCRIPT*/', script).replace('/*PIN*/', digest(raw))
    html = html.replace('/*DATA*/', b64encode(raw).decode('ascii'))
    return {'catalog.json': raw, 'index.html': bundle.seal_player(html)}


def jobs_for(raw, pin, options):
    """Accept only a canonical subsequence of current choices. Group by complete Studio request."""
    require(0 < len(raw) <= MAX_PLAN and digest(raw) == pin, 'Plan size or SHA-256 differs')
    plan = json_record(raw)
    rows = plan.get('choices')
    require(isinstance(rows, list) and 0 < len(rows) <= recipes.MAX_FILMS, 'Choose 1 to 100 review settings')
    wanted = {encoded(row) for row in rows}
    choices, jobs = [], {}
    for group in options['groups']:
        for job in group['jobs']:
            for binding in group['bindings']:
                choice = dict(job, binding=binding)
                if encoded(choice) not in wanted:
                    continue
                choices.append(choice)
                key = encoded(job['request'])
                entry = jobs.setdefault(key, dict(job, bindings=[]))
                fields(entry, **job)
                entry['bindings'].append(binding)
    expected = dict(schema=PLAN, options_sha256=digest(encoded(options)), choices=choices, **restrictions())
    require(len(wanted) == len(rows) and encoded(expected) == raw,
            'Plan differs from the exact candidates, checked settings, evidence or review gates')
    return list(jobs.values())


def current(args):
    options = options_for(author.compile_catalog(read_limited(args.movements, bundle.MAX_FNS),
                                                read_limited(args.workouts, bundle.MAX_FNS), None, [])[0])
    folder, pin = args.options
    author.verify(Path(folder), pin, files_for(options))
    path, checksum = args.plan
    jobs = jobs_for(read_limited(Path(path), MAX_PLAN), checksum, options)
    for job in jobs:
        check_rebuild_inputs(job['request'], job['inputs_sha256'])
    return jobs


def generate(job):
    """Run one isolated request through the same queue and completion checks as loopback Studio."""
    from serve import Builds

    worker = Builds()
    with worker.worker:
        queued = worker.start_exercise(job['request'], inputs_sha256=job['inputs_sha256'])
    completed = worker.status(queued['run'])
    require(completed['state'] == 'ready', completed['stage'])
    fields(completed, request=job['request'], inputs_sha256=job['inputs_sha256'], run=queued['run'])
    return completed['review']


def squat_result(job, run):
    params = job['request']['parameters']
    folder = ROOT / 'outputs/squat-builds/runs' / run / build_id(recipe_for(params['duration_s'], params['arm_path']))
    receipt = read_limited(batch.regular_file(folder / 'receipt.json'), 65536)
    audit = audit_run(run, digest(receipt), params['arm_path'], params['duration_s'])
    fields(audit, request=job['request'], inputs_sha256=job['inputs_sha256'], integrity='PASS', public_ready=False)
    cameras = {}
    for camera, measured in audit['cameras'].items():
        files = measured['files_sha256']
        cameras[camera] = dict(archive_sha256=measured['review_sha256'], video_sha256=files['preview.mp4'],
                               poster_sha256=files['poster.png'], model_sha256=files['model.glb'],
                               source_sha256=measured['source_sha256'], timeline_sha256=measured['probe']['decoded']['sha256'],
                               source_registered=measured['registered'])
    hashes = json_record(receipt)['files_sha256']
    return dict(engineering='TECHNICAL_PREVIEW', contact='PASS', receipt_sha256=digest(receipt),
                strict_motion_samples=audit['strict_motion_samples'], cameras=cameras,
                evidence_sha256={name: hashes[name] for name in ('strict-motion.json', 'sole-motion.json')},
                audit_sha256=digest(encoded(audit)))


def carry_result(job, run):
    """Report the registered loaded stride's negative evidence without creating a film source."""
    folder = ROOT / 'outputs/animation-recipes' / ('carry-' + run)
    receipt = read_limited(batch.regular_file(folder / 'review-receipt.json'), 65536)
    result = json_record(receipt)
    view = delivery(run, job['request'], result, inputs_sha256=job['inputs_sha256'])
    members = view['members']
    model = members['glb']['sha256']
    recipe = json_record(checked_bytes(folder / 'recipe.json', MAX_BYTES, members['recipe']['sha256'], 'recipe'))
    fields(recipe['source_rights'], motion_license=capability(CARRY)['motion_license'], status='documented')
    fields(recipe['equipment_contact'], status='BLOCKED', implements=job['request']['equipment'])
    proof = members['evidence']['sha256']
    geom = json_record(checked_bytes(folder / 'geometry.json', MAX_BYTES, proof, 'geometry'))
    case = geom['cases']['carry']
    fields(case, glb_sha256=model, contact_pass=False, samples=201)
    require(len(case['rows']) == case['samples'], 'Incomplete carry stride')
    hands = {}
    for side in ('L', 'R'):
        start = case['contact_at_start'][side]['exact_patches']
        require(start.keys() == set(recipes.PADS), 'Incomplete carry contact evidence')
        missing = [pad for pad in recipes.PADS if not start[pad]['passed']]
        tracked = [r['mounts'][side]['lost_source_faces'] for r in case['rows']]
        require(all(t.keys() == set(start) - set(missing) for t in tracked), 'Incomplete pad tracking')
        hands[side] = dict(missing_at_start=missing, lost_face_samples=sum(any(t.values()) for t in tracked))
    cameras = {camera: dict(archive_sha256=view['archive_sha256'], video_sha256=video['sha256'],
                            poster_sha256=members['poster']['sha256'], model_sha256=model)
               for camera, video in ((view['camera'], members['video']), ('front', view['alternate']['video']))}
    return dict(engineering='BLOCKED', contact='BLOCKED', receipt_sha256=digest(receipt), cameras=cameras,
                motion_sha256=recipe['motion']['source']['sha256'], samples=case['samples'], hands=hands,
                lower_shape_pass=case['lower_shape_pass'], upper_shape_pass=case['upper_shape_pass'],
                evidence_sha256={'geometry.json': proof, 'recipe.json': members['recipe']['sha256']})


READERS = {SQUAT: squat_result, CARRY: carry_result}


def reopen(job, run):
    require(isinstance(run, str) and re.fullmatch('[a-f0-9]{32}', run), 'Invalid Studio run')
    key = job['request']['variation_id']
    measured = READERS[key](job, run)
    require(set(measured['cameras']) == set(capability(key)['cameras']), 'Incomplete camera set')
    return dict(run=run, job=job, measurements=measured, blocker=capability(key)['blocker'],
                consumer_export=False, **restrictions())


def receipt_for(args, jobs, runs):
    require(len(runs) == len(jobs) == len(set(runs)), 'Each job needs a distinct run')
    rows = [reopen(job, run) for job, run in zip(jobs, runs, strict=True)]
    require(current(args) == jobs, 'Inputs changed during review')
    result = dict(schema=RECEIPT, options_sha256=args.options[1], plan_sha256=args.plan[1],
                  reviews=rows, consumer_export=False, **restrictions())
    raw = encoded(result)
    require(len(raw) <= MAX_RECEIPT, 'Oversized review receipt')
    return raw


def build(args, jobs):
    target = bundle.destination(args.out)
    require(target == args.out.absolute() and not target.exists()
            and not target.is_relative_to(Path(args.options[0]).resolve()), 'Choose a fresh review folder')
    target.parent.mkdir(parents=True, exist_ok=True)
    completed = []
    for i, job in enumerate(jobs, 1):
        view = generate(job)
        print(f"Review {i}/{len(jobs)} Â· {view['run']} Â· {view['status']}", file=sys.stderr, flush=True)
        completed.append(view)
    raw = receipt_for(args, jobs, [view['run'] for view in completed])
    for row, view in zip(json_record(raw)['reviews'], completed, strict=True):
        cameras = row['measurements']['cameras']
        for item in (view, view['alternate']):
            fields(cameras[item['camera']], archive_sha256=item['archive_sha256'])
    with TemporaryDirectory(dir=target.parent) as scratch:
        stage = Path(scratch) / 'delivery'
        stage.mkdir()
        batch.write(stage / 'reviews.json', raw)
        stage.rename(target)
    return raw


def verify(args, jobs):
    folder, expected = args.reviews
    root = Path(folder).absolute()
    require(root.resolve() == root, 'Unexpected review directory')
    batch.contents(root, ['reviews.json'])
    raw = read_limited(root / 'reviews.json', MAX_RECEIPT)
    require(digest(raw) == expected, 'Review receipt SHA-256 differs')
    record = json_record(raw)
    fields(record, schema=RECEIPT, options_sha256=args.options[1], plan_sha256=args.plan[1],
           consumer_export=False, **restrictions())
    rows = record['reviews']
    require(isinstance(rows, list) and len(rows) == len(jobs), 'Incomplete review batch')
    for row, job in zip(rows, jobs, strict=True):
        fields(row, job=job, consumer_export=False, **restrictions())
    require(receipt_for(args, jobs, [row['run'] for row in rows]) == raw, 'Reviews differ from reopened runs')
    return raw


def execute(args):
    if args.command == 'prepare':
        index, _ = author.compile_catalog(read_limited(args.movements, bundle.MAX_FNS),
                                          read_limited(args.workouts, bundle.MAX_FNS), None, [])
        options = options_for(index)
        files = files_for(options)
        author.publish(args.out, files)
        return dict(options_sha256=digest(files['catalog.json']), page_sha256=digest(files['index.html']),
                    summary=options['summary'], **restrictions()), 0
    jobs = current(args)
    summary = dict(options_sha256=args.options[1], plan_sha256=args.plan[1], builds=len(jobs),
                   distinct_variations=len({j['request']['variation_id'] for j in jobs}),
                   bindings=sum(len(j['bindings']) for j in jobs), consumer_export=False, **restrictions())
    if args.command == 'check':
        return dict(summary, preflight='PASS', generated=False, jobs=jobs), 0
    raw = build(args, jobs) if args.command == 'build' else verify(args, jobs)
    blocked = sum(row['measurements']['engineering'] == 'BLOCKED' for row in json_record(raw)['reviews'])
    return dict(summary, integrity='PASS', blocked=blocked, reviews_sha256=digest(raw)), 2 if blocked else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'check', 'build', 'verify'):
        sub = commands.add_parser(command, allow_abbrev=False)
        for name in ('movements', 'workouts'):
            sub.add_argument('--' + name, action=bundle.SingleValue, required=True, type=Path)
        if command in ('prepare', 'build'):
            sub.add_argument('--out', action=bundle.SingleValue, required=True, type=Path)
        if command != 'prepare':
            for name in ('options', 'plan', *(['reviews'] if command == 'verify' else [])):
                sub.add_argument('--' + name, action=bundle.SingleValue, required=True, nargs=2,
                                 metavar=('FILE' if name == 'plan' else 'FOLDER', 'SHA256'))
    try:
        report, code = execute(parser.parse_args())
    except (OSError, ImportError, ValueError, TypeError, AttributeError, IndexError, KeyError, RecursionError,
            RuntimeError, OverflowError, AssertionError, BadZipFile, struct.error, subprocess.SubprocessError) as error:
        report = dict(integrity='NOT VERIFIED', public_ready=False, error=str(error))
        code = 1
    print(encoded(report).decode('ascii'))
    return code


if __name__ == '__main__':
    sys.exit(main())
