"""Prepare and replay a batch of checked diagnostic recipe receipts."""

from animation_recipe_archive import digest
from exercise_family_recipe import SCHEMA as FAMILY_SCHEMA, blocked_quality
from squat_portable import encoded, fields, require


BATCH = 'fms-add-exercise-batch/1'
FAMILY_BATCH = 'fms-add-exercise-batch/2'


def prepare_batch(run, keys, *, profiles, folder, recipe, progress, receipt_run=None, retarget=None):
    """Prepare exact diagnostic recipes and report each result in selection order."""
    require(0 < len(keys) <= len(profiles) and len(keys) == len(set(keys))
            and all(key in profiles for key in keys), 'Choose distinct exact motion profile IDs')
    rows = []
    for index, key in enumerate(keys, start=1):
        label = f'[{index}/{len(keys)}] {key}'
        progress(f'{label}: checking source and rights')
        phase = 'source'
        try:
            record = recipe(key)
            quality = None
            if receipt_run is not None:
                policy = record.get('contract', {}).get('policy')
                quality = blocked_quality(policy)
                fields(record, schema=FAMILY_SCHEMA, variation_id=key, quality=quality,
                       public_ready=False, validated_export=False)
            phase = 'receipt'
            path = folder(run, key) / 'add-exercise.json'
            expected = encoded(record) + b'\n'
            path.parent.mkdir(parents=True, exist_ok=True)
            require(path.resolve() == path, 'Unexpected recipe path')
            try:
                with path.open('xb') as stream:
                    stream.write(expected)
                status = 'prepared'
            except FileExistsError:
                with path.open('rb') as stream:
                    require(stream.read(len(expected) + 1) == expected,
                            'Existing receipt differs from current inputs. Use a fresh run ID.')
                status = 'reused'
            row = dict(variation_id=key, status=status, recipe_sha256=digest(expected),
                       normalized_sha256=record['normalized_sha256'],
                       receipt=f'{receipt_run or run}/{key}/add-exercise.json')
            if quality is not None:
                row['quality'] = quality
            if retarget is not None:
                phase = 'retarget'
                progress(f'{label}: {status} receipt, building diagnostic')
                row['diagnostic'] = retarget(path, record, expected)
                row['quality'] = row['diagnostic']['quality']
        except (OSError, ImportError, ValueError) as error:
            row = dict(variation_id=key, status='error', phase=phase, error=str(error))
        rows.append(row)
        progress(f"{label}: {phase} {row['status']}" + (f" ({row['error']})" if 'error' in row else ''))
    errors = sum(row['status'] == 'error' for row in rows)
    status = 'FAIL' if errors == len(rows) else 'PARTIAL' if errors else 'PASS'
    report = dict(schema=BATCH, run=run, rows=rows, status=status,
                  validated_export=False, public_ready=False)
    if receipt_run is not None:
        report.update(schema=FAMILY_BATCH, status_scope='receipt_integrity', engineering='BLOCKED')
    if retarget is not None:
        report.update(schema='fms-add-exercise-batch/3', status_scope='diagnostic_integrity')
    return report
