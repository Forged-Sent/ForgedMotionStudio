"""Read-only authoring inventory. No output discovery, builder registration or release decisions."""

import json

from animation_recipe import ROOT, fingerprint
from consumer_recipes import MAX_FILMS, export_policy, human_gates, read_catalog, requirements
from consumer_source import STUDIES
from curl_review import NOTICES as CURL_NOTICES, RIG_SHA256
from exercise_review_check import check_zip
from exercise_variations import (CARRY, CURL, HIGH_BAR, SQUAT, UNAVAILABLE, SourceProblem, capability,
                                 check_local_sources, local_sources)
from fns_crosswalk import MOVEMENTS_SHA256, SETUPS
from squat_portable import COMPONENT_NOTICES, digest, encoded, fields, require


WORKOUTS_SHA256 = 'ce0a96d33bfcd60d7295887e279375c1a2bb79480eea63168a3231c90c942863'


def plan_days(raw, movement_ids):
    """Mirror WorkoutLibrary's planned exercise rows. Do not parse titles, prescriptions or warmups as IDs."""
    require(digest(raw) == WORKOUTS_SHA256, 'Unknown FNS workouts_forged.json SHA-256. Review the source revision.')
    plan = json.loads(raw)
    require(isinstance(plan, list) and len(plan) == 365, 'Expected 365 plan days')
    known = set(movement_ids)
    for day, entry in enumerate(plan, 1):
        fields(entry, day=day)
        require(isinstance(entry['exercises'], list), 'Missing planned exercises')
        for position, item in enumerate(entry['exercises'], 1):
            require(isinstance(item, list) and len(item) == 2 and all(isinstance(v, str) and v for v in item)
                    and item[0] in known, f'Unknown planned exercise at day {day}, slot {position}')
    return plan


def plan_slots(raw, movement_ids):
    """All source rows, including the rest and optional days hidden by some plans."""
    slots = {key: [] for key in movement_ids}
    for day, entry in enumerate(plan_days(raw, slots), 1):
        for position, item in enumerate(entry['exercises'], 1):
            slots[item[0]].append([day, position])
    return slots


def coverage_for(report, workouts, raw, expected):
    """Count a plan slot once per setup, regardless of how many camera or timing choices it has."""
    fields(report, movements_sha256=MOVEMENTS_SHA256, public_ready=False)
    book = read_catalog(raw, expected)
    slots = plan_slots(workouts, report['movement_ids'])
    choices = {}
    for recipe in book['recipes']:
        pair = recipe['binding']
        require(pair in report['pairs'], 'Recipe binding missing from this FNS revision')
        key = pair['movementId'], pair['equipment']
        choices.setdefault(key, []).append(recipe['film_id'])
    totals = {setup: dict(with_films=0, candidate_without_film=0, unmapped=0, approved=0) for setup in SETUPS}
    candidates = []
    for pair in report['pairs']:
        movement, setup = pair['movementId'], pair['equipment']
        uses = slots[movement]
        if pair['mapping'] == 'unmapped':
            totals[setup]['unmapped'] += len(uses)
            continue
        fields(pair, mapping='candidate')
        films = choices.get((movement, setup), [])
        profile = report['profiles'][pair['variation_id']]
        totals[setup]['with_films' if films else 'candidate_without_film'] += len(uses)
        candidates.append(dict(binding=pair, day_and_slot=uses, film_ids=films, status=profile['status'],
                               blocker=profile['blocker'], public_ready=False))
    count = sum(map(len, slots.values()))
    require(all(sum(tally.values()) == count for tally in totals.values()), 'Incomplete workout setup coverage')
    summary = dict(days=365, exercise_slots=count, movement_ids_used=sum(bool(v) for v in slots.values()),
                   distinct_variations=book['distinct_variations'], films=len(book['recipes']), setups=totals)
    return dict(schema='fms-consumer-coverage/1', movements_sha256=MOVEMENTS_SHA256,
                workouts_sha256=WORKOUTS_SHA256, recipes_sha256=expected, crosswalk_sha256=digest(encoded(report)),
                summary=summary, candidates=candidates, development_only=True, public_ready=False)


def clip_inputs(variation):
    # Resolve the actual pack, selected channels, reference evidence, license
    # and normalized motion together. A matching research title is insufficient.
    from add_exercise import recipe

    request = recipe(variation)
    source = request['source']
    profile = source['profile']
    fields(request, validated_export=False, public_ready=False)
    fields(profile, variation_id=variation, generation_state='diagnostic', movement_approved=False,
           public_ready=False, technique_match='unverified')
    policy = dict(family=profile['family'], equipment={}, contact_profile=profile['contact'],
                  required_surfaces=profile['required_surfaces'], constraint=profile['constraint'])
    motion = dict(asset=profile['asset'], clip=profile['clip'], index=source['index'],
                  pack_sha256=profile['source_sha256'], rig_sha256=profile['rig_sha256'],
                  animation_sha256=source['animation_sha256'], reference_sha256=profile['reference_sha256'],
                  normalized_sha256=request['normalized_sha256'], frames=request['frames'])
    rights = dict(motion_license=source['license'], notice_sha256=profile['notice_sha256'])
    return dict(scope='normalized source only', requirements=policy, source=motion, rights=rights)


def studio_inputs(variation, profile):
    row = capability(variation)
    fields(row, capability_sha256=profile['capability_sha256'], equipment=profile['equipment'],
           movement_approved=False, appearance_approved=False, public_ready=False)
    policy = requirements(variation)
    source = dict(name=row['source'], revision_sha256=row['source_revision_sha256'], rig=row['rig'])
    rights = dict(motion_license=row['motion_license'])
    if variation == HIGH_BAR:
        source['reference_sha256'] = fingerprint(ROOT / 'reference-library/packets' / (variation + '.md'))['sha256']
        scope = 'reference packet only'
    elif variation == CURL:
        source['rig_sha256'] = RIG_SHA256
        rights['expected_notices_sha256'] = dict(CURL_NOTICES)
        scope = 'review policy only'
    else:
        check_local_sources(variation)
        rights['component_notices_sha256'] = dict(COMPONENT_NOTICES)
        if variation == SQUAT:
            source['synthetic_sha256'] = fingerprint(ROOT / 'motions/synthetic/squat.json')['sha256']
        elif variation == CARRY:
            from athlete_carry import ATHLETE, EQUIPMENT, NOTICE, PINS, SOURCE, SOURCE_CLIP, SOURCE_NOTICE

            source.update(clip=SOURCE_CLIP, pack_sha256=PINS[SOURCE], rig_sha256=PINS[ATHLETE],
                          implement_sha256=PINS[EQUIPMENT])
            rights.update(notice_sha256=PINS[SOURCE_NOTICE], implement_notice_sha256=PINS[NOTICE])
        source['builder'] = local_sources(variation)
        scope = 'installed inputs and builder availability'
    return dict(scope=scope, requirements=policy, source=source, rights=rights)


def diagnostics(reviews):
    """Use dedicated evidence readers. Their negative verdicts are never a film source."""
    require(len(reviews) <= MAX_FILMS, 'Too many diagnostic reviews')
    seen = set()
    for variation, _, expected in reviews:
        require(variation in (CARRY, CURL), 'Expected a carry or curl diagnostic ZIP')
        require(expected not in seen, 'Duplicate diagnostic review')
        seen.add(expected)
    result = {CARRY: [], CURL: []}
    for variation, path, expected in sorted(reviews, key=lambda r: r[2]):
        record = check_zip(variation, path, expected)
        fields(record, engineering='BLOCKED', motion_license=capability(variation)['motion_license'])
        result[variation].append(record)
    return result


def inventory_for(report, reviews=()):
    checked = diagnostics(reviews)
    rows = []
    for variation, profile in sorted(report['profiles'].items()):
        bindings = [item for item in report['pairs'] if item['variation_id'] == variation]
        studio = profile['capability_sha256'] is not None
        row = dict(variation_id=variation, status=profile['status'], equipment=profile['equipment'],
                   bindings=bindings, mapping='candidate' if bindings else 'unmapped',
                   capability_sha256=profile['capability_sha256'], blocker=profile['blocker'],
                   diagnostics=checked.get(variation, []), review=human_gates(), technique_review='pending',
                   private_export='BLOCKED', public_ready=False)
        try:
            inputs = studio_inputs(variation, profile) if studio else clip_inputs(variation)
            fields(inputs['requirements'], equipment=row['equipment'])
            row.update(inputs, rights_sha256=digest(encoded(inputs['rights'])))
            if profile['status'] == 'TECHNICAL_PREVIEW' and bindings:
                export_policy(variation)
                require(STUDIES.get(variation), 'Missing registered review')
                row.update(private_export='REQUIRES_REGISTERED_REVIEW',
                           registered_reviews=dict(STUDIES[variation]))
        except SourceProblem as error:
            row.update(scope='NOT VERIFIED', input_problem=error.group, problem='Local inputs could not be verified')
        except (*UNAVAILABLE, AssertionError):
            # A failed local install must not turn into an implicit no-load
            # variation or hide the other entries. Never echo private paths.
            row.update(scope='NOT VERIFIED', problem='Source, rights, contact verifier or review unavailable')
        rows.append(row)
    summary = dict(report['summary'], variations=len(rows), diagnostic_reviews=len(reviews),
                   unavailable_profiles=sum(r['scope'] == 'NOT VERIFIED' for r in rows),
                   without_motion_license=sum(not r.get('rights', {}).get('motion_license') for r in rows),
                   with_registered_reviews=sum('registered_reviews' in r for r in rows))
    return dict(schema='fms-consumer-inventory/1', movements_sha256=report['movements_sha256'],
                crosswalk_sha256=digest(encoded(report)), summary=summary, variations=rows,
                development_only=True, public_ready=False)
