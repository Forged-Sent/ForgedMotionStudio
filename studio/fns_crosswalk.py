"""Exact, read-only FNS movement/setup lookup. A candidate never confers approval."""

from exercise_variations import CARRY, CURL, HIGH_BAR, SQUAT, capability
from squat_portable import digest, json_record, require


SCHEMA = 'fms-fns-crosswalk/1'
MOVEMENTS_SHA256 = '8d70c4c448e2de0a11a162c90b85e3b786f24fbc42d4d9554039763e2076a038'
FULL = 'Full Gym'
HOME = 'Home Gym (Barbell + Dumbbells)'
DUMBBELLS = 'Dumbbells Only'
BODYWEIGHT = 'Bodyweight Only'
SETUPS = (FULL, HOME, DUMBBELLS, BODYWEIGHT)
MAPPINGS = ('unmapped', 'candidate', 'confirmed')
STATUSES = ('TECHNICAL_PREVIEW', 'DIAGNOSTIC', 'REVIEW_ONLY', 'PLANNED', 'APPROVED')

# Deliberate decisions about individual lookup keys. No search by label, aliases,
# fallback from an unknown setup, or inference from the availability of equipment.
CANDIDATES = {
    ('Goblet Squat', BODYWEIGHT): (SQUAT, 'Bodyweight Squat', 'none'),
    ('Farmer Carry', HOME): (CARRY, 'Dumbbell Farmer Carry', 'required'),
    ('Farmer Carry', DUMBBELLS): (CARRY, 'Dumbbell Farmer Carry', 'required'),
    **{('Jumping Jack', setup): ('jumping-jack', 'Jumping Jack', 'none') for setup in SETUPS},
    **{('Push-Up', setup): ('push-up', 'Push-Up', 'none') for setup in SETUPS},
}


def profiles():
    """Keep the two diagnostic source clips outside the Studio builder registry."""
    rows = {}
    for variation, status in ((SQUAT, 'TECHNICAL_PREVIEW'), (CARRY, 'DIAGNOSTIC'),
                              (CURL, 'REVIEW_ONLY'), (HIGH_BAR, 'PLANNED')):
        row = capability(variation)
        if status == 'TECHNICAL_PREVIEW':
            require(row['action'] == 'generate' and row['status'] == 'Technical preview'
                    and row['movement_approved'] is row['appearance_approved'] is row['public_ready'] is False,
                    'Current Studio capability no longer permits this private preview')
        rows[variation] = dict(status=status, equipment=row['equipment'], blocker=row['blocker'],
                               capability_sha256=row['capability_sha256'], public_ready=False)
    for variation, reason in (
        ('jumping-jack', 'Landing displacement, loop and skin strain remain blocked.'),
        ('push-up', 'Entry motion and the wrist crease remain blocked.'),
    ):
        rows[variation] = dict(status='DIAGNOSTIC', equipment={}, blocker=reason,
                               capability_sha256=None, public_ready=False)
    return rows


def candidate(movement_id, equipment):
    """Build the only permissible association for this pair from trusted source code."""
    key = movement_id, equipment
    require(key in CANDIDATES, 'No candidate for this exact movementId and equipment setup')
    variation, name, weight = CANDIDATES[key]
    return dict(movementId=movement_id, equipment=equipment, displayName=name, weightMode=weight,
                mapping='candidate', variation_id=variation)


def crosswalk(raw):
    """Audit all four name and weight maps before emitting even one candidate."""
    require(digest(raw) == MOVEMENTS_SHA256, 'Unknown FNS movements.json SHA-256. Review the source revision.')
    movements = json_record(raw)
    require(len(movements) == 218, 'Expected 218 distinct FNS movement IDs')
    entries = []
    for key in sorted(movements):
        row = movements[key]
        require(key.strip() == key and key and isinstance(row, dict), 'Invalid movement ID or record')
        names, weights = row.get('byEquipment'), row.get('weightByEquipment')
        require(all(isinstance(table, dict) and table.keys() == set(SETUPS) for table in (names, weights)),
                'Incomplete FNS equipment setups for ' + key)
        for setup in SETUPS:
            name, weight = names[setup], weights[setup]
            require(isinstance(name, str) and name.strip() and weight in ('none', 'optional', 'required'),
                    'Invalid FNS display name or weight mode for ' + key)
            if (key, setup) in CANDIDATES:
                item = candidate(key, setup)
                require((name, weight) == (item['displayName'], item['weightMode']),
                        'Candidate name or weight mode differs from FNS for ' + key)
            else:
                item = dict(movementId=key, equipment=setup, displayName=name, weightMode=weight,
                            mapping='unmapped', variation_id=None)
            entries.append(item)
    counts = {state: sum(row['mapping'] == state for row in entries) for state in MAPPINGS}
    require(counts['candidate'] == len(CANDIDATES), 'Missing candidate movement in FNS')
    mapped_ids = {row['movementId'] for row in entries if row['variation_id']}
    variants = profiles()
    previews = sum(variants[row['variation_id']]['status'] == 'TECHNICAL_PREVIEW'
                   for row in entries if row['variation_id'])
    summary = dict(movement_ids=len(movements), mapped_ids=len(mapped_ids),
                   unmapped_ids=len(movements) - len(mapped_ids), pairs=len(entries),
                   mapped_pairs=counts['candidate'] + counts['confirmed'], mappings=counts,
                   private_preview_candidates=previews, blocked_candidates=counts['candidate'] - previews,
                   release_blocked_pairs=len(entries), approved_pairs=0)
    return dict(schema=SCHEMA, movements_sha256=MOVEMENTS_SHA256, summary=summary,
                movement_ids=sorted(movements), profiles=variants, pairs=entries, public_ready=False)


def select_preview(movement_id, equipment):
    """V1 has no production selector. Every exercise still needs human and legal review."""
    binding = candidate(movement_id, equipment)
    profile = profiles()[binding['variation_id']]
    require(profile['status'] == 'TECHNICAL_PREVIEW', 'BLOCKED. ' + profile['blocker'])
    return binding
