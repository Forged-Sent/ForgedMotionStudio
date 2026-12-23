"""Read-only projection of the reference library. No motion or builder inputs."""

import hashlib
import importlib.util
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / 'reference-library' / 'data'
SCHEMA = 'fms-exercise-research/1'
STATUS_FIELDS = {'action', 'generation_state', 'movement_approved', 'appearance_approved', 'human_approved',
                 'public_ready', 'validated_export', 'engineering', 'human_review', 'technique_match',
                 'capability_sha256'}
# Reuse the catalog builder's exact identity and inspection rules. Its directory
# has a hyphen, and studio has a different build.py on the import path.
BUILDER = DATA.parent / 'tools/build.py'
_spec = importlib.util.spec_from_file_location('reference_builder', BUILDER)
_builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_builder)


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


def indexed(raw, field='id'):
    rows = json.loads(raw, object_pairs_hook=unique)
    result = {row[field]: row for row in rows}
    require(result and len(result) == len(rows) and
            all(re.fullmatch(r'[a-z0-9][a-z0-9.-]*', key) for key in result))
    return result


def unreviewed(row):
    require(not row.keys() & STATUS_FIELDS and
            row.get('reference_status', 'partial') in ('partial', 'research_required') and
            row.get('review_status', 'unreviewed') == row.get('approval', 'unreviewed') == 'unreviewed' and
            row.get('full_cycle_reviewed', False) is False and row.get('full_cycle_verified', False) is False)


def membership(variations, groups, field):
    """A forward match alone can hide a second, incompatible reverse owner."""
    expected = {key: set() for key in groups}
    for key, row in variations.items():
        require(row[field] in groups)
        expected[row[field]].add(key)
    for key, group in groups.items():
        unreviewed(group)
        actual = group['variation_ids']
        require(isinstance(actual, list) and len(actual) == len(expected[key]) and set(actual) == expected[key])


def reference_record(ref, sources, owner, media):
    """Check the variation, media and publisher together before reporting any inspection."""
    unreviewed(ref)
    url = ref['source_url']
    require(ref['owner_type'] == 'variation' and ref['owner_id'] == owner
            and ref['id'] == _builder.sid('ref', 'variation' + owner + url + str(ref.get('media_url')))
            and ref['source_id'] == _builder.sid('source', url) and ref['source_id'] in sources
            and ref['full_cycle_reviewed'] is False and type(ref['visual_inspected']) is bool)
    source = sources[ref['source_id']]
    unreviewed(source)
    # Only compare the tracked metadata. A cache entry says nothing about
    # today's local availability, visual inspection or a grant to reuse it.
    require(ref['id'] in media)
    cached = media[ref['id']]
    require(all(ref.get(k) == cached.get(k) for k in (
        'owner_id', 'source_url', 'media_url', 'organization', 'local_path', 'preview_path'))
        and ref['local_sha256'] == cached.get('sha256') and ref['local_media_status'] == cached['status'])
    require(url == source['url'] and ref['rights'] == source['rights'] ==
            'External rights retained; redistribution permission not established.'
            and all(isinstance(ref[k], str) and ref[k].strip() for k in ('type', 'organization'))
            and (ref['organization'] == source['organization'] or
                 ref['organization'].partition(' / ')[0] == source['organization']))
    inspected = _builder.is_visually_inspected(ref)
    if inspected:
        require(ref['media_url'] and isinstance(ref['view'], str) and ref['view'].strip())
    raw = json.dumps([ref, source], sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    item = {k: ref[k] for k in ('owner_id', 'organization', 'type', 'source_id', 'visual_inspected')}
    return dict(item, view=ref['view'] if inspected else None, sha256=hashlib.sha256(raw).hexdigest())


def research_snapshot():
    """Return the index and evidence from one read of the catalog files."""
    raw = (DATA / 'exercise-variations.json').read_bytes()
    variations = indexed(raw)
    families = indexed((DATA / 'exercise-families.json').read_bytes())
    membership(variations, families, 'family')
    membership(variations, indexed((DATA / 'grip-archetypes.json').read_bytes()), 'grip_id')
    equipment = indexed((DATA / 'equipment.json').read_bytes())
    refs = indexed((DATA / 'references.json').read_bytes())
    sources = indexed((DATA / 'sources.json').read_bytes())
    media = indexed((DATA / 'local-media.json').read_bytes(), 'reference_id')
    records = {}
    coverage = json.loads((DATA / 'coverage.json').read_bytes(), object_pairs_hook=unique)
    rows, groups, tools = [], {}, {}
    for key, item in variations.items():
        unreviewed(item)
        require(item['schema_version'] == 'fms-reference/1' and
                item['reference_status'] in ('partial', 'research_required') and
                item['review_status'] == 'unreviewed')
        for field in ('aliases', 'equipment', 'reference_ids', 'missing_evidence', 'source_conflicts'):
            require(isinstance(item[field], list) and all(isinstance(s, str) and s.strip() for s in item[field]))
        require(item['missing_evidence'] and item['reference_ids'] and
                len(item['reference_ids']) == len(set(item['reference_ids'])))
        family = item['family']
        groups[family] = label(families[family])
        for tool in item['equipment']:
            unreviewed(equipment[tool])
            tools[tool] = label(equipment[tool])
        inspected = 0
        for rid in item['reference_ids']:
            ref = refs[rid]
            require(rid not in records and ref['source_url'] in item['source_urls'])
            records[rid] = reference_record(ref, sources, key, media)
            inspected += ref['visual_inspected']
        row = {k: item[k] for k in ('id', 'aliases', 'family', 'equipment', 'reference_ids',
                                    'reference_status', 'review_status', 'missing_evidence', 'source_conflicts')}
        rows.append(dict(row, name=label(item), inspected_references=inspected))
    require(records.keys() == {k for k, r in refs.items() if r['owner_type'] == 'variation'})
    counts = {'exercise-variations': len(rows), 'families_with_variations': len(groups),
              'variations_with_visual_inspection': sum(r['inspected_references'] > 0 for r in rows),
              'complete_variations': 0, 'full_cycle_reviewed_references': 0, 'human_approved': 0}
    for status in ('partial', 'research_required'):
        counts[status + '_variations'] = sum(r['reference_status'] == status for r in rows)
    require(all(type(coverage[k]) is int and coverage[k] == n for k, n in counts.items()))
    return (dict(schema=SCHEMA, variations_sha256=hashlib.sha256(raw).hexdigest(),
                 families=groups, equipment=tools, variations=rows), records)


def research_index():
    return research_snapshot()[0]
