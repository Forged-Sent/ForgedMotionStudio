"""Exact, development-only film selection. Recipe files carry no local input paths or executable actions."""

from pathlib import Path
import re

from consumer_decode import registered_timeline
from consumer_source import (ADAPTERS, MAX_POSTER, PATCHES, PLANTED, STUDIES, read_limited,
                             validate_source, verified_inputs)
from exercise_variations import CARRY, CURL, HIGH_BAR, SQUAT, capability
from fns_crosswalk import MOVEMENTS_SHA256, SCHEMA as CROSSWALK, select_preview
from squat_portable import (MAX_BYTES, NOTICES, RECORDING_SCHEMA, digest, encoded, fields,
                            json_record, require)


RECIPE = 'fms-consumer-recipe/1'
CATALOG = 'fms-consumer-recipes/1'
MAX_CATALOG = 2 * 1024 * 1024
MAX_FILMS = 100

# Requirements, never a claim of observed contact. The clip diagnostics use
# their own checked motion_clips policies and have no Studio generation path.
PADS = ('palm', 'thumb', 'index', 'middle', 'ring', 'little')
POLICIES = {
    SQUAT: ('squat', {}, PLANTED, PATCHES),
    CARRY: ('carry', {'dumbbell': 2}, 'alternating-stance-bilateral-neutral',
            ('sole.L', 'sole.R', *(pad + '.' + side for side in ('L', 'R') for pad in PADS))),
    CURL: ('biceps-curl', {'dumbbell': 1}, 'right-supinated-shaft',
           tuple(pad + '.R' for pad in PADS)),
    HIGH_BAR: ('squat', {'barbell': 1}, 'upper-back-bilateral-bar',
               ('sole.L', 'sole.R', 'upper-back', 'hand.L', 'hand.R')),
}


def requirements(variation):
    require(variation in POLICIES, 'Missing family contact policy')
    family, implements, profile, surfaces = POLICIES[variation]
    fields(capability(variation), family=family, equipment=implements)
    return dict(family=family, equipment=dict(implements), contact_profile=profile,
                required_surfaces=list(surfaces))


def human_gates():
    return dict(movement_approved=False, appearance_approved=False, anatomy_approved=False,
                safety_approved=False, redistribution_approved=False, artwork_approved=False)


def planted_evidence(source):
    """The registered projection pins the complete measured sole report checked by squat_source."""
    evidence = source['evidence']
    fields(evidence, samples=60 * source['presentation']['duration_s'] + 1, recording=RECORDING_SCHEMA)
    require({'sole-motion.json', 'strict-motion.json'} <= evidence['sha256'].keys(),
            'Missing planted-foot or strict motion evidence')


# Defining requirements does not implement their verifier. Additional policies
# must register their own exact surface set and measured evidence check.
CONTACT_CHECKS = {PLANTED: (PATCHES, planted_evidence)}


def export_policy(variation):
    require(callable(ADAPTERS.get(variation)), 'Missing verified source adapter')
    policy = requirements(variation)
    surfaces, check = CONTACT_CHECKS.get(policy['contact_profile'], ((), None))
    require(callable(check) and list(surfaces) == policy['required_surfaces'],
            'No evidence verifier for these exact contact surfaces')
    return policy, check


def recipe_for(binding, source):
    """Reconstruct every decision from the installed policy and the registered projection."""
    require(binding == select_preview(binding['movementId'], binding['equipment']), 'Wrong FNS mapping')
    variation = binding['variation_id']
    validate_source(source, variation)
    policy, check = export_policy(variation)
    current = capability(variation)
    fields(source, schema='fms-consumer-source/1')
    fields(source['request'], equipment=policy['equipment'])
    fields(source['evidence'], contact_profile=policy['contact_profile'])
    rights = source['rights']
    require(current['motion_license'] and rights['motion_license'] == current['motion_license']
            and source['motion']['license'] == current['motion_license']
            and rights['notices_sha256'].keys() == NOTICES and all(
                source['files_sha256'][name] == rights['notices_sha256'][name] for name in NOTICES),
            'Missing or inconsistent motion rights or notices')
    require(source['files_sha256'].keys() == NOTICES | {'preview.mp4', 'poster.png', 'model.glb'}
            and all(isinstance(h, str) and re.fullmatch('[0-9a-f]{64}', h) for h in (
                source['motion']['sha256'], *source['evidence']['sha256'].values(),
                *source['files_sha256'].values())), 'Missing motion, report or media identity')
    registered_timeline(source['files_sha256']['preview.mp4'])
    view = source['presentation']
    require(view['camera'] in current['cameras'] and view['fps'] == current['fps']
            and view['duration_s'] == source['request']['parameters']['duration_s']
            and view['frames'] == view['duration_s'] * view['fps'], 'Wrong camera or film clock')
    check(source)
    fingerprint = digest(encoded(source))
    film_id = digest(encoded([MOVEMENTS_SHA256, binding, fingerprint]))
    return dict(schema=RECIPE, film_id=film_id, binding=binding, requirements=policy,
                source=source, source_sha256=fingerprint, rights_sha256=digest(encoded(rights)),
                review=dict(**human_gates(), **source['approval']), technique_review='pending', status='TECHNICAL_PREVIEW',
                development_only=True, public_ready=False)


def catalog_for(recipes):
    require(0 < len(recipes) <= MAX_FILMS, 'Expected 1 to 100 films')
    rows = sorted(recipes, key=lambda r: r['film_id'])
    require(len({r['film_id'] for r in rows}) == len(rows), 'Duplicate film in recipe catalog')
    return dict(schema=CATALOG, movements_sha256=MOVEMENTS_SHA256, recipes=rows,
                distinct_variations=len({r['binding']['variation_id'] for r in rows}),
                development_only=True, public_ready=False)


def read_catalog(raw, expected):
    """Check all entries, even if the caller intends to use just one film."""
    require(0 < len(raw) <= MAX_CATALOG and digest(raw) == expected, 'Recipe catalog size or SHA-256 differs')
    stored = json_record(raw)
    fields(stored, schema=CATALOG, movements_sha256=MOVEMENTS_SHA256)
    rows = stored['recipes']
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_FILMS, 'Expected 1 to 100 films')
    try:
        checked = catalog_for([recipe_for(row['binding'], row['source']) for row in rows])
    except (KeyError, AttributeError, TypeError, IndexError) as error:
        raise ValueError('Invalid recipe structure') from error
    require(encoded(checked) == raw, 'Recipe catalog differs from registered sources and policy')
    return checked


def select_recipe(raw, expected, film_id, movement_id, equipment):
    binding = select_preview(movement_id, equipment)
    rows = read_catalog(raw, expected)['recipes']
    matches = [r for r in rows if r['film_id'] == film_id and r['binding'] == binding]
    require(len(matches) == 1, 'No exact film for this movementId and equipment setup')
    return matches[0]


def preflight(report, films):
    """Reject any bad join, unavailable adapter or repeated input before opening the first ZIP."""
    require(0 < len(films) <= MAX_FILMS, 'Expected 1 to 100 films')
    fields(report, schema=CROSSWALK, movements_sha256=MOVEMENTS_SHA256, public_ready=False)
    inputs = {}
    for index, (movement, setup, variation, review, checksum, poster) in enumerate(films, 1):
        try:
            profile = report['profiles'].get(variation)
            require(profile is not None, 'No consumer profile for this variation')
            require(profile['status'] == 'TECHNICAL_PREVIEW', 'BLOCKED. ' + profile['blocker'])
            binding = select_preview(movement, setup)
            require(binding in report['pairs'] and binding['variation_id'] == variation, 'Wrong Studio variation')
            export_policy(variation)
            require(checksum in STUDIES.get(variation, {}), 'Unregistered Studio review. Audit its original run first.')
            key = (movement, setup, checksum)
            require(key not in inputs, 'Duplicate film input')
            inputs[key] = (binding, Path(review), checksum, Path(poster))
        except ValueError as error:
            raise ValueError(f'Film {index} rejected. {error}') from error
    return list(inputs.values())


def compile_catalog(report, films):
    """Verify the actual source bytes and measured clock. Never retain batch-sized media."""
    rows = []
    for index, (binding, review, checksum, poster) in enumerate(preflight(report, films), 1):
        try:
            source, assets, proof = verified_inputs(binding['variation_id'], read_limited(review, MAX_BYTES),
                                                    checksum, read_limited(poster, MAX_POSTER))
            rows.append(recipe_for(binding, source))
            del assets, proof
        except OSError as error:
            raise ValueError(f'Film {index} cannot access the review, matching still or local decoder') from error
        except ValueError as error:
            raise ValueError(f'Film {index} rejected. {error}') from error
    raw = encoded(catalog_for(rows))
    return read_catalog(raw, digest(raw))
