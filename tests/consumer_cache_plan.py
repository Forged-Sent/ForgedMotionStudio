"""Manual comparison with the read-only FNS plan. Never copy the source inventory into tests."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from consumer_bundle import MAX_FNS
from consumer_cache import FILES, MAX_INDEX, OfflineCache
import consumer_day
import consumer_session
from consumer_inventory import WORKOUTS_SHA256
from consumer_source import read_limited
from fns_crosswalk import MOVEMENTS_SHA256
from squat_portable import digest, encoded, json_record, require


# Independent expected decisions for this content revision, including two
# visually similar Farmer Carry labels that must remain unmapped.
SETUPS = ('Full Gym', 'Home Gym (Barbell + Dumbbells)', 'Dumbbells Only', 'Bodyweight Only')
KEY = ('Goblet Squat', 'Bodyweight Only')
EXPECTED = {
    KEY: 'air-squat',
    **{('Farmer Carry', setup): 'farmers-carry-two-dumbbells' for setup in SETUPS[1:3]},
    **{('Push-Up', setup): 'push-up' for setup in SETUPS},
    **{('Jumping Jack', setup): 'jumping-jack' for setup in SETUPS},
}


def refuse(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError('Unexpected media or workout match')


def audit(root, pin, content):
    reader = OfflineCache(root, pin)
    raw = read_limited(root / 'cache.json', MAX_INDEX)
    require(digest(raw) == pin, 'Different cache')
    index = json_record(raw)
    movement_bytes = read_limited(content / 'movements.json', MAX_FNS)
    workout_bytes = read_limited(content / 'workouts_forged.json', MAX_FNS)
    digest_m, digest_w = digest(movement_bytes), digest(workout_bytes)
    require(digest_m == MOVEMENTS_SHA256 and digest_w == WORKOUTS_SHA256,
            'Unrecognized app source revision')
    movements, days = json_record(movement_bytes), json.loads(workout_bytes)
    names = set()
    weights = Counter()
    lookup = index['lookup']
    actual = {(c['movementId'], c['equipment']): c['variation_id'] for c in index['candidates']}
    require(actual == EXPECTED and len(index['candidates']) == 11, 'Equipment crosswalk changed')
    require(len(movements) == 218 and lookup['movements'].keys() == movements.keys(), 'Movement IDs changed')
    for key, record in movements.items():
        labels = lookup['movements'][key]
        require(labels.keys() == record['byEquipment'].keys() == record['weightByEquipment'].keys() == set(SETUPS),
                'Equipment set changed')
        for setup in SETUPS:
            name, weight = record['byEquipment'][setup], record['weightByEquipment'][setup]
            require(labels[setup] == [name, weight], 'Name or weight differs from app data')
            names.add(name)
            weights[weight] += 1
    require(len(names) == 438 and weights == dict(required=396, none=460, optional=16), 'Unexpected name counts')
    require(len(days) == len(lookup['days']) == 365, 'Plan day count changed')
    ids = [film['film_id'] for film in index['films']]
    counts, negative = Counter(), Counter()
    stream = hashlib.sha256()

    def observe(value):
        # Same compact UTF-8 records as the independent offline JavaScript reader.
        stream.update(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                 separators=(',', ':'), allow_nan=False).encode('utf-8') + b'\n')

    by_setup = {setup: [0, 0] for setup in SETUPS}
    projections = Counter()
    for day, entry in enumerate(days, 1):
        expected = [row[0] for row in entry['exercises']]
        require(entry['day'] == day and lookup['days'][day - 1] == dict(
            templateDay=entry['templateDay'], sessionType=entry['sessionType'], exercises=expected),
            'Day or ordered movement IDs changed')
        for position, key in enumerate(expected):
            counts['positions'] += 1
            for fourth in (False, True):
                for setup in SETUPS:
                    request = dict(schema='fms-fns-row/1', program='Forged', movementId=key, equipment=setup,
                                   position=position, day=day, fourthDay=fourth,
                                   movements_sha256=digest_m, workouts_sha256=digest_w)
                    if entry['sessionType'] == 'Rest' or entry['templateDay'] == 6 and not fourth:
                        refuse(reader.resolve, request)
                        refuse(reader.day_rows, request)
                        refuse(reader.open_film, request, ids[0])
                        observe(dict(decision='INACTIVE', row=request))
                        negative['inactive'] += 1
                        continue
                    result = reader.resolve(request)
                    observe(result)
                    counts['active'] += 1
                    require(result['displayName'] == movements[key]['byEquipment'][setup]
                            and result['weightMode'] == movements[key]['weightByEquipment'][setup]
                            and result['public_ready'] is False and not any(result['review'].values())
                            and result['technique_review'] == 'pending', 'App metadata or review changed')
                    if (key, setup) != KEY:
                        reason = 'DIAGNOSTIC' if (key, setup) in EXPECTED else 'UNMAPPED'
                        require(result['decision'] == 'TEXT_ONLY' and result['reason'] == reason
                                and not {'film', 'choices', 'selection', 'files'}.intersection(result),
                                'Unexpected media on text-only row')
                        refuse(reader.open_film, request, ids[0])
                        negative[reason] += 1
                        continue
                    by_setup[setup][int(fourth)] += 1
                    require(result['decision'] == 'CHOOSE_FILM' and
                            [choice['film_id'] for choice in result['choices']] == ids, 'Film choices changed')
                    expected_day = dict(week=entry['week'], minutes=entry['minutes'], sessionType=entry['sessionType'],
                                        exercises=[dict(movementId=mid, displayName=movements[mid]['byEquipment'][setup],
                                                        weightMode=movements[mid]['weightByEquipment'][setup],
                                                        prescription=text) for mid, text in entry['exercises']])
                    for fid in ids:
                        match, files = reader.open_film(request, fid)
                        raw = consumer_session.begin(reader, request, fid, workout_bytes)
                        saved = consumer_session.saved_row(raw, digest(raw))
                        projected = consumer_day.project(reader, saved, workout_bytes)
                        require(consumer_day.checked(projected, saved, reader) == expected_day,
                                'Day context differs from original ordered app rows')
                        projections['selections'] += 1
                        projections['prescriptions'] += len(projected['exercises'])
                        observe(match)
                        selection = match['selection']
                        require(files.keys() == FILES and selection['slot'] == position + 1 and
                                selection['day'] == day and selection['fourth_day'] is fourth and
                                selection['film_id'] == fid and selection['binding']['mapping'] == 'candidate',
                                'Wrong planned film or payload set')
                        for name, data in sorted(files.items()):
                            require(data == (root / fid / name).read_bytes(), 'Snapshot differs from installed file')
                            observe([name, digest(data)])
                            counts['payloads'] += 1
                        counts['opened'] += 1
                    for changed in (dict(position=position + 1), dict(movementId=result['displayName']),
                                    dict(equipment='Full Gym'), dict(program='Unknown'),
                                    dict(workouts_sha256='0'*64), dict(movements_sha256='0'*64)):
                        refuse(reader.open_film, dict(request, **changed), ids[0])
                        negative['wrong_context'] += 1
    require(counts['positions'] == 2191 and by_setup == {s: [8, 20] if s == KEY[1] else [0, 0] for s in SETUPS},
            'Measured plan coverage changed')
    return dict(status='PASS', cache_sha256=pin, movements_sha256=digest_m, workouts_sha256=digest_w,
                pairs=sum(weights.values()), display_names=len(names), weights=weights, counts=counts,
                rejected=negative, with_films_off_on=by_setup, day_context=projections, public_ready=False,
                responses_sha256=stream.hexdigest())


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('Supply cache directory, cache SHA-256 and read-only app content directory.')
    print(encoded(audit(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))).decode('ascii'))
