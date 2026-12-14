"""Read-only source evidence for the reference browser. No build or playback routes."""

from hashlib import sha256
import json

from exercise_research import DATA, indexed, require


# A historical measurement is optional. Only reviewed receipt fingerprints
# belong here. Never scan outputs for the latest (or most favorable) run.
STUDIES = {
    'jumping-jack': ('cycle05-checked', '9bed018d5df936552b0ffbe0d4c06e5879387ceda3e590478fbf4fdbcce6fe42'),
    'push-up': ('cycle05-checked', 'ab1cb0677260a51adadf1e367cdd7b1b21847466c3df036657946da46b623837'),
}
UNAVAILABLE = (OSError, ImportError, ValueError, TypeError, KeyError, IndexError,
               AttributeError, AssertionError, OverflowError, RecursionError)


def provenance(research):
    """Keep reference rights, inspection depth and publishers separate from motion rights."""
    refs = indexed((DATA / 'references.json').read_bytes())
    sources = indexed((DATA / 'sources.json').read_bytes())
    records = {}
    for row in research['variations']:
        inspected = 0
        for rid in row['reference_ids']:
            ref = refs[rid]
            source = sources[ref['source_id']]
            require(rid not in records and ref['owner_type'] == 'variation' and ref['owner_id'] == row['id']
                    and ref['source_url'] == source['url'] and ref['rights'] == source['rights']
                    and ref['full_cycle_reviewed'] is False and type(ref['visual_inspected']) is bool
                    and all(isinstance(ref[k], str) and ref[k].strip() for k in ('type', 'organization', 'rights')))
            inspected += ref['visual_inspected']
            # Do not send remote media URLs, file paths or uninspected pose descriptions.
            item = {k: ref[k] for k in ('owner_id', 'organization', 'type', 'source_id', 'visual_inspected')}
            raw = json.dumps([ref, source], sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
            item.update(view=ref['view'] if ref['visual_inspected'] else None, sha256=sha256(raw).hexdigest())
            records[rid] = item
        require(inspected == row['inspected_references'])
    return records


def observation(identity):
    """Read a pinned, blocked assessment as a snapshot, never as live authorization."""
    from add_exercise import ASSESSMENT, SCHEMA, folder
    from squat_portable import fields, json_record

    key = identity['profile']['variation_id']
    if key not in STUDIES:
        return None
    run, expected = STUDIES[key]
    try:
        with (folder(run, key) / 'assessment.json').open('rb') as stream:
            raw = stream.read(65537)
        require(len(raw) <= 65536 and sha256(raw).hexdigest() == expected)
        record = json_record(raw)
        fields(record, schema=ASSESSMENT, integrity='PASS', engineering='BLOCKED', validated_export=False,
               public_ready=False, human_review=dict(movement='pending', appearance='pending'))
        fields(record['request'], schema=SCHEMA, source=identity, validated_export=False, public_ready=False)
        return dict(sha256=expected, gates=record['gates'])
    except UNAVAILABLE:
        return None


def motion_sources(research, references):
    """Missing scientific dependencies or source bytes must not hide reference research."""
    try:
        from add_exercise import PROFILES, source

        clips, packs = [], {}
        for key in PROFILES:
            identity = source(key, research, references, packs)
            profile = identity['profile']
            clips.append(dict(variation_id=key, asset=profile['asset'], clip=profile['clip'],
                              family=profile['family'], reference_family=profile['reference_family'],
                              contact=profile['contact'], surfaces=profile['required_surfaces'],
                              license=identity['license'], index=identity['index'], fps=identity['fps'],
                              duration_ms=round(1000 * identity['duration_s']), **{
                                  k: profile[k] for k in ('source_sha256', 'notice_sha256', 'generation_state',
                                                          'technique_match', 'movement_approved', 'public_ready')},
                              animation_sha256=identity['animation_sha256'], assessment=observation(identity)))
        return clips
    except UNAVAILABLE:
        return None


def with_sources(research):
    references = provenance(research)
    motions = motion_sources(research, references)
    # Bind the two projections to the same catalog for the browser. The
    # developer receiver separately checks local bytes and trusted ZIP hashes.
    raw = json.dumps([research['variations_sha256'], references, motions], ensure_ascii=False,
                     allow_nan=False, sort_keys=True, separators=(',', ':')).encode()
    return dict(research, references=references, motions=motions, sources_sha256=sha256(raw).hexdigest())
