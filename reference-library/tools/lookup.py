"""Read-only, bounded reference packets. Cache availability never grants approval."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
USAGE_LIMIT = (
    'Internal development evidence only; no redistribution or exercise approval. '
    'Cached media and automatic previews do not establish visual inspection. '
    'A sampled view does not establish a complete cycle, hidden contacts or joint angles.'
)


def _records(root, name, key='id', optional=False):
    path = Path(root) / 'data' / (name + '.json')
    if optional and not path.exists():
        return {}
    rows = json.loads(path.read_text(encoding='utf-8'))
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f'Duplicate {key} in {name}')
    return result


def _required(records, id_, entity):
    if id_ not in records:
        raise ValueError(f'Unknown {entity}: {id_}')
    return deepcopy(records[id_])


def cache_file(path, expected_sha256, root=ROOT):
    """Hash only regular files inside the repository's ignored media directory.

    Paths are repository-relative, including for a relocated library fixture.
    Missing, unrecorded and corrupt files are distinct; no downloads are made.
    """
    result = dict(path=path, status='unrecorded', sha256=None,
                  expected_sha256=expected_sha256)
    if not path:
        return result
    if not isinstance(path, str):
        result['status'] = 'unsafe_path'
        return result
    parts = PurePosixPath(path).parts
    if ('\\' in path or ':' in path or PureWindowsPath(path).anchor
            or parts[:2] != ('work', 'reference-media') or '..' in parts):
        result['status'] = 'unsafe_path'
        return result
    try:
        repo = Path(root).resolve().parent
        allowed = repo / 'work' / 'reference-media'
        resolved = (repo / path).resolve()
        # Compare with the lexical trusted root: even a cache-root junction cannot escape it.
        if not resolved.is_relative_to(allowed):
            result['status'] = 'unsafe_path'
            return result
        if not resolved.is_file():
            result['status'] = 'missing'
            return result
        digest = hashlib.sha256()
        with resolved.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        result['sha256'] = digest.hexdigest()
        if not isinstance(expected_sha256, str) or not re.fullmatch('[0-9a-fA-F]{64}', expected_sha256):
            result['status'] = 'unrecorded'
        else:
            result['status'] = ('available' if result['sha256'] == expected_sha256.lower()
                                else 'hash_mismatch')
    except (OSError, RuntimeError, ValueError):
        result['status'] = 'unreadable'
    return result


def _reference_packets(owners, root):
    refs = _records(root, 'references')
    sources = _records(root, 'sources')
    manifest = _records(root, 'local-media', 'reference_id', optional=True)
    result = []
    seen = set()
    for owner_type, owner in owners:
        for rid in owner.get('reference_ids', []):
            if rid in seen:
                continue
            ref = _required(refs, rid, 'reference')
            if (ref.get('owner_type'), ref.get('owner_id')) != (owner_type, owner['id']):
                raise ValueError(f'Reference owner mismatch: {rid}')
            source = _required(sources, ref['source_id'], 'source')
            if source['url'] != ref['source_url']:
                raise ValueError(f'Reference source mismatch: {rid}')
            row = manifest.get(rid, {})
            original = cache_file(ref.get('local_path'), row.get('sha256', ref.get('local_sha256')), root)
            preview = cache_file(ref.get('preview_path'), row.get('preview_sha256'), root)
            # Existing hash bytes alone cannot override stale relationship metadata.
            if row:
                shared = ('owner_id', 'source_url', 'media_url', 'local_path', 'preview_path')
                mismatches = [key for key in shared if row.get(key) != ref.get(key)]
                if row.get('sha256') != ref.get('local_sha256'):
                    mismatches.append('local_sha256')
                if mismatches:
                    for item in (original, preview):
                        item['status'] = 'metadata_mismatch'
                        item['metadata_mismatches'] = mismatches
            ref['source'] = source
            ref['cache'] = {'original': original, 'preview': preview}
            ref['cache_record'] = deepcopy(row) if row else None
            ref['local_availability_note'] = (
                'Local availability is independent of recorded inspection and rights. '
                'Any status other than available is unavailable as verified local evidence; '
                'use source_url/media_url as research links, not automatic downloads.'
            )
            result.append(ref)
            seen.add(rid)
    return result


def _statuses(record):
    return {key: record.get(key) for key in
            ('reference_status', 'review_status', 'approval', 'confidence',
             'full_cycle_reviewed', 'full_cycle_verified')}


def packet_for(variation_id, root=ROOT):
    """Return exactly one existing variation and its own equipment/grip evidence."""
    variation = _required(_records(root, 'exercise-variations'), variation_id, 'variation')
    equipment = _records(root, 'equipment')
    configurations = _records(root, 'equipment-configurations')
    grip = _required(_records(root, 'grip-archetypes'), variation['grip_id'], 'grip')
    configs = [_required(configurations, cid, 'configuration')
               for cid in variation['equipment_configuration_ids']]
    if any(c['variation_id'] != variation_id or c['equipment_id'] not in variation['equipment']
           for c in configs):
        raise ValueError(f'Configuration owner/equipment mismatch: {variation_id}')
    packet = {
        'schema': 'fms-reference-packet/1', 'scope': 'exact catalogued variation',
        'variation': {k: v for k, v in variation.items()
                      if k not in ('movement', 'movement_phases', 'guidance', 'missing_evidence',
                                   'source_conflicts', 'conflict_review', 'excluded_references')},
        'equipment': [_required(equipment, eid, 'equipment') for eid in variation['equipment']],
        'configurations': configs, 'grip': grip,
        'guidance': variation.get('guidance'), 'movement': variation.get('movement'),
        'movement_phases': variation['movement_phases'],
        'references': _reference_packets([('variation', variation), ('grip', grip)], root),
        'source_urls': list(dict.fromkeys(variation['source_urls'] + grip.get('source_urls', []))),
        'statuses': _statuses(variation),
        'limits': {
            'usage': USAGE_LIMIT, 'missing_evidence': variation['missing_evidence'],
            'grip_missing_evidence': grip.get('missing_evidence', []),
            'source_conflicts': variation['source_conflicts'],
            'conflict_review': variation.get('conflict_review'),
            'excluded_references': variation.get('excluded_references', []),
        },
    }
    return packet


def grip_packet_for(grip_id, root=ROOT):
    """Grip-only research, without manufacturing an exercise variation or phases."""
    grip = _required(_records(root, 'grip-archetypes'), grip_id, 'grip')
    return {
        'schema': 'fms-reference-packet/1',
        'scope': ('grip-only research; no catalogued exercise variation'
                  if not grip.get('variation_ids') else 'grip-only research; no exercise variation selected'),
        'variation': None, 'equipment': [], 'configurations': [], 'grip': grip,
        'guidance': None, 'movement': None, 'movement_phases': [],
        'references': _reference_packets([('grip', grip)], root),
        'source_urls': grip.get('source_urls', []), 'statuses': _statuses(grip),
        'limits': {
            'usage': USAGE_LIMIT,
            'missing_evidence': (['No catalogued exercise variation links to this grip; exercise identity, '
                                  'configuration and movement phases are not established.']
                                 if not grip.get('variation_ids') else
                                 ['No exercise variation selected; choose its exact ID for movement evidence.'])
                                + grip.get('missing_evidence', []),
            'grip_missing_evidence': grip.get('missing_evidence', []),
            'source_conflicts': [], 'conflict_review': 'Not established by this grip-only lookup.',
            'excluded_references': [],
        },
    }


def search(kind, value, root=ROOT):
    """Identity summaries only; alias ambiguity never silently selects a packet."""
    if not value.strip():
        raise ValueError('Search value cannot be empty')
    variations = _records(root, 'exercise-variations')
    query = ' '.join(value.casefold().split())
    if kind == 'name':
        matches = [v for v in variations.values() if any(
            query in ' '.join(text.casefold().split())
            for text in [v['name'], *v.get('aliases', [])])]
    elif kind == 'equipment':
        _required(_records(root, 'equipment'), value, 'equipment')
        matches = [v for v in variations.values() if value in v['equipment']]
    elif kind == 'grip':
        grip = _required(_records(root, 'grip-archetypes'), value, 'grip')
        matches = [v for v in variations.values() if v['grip_id'] == value]
    else:
        raise ValueError('Unknown search kind')
    keys = ('id', 'name', 'aliases', 'family', 'equipment', 'grip_id', 'reference_status', 'review_status')
    result = {'query': {'kind': kind, 'value': value}, 'count': len(matches),
              'matches': [{k: v.get(k, [] if k == 'aliases' else None) for k in keys}
                          for v in sorted(matches, key=lambda item: item['id'])]}
    if kind == 'grip':
        result['grip'] = {key: grip.get(key) for key in ('id', 'name', 'reference_status', 'review_status', 'confidence')}
        result['detail_command'] = f'python reference-library/tools/lookup.py --grip-packet {value}'
    return result


def _summary_markdown(value):
    def lines(item, depth=0):
        if isinstance(item, dict):
            for key, child in item.items():
                label = key.replace('_', ' ')
                if isinstance(child, (dict, list)) and child:
                    yield '  ' * depth + f'- **{label}:**'
                    yield from lines(child, depth + 1)
                else:
                    yield '  ' * depth + f'- **{label}:** {json.dumps(child, ensure_ascii=False)}'
        elif isinstance(item, list):
            for child in item:
                if isinstance(child, (dict, list)):
                    yield '  ' * depth + '-'
                    yield from lines(child, depth + 1)
                else:
                    yield '  ' * depth + '- ' + str(child).replace('\n', ' ')
    title = (value.get('variation') or value.get('grip') or {}).get('name', 'Reference lookup')
    return f'# {title}\n\n' + '\n'.join(lines(value)) + '\n'


def render_markdown(packet, root=ROOT):
    """Compact reading view; the JSON API retains the complete source metadata."""
    if packet.get('schema') != 'fms-reference-packet/1':
        return _summary_markdown(packet)
    identity = packet['variation'] or packet['grip']
    compact = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    lines = [f"# {identity['name']}", '', f"ID: `{identity['id']}` · {packet['scope']}", '',
             packet['limits']['usage'], '', '## Identity and status', '',
             f"Aliases: {compact(identity.get('aliases', []))}",
             f"Statuses (as recorded): {compact(packet['statuses'])}"]
    if packet['variation']:
        lines += [f"Family: {identity['family']} · Equipment IDs: {', '.join(identity['equipment']) or 'none assigned'}"]
    lines += ['', '## Equipment and configuration', '']
    for equipment in packet['equipment']:
        fields = ('dimensions', 'contacts', 'adjustments', 'moving_parts', 'basis', 'reference_status', 'review_status')
        detail = {key: equipment[key] for key in fields if key in equipment}
        lines.append(f"- {equipment['name']} (`{equipment['id']}`): {compact(detail)}")
    for config in packet['configurations']:
        lines.append(f"- {config['id']}: {compact(config)}")
    if not packet['equipment']:
        lines.append('The catalog lists no equipment or configuration for this variation.' if packet['variation']
                     else 'Unknown: no equipment/configuration is assigned by this grip-only lookup.')
    grip = packet['grip']
    lines += ['', f"## Grip: {grip['id']}", '']
    for key in ('palm', 'thumb', 'fingers', 'wrist', 'contacts', 'basis', 'confidence', 'review_status'):
        if key in grip:
            lines.append(f'- {key}: {compact(grip[key])}')
    lines += ['', '## Movement phases', '']
    if packet['movement']:
        lines.append(f"Movement basis/contact description: {compact(packet['movement'])}")
    if packet['guidance']:
        lines.append(f"Source guidance: {packet['guidance']}")
    for phase in packet['movement_phases']:
        lines.append(f"- {phase['id']}: {compact(phase)}")
    if not packet['movement_phases']:
        lines.append('Unknown; no movement phases established for this grip-only research.')
    lines += ['', '## Source evidence and local availability', '',
              'Identical source/media pairs are grouped for reading, not counted as independent corroboration.', '']
    groups = {}
    for ref in packet['references']:
        groups.setdefault((ref['source_url'], ref.get('media_url')), []).append(ref)

    def distinct(records, extract):
        variants = {}
        for record in records:
            value = extract(record)
            entry = variants.setdefault(compact(value), [value, []])
            entry[1].append(record['id'])
        for value, ids in variants.values():
            yield value, (f"[{', '.join(ids)}] " if len(variants) > 1 else '')

    for (source_url, media_url), refs in groups.items():
        lines += [f"### {refs[0]['organization']}: {', '.join(r['id'] for r in refs)}", '',
                  'Owners: ' + '; '.join(f"{r['id']}={r['owner_type']}/{r['owner_id']}" for r in refs),
                  f"[Source]({source_url})" + (f" · [Media]({media_url})" if media_url else ' · No direct media')]
        for evidence, label in distinct(refs, lambda r: {
                key: r.get(key) for key in ('view', 'phase', 'verification', 'visual_inspected',
                                            'full_cycle_reviewed', 'full_cycle_verified')}):
            lines.append(label + 'Inspection: ' + ', '.join(f'{k}={v}' for k, v in evidence.items()))
        for key in ('description', 'observed_samples', 'temporal_alignment', 'revalidation_note',
                    'limitations', 'evidence_scope', 'inspection_method'):
            for value, label in distinct(refs, lambda r: r.get(key)):
                if value:
                    lines.append(label + key + ': ' + (value if isinstance(value, str) else compact(value)))
        for kind in ('original', 'preview'):
            for cache, prefix in distinct(refs, lambda r: r['cache'][kind]):
                available = cache['status'] == 'available'
                location = (Path(root).resolve().parent / cache['path']).as_posix() if available else cache['path']
                label = f'[{kind}](<{location}>)' if available else f'{kind}: unavailable locally ({cache["status"]}; {location or "no recorded file"})'
                hashes = f' · SHA-256: {cache["sha256"]}' if cache['sha256'] else ''
                if not available and cache['expected_sha256']:
                    hashes += f' · expected: {cache["expected_sha256"]}'
                lines.append(f'- {prefix}{label}{hashes}')
        for key in ('preview_basis', 'reason'):
            for value, label in distinct(refs, lambda r: (r.get('cache_record') or {}).get(key)):
                if value:
                    lines.append(f'{label}Cache limitation ({key}): {value}')
        for value, label in distinct(refs, lambda r: {k: r.get(k) for k in ('rights', 'access_date')}):
            lines.append(label + f"Rights: {value['rights']} · source accessed: {value['access_date']}")
        lines.append('')
    lines += ['## Missing evidence and conflicts', '']
    for key, value in packet['limits'].items():
        if key != 'usage':
            lines.append(f'- {key}: {compact(value)}')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    selectors = parser.add_mutually_exclusive_group(required=True)
    selectors.add_argument('--variation', metavar='ID', help='Exact variation: full bounded packet')
    selectors.add_argument('--name', help='Case-insensitive name/alias substring: identity summaries')
    selectors.add_argument('--equipment', metavar='ID', help='Exact equipment: matching variation identities')
    selectors.add_argument('--grip', metavar='ID', help='Exact grip: identity summary and matching variations')
    selectors.add_argument('--grip-packet', metavar='ID', help='Grip-only packet; never invents a variation')
    parser.add_argument('--format', choices=('markdown', 'json'), default='markdown')
    args = parser.parse_args(argv)
    try:
        if args.variation:
            result = packet_for(args.variation)
        elif args.grip_packet:
            result = grip_packet_for(args.grip_packet)
        else:
            kind = next(k for k in ('name', 'equipment', 'grip') if getattr(args, k) is not None)
            result = search(kind, getattr(args, kind))
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.format == 'json' else render_markdown(result), end='\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
