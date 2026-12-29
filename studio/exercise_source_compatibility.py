"""Screen an exact source nomination before adding a generation profile."""

from hashlib import sha256

from animation_recipe import ROOT, fingerprint
from motion_clip_rig import ATHLETE, ATHLETE_SHA, BODY_NOTICE, BODY_NOTICE_SHA, RIG, bind_body
from motion_clips import ADDON, BASIC, encoded, open_pack, structure


def screen_action(pack, action):
    document, binary, identity = open_pack(pack)
    animations = document['animations']
    result = dict(pack=identity, actions_checked=len(animations), match=None)
    for index, animation in enumerate(animations):
        if animation['name'] == action:
            result['match'] = dict(index=index, sha256=sha256(encoded(animation)).hexdigest(),
                                   structure=structure(document, binary, animation))
            break
    return result


def diagnose(variation, action, reference, support, *, packs=(BASIC, ADDON)):
    """An exact, structurally readable action still needs movement evidence."""
    rows = [screen_action(pack, action) for pack in packs]
    document, _ = bind_body()
    matches = sum(row['match'] is not None for row in rows)
    if matches == 0:
        reason = 'No exact action in the checked packs. Nominate a rights-cleared source for this variation.'
    elif matches > 1:
        reason = 'Action name matches multiple packs. Identify one exact source pack and action.'
    else:
        reason = ('Exact action found. Verify full-duration support and motion against the reference '
                  'before registering the family profile.')
    return dict(schema='fms-exercise-source-compatibility/1', variation_id=variation, action=action,
                reference=fingerprint(ROOT / reference), required_support=support, source_checks=rows,
                target_rig=dict(id=RIG, joints=len(document['skins'][0]['joints']),
                                path=ATHLETE.relative_to(ROOT).as_posix(), sha256=ATHLETE_SHA,
                                rights_notice=dict(path=BODY_NOTICE.relative_to(ROOT).as_posix(),
                                                   sha256=BODY_NOTICE_SHA)),
                exact_matches=matches, status='BLOCKED', blocker=reason,
                movement_approved=False, public_ready=False)
