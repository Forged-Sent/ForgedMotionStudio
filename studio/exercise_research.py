"""Read-only projection of the reference library. No motion or builder inputs."""

import hashlib
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / 'reference-library' / 'data'
SCHEMA = 'fms-exercise-research/1'


def require(condition):
    if not condition:
        raise ValueError('Inconsistent exercise research')


def label(record):
    name = record['name']
    require(isinstance(name, str) and name.strip())
    return name


def unique(pairs):
    row = dict(pairs)
    require(len(row) == len(pairs))
    return row


def indexed(raw):
    rows = json.loads(raw, object_pairs_hook=unique)
    result = {row['id']: row for row in rows}
    require(result and len(result) == len(rows) and
            all(re.fullmatch(r'[a-z0-9][a-z0-9.-]*', key) for key in result))
    return result


def research_index():
    """Keep only fields needed to find a record and assess its evidence gaps."""
    raw = (DATA / 'exercise-variations.json').read_bytes()
    variations = indexed(raw)
    families = indexed((DATA / 'exercise-families.json').read_bytes())
    equipment = indexed((DATA / 'equipment.json').read_bytes())
    refs = indexed((DATA / 'references.json').read_bytes())
    coverage = json.loads((DATA / 'coverage.json').read_bytes(), object_pairs_hook=unique)
    rows, groups, tools = [], {}, {}
    for key, item in variations.items():
        require(item['schema_version'] == 'fms-reference/1' and
                item['reference_status'] in ('partial', 'research_required') and
                item['review_status'] == item.get('approval', 'unreviewed') == 'unreviewed' and
                item.get('full_cycle_reviewed', False) is False and item.get('full_cycle_verified', False) is False)
        require(not item.keys() & {'action', 'public_ready', 'movement_approved', 'appearance_approved',
                                   'human_approved', 'generation_state', 'capability_sha256'})
        for field in ('aliases', 'equipment', 'reference_ids', 'missing_evidence', 'source_conflicts'):
            require(isinstance(item[field], list) and all(isinstance(s, str) and s.strip() for s in item[field]))
        require(item['missing_evidence'] and item['reference_ids'] and
                len(item['reference_ids']) == len(set(item['reference_ids'])))
        family = item['family']
        require(key in families[family]['variation_ids'])
        groups[family] = label(families[family])
        for tool in item['equipment']:
            tools[tool] = label(equipment[tool])
        inspected = 0
        for rid in item['reference_ids']:
            ref = refs[rid]
            require(ref['owner_type'] == 'variation' and ref['owner_id'] == key and
                    ref['source_url'] in item['source_urls'] and ref['full_cycle_reviewed'] is False and
                    isinstance(ref['visual_inspected'], bool))
            if ref['visual_inspected']:
                require(ref['media_url'] and ref['view'])
                inspected += 1
        row = {k: item[k] for k in ('id', 'aliases', 'family', 'equipment', 'reference_ids',
                                    'reference_status', 'review_status', 'missing_evidence', 'source_conflicts')}
        rows.append(dict(row, name=label(item), inspected_references=inspected))
    require(len(rows) == coverage['exercise-variations'] and len(groups) == coverage['families_with_variations']
            and sum(r['inspected_references'] > 0 for r in rows) == coverage['variations_with_visual_inspection']
            and coverage['full_cycle_reviewed_references'] == coverage['human_approved'] == 0)
    return dict(schema=SCHEMA, variations_sha256=hashlib.sha256(raw).hexdigest(),
                families=groups, equipment=tools, variations=rows)
