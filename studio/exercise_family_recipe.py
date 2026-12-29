"""Versioned diagnostic contract over the registered MPFB support solvers."""

from math import isfinite

from squat_portable import fields, require


SCHEMA = 'fms-exercise-family-recipe/1'
FAMILIES = {
    'palm-toe-support': dict(phases='continuous bilateral palm and toe support',
                            rom='elbow excursion and trunk alignment',
                            blockers=['Entry motion and wrist shape need correction.',
                                      'The full-cycle seam exceeds the loop limit.']),
    'stance-flight': dict(phases='bilateral stance, flight, landing, flight and bilateral landing',
                          rom='hip abduction and overhead arm excursion',
                          blockers=['Landing slip and the full-cycle seam exceed their limits.',
                                    'Original source import has unresolved native Blender differences.']),
}


def family_contract(profile, clock, equipment, parameters):
    """Describe the selected solver and keep its source clock and settings fixed."""
    policy = profile['contact']
    require(policy in FAMILIES, 'No quality contract for this contact policy')
    require(isinstance(equipment, dict) and not equipment, 'Only zero implements are supported')
    settings = {name: profile[name] for name in (
        'forearm_twist_share', 'toe_extension_limit_deg', 'free_finger_rays')}
    settings.update(fps=clock['fps'], duration_s=clock['duration_s'], playback='loop')
    require(type(clock['fps']) is int and clock['fps'] > 0
            and type(clock['duration_s']) in (float, int) and isfinite(clock['duration_s'])
            and clock['duration_s'] > 0, 'Invalid source clock')
    if parameters is not None:
        require(isinstance(parameters, dict) and parameters.keys() == settings.keys(),
                'Unexpected movement-family parameters')
        fields(parameters, **settings)
    return dict(family=profile['family'], policy=policy, constraint=profile['constraint'],
                equipment={}, parameters=settings,
                support=dict(floor=profile['required_surfaces'], bench=[], implements=[],
                             phases=FAMILIES[policy]['phases']),
                required_evidence=dict(contacts='full cycle', rom=FAMILIES[policy]['rom'],
                                       playback='loop closure', skin='full-cycle deformation',
                                       native_parity='strict <10 µm', reopen='independent',
                                       artifacts=['GLB', 'MP4', 'PNG', 'ZIP']))


def blocked_quality(policy):
    """A prepared diagnostic has no fresh measurements or qualified artifacts."""
    require(isinstance(policy, str) and policy in FAMILIES, 'No quality contract for this contact policy')
    return dict(source='PASS', rig='PASS', contacts='NOT VERIFIED', rom='NOT VERIFIED',
                skin='NOT VERIFIED', playback='NOT VERIFIED', native_parity='NOT VERIFIED',
                reopen='NOT VERIFIED', engineering='BLOCKED',
                blockers=list(FAMILIES[policy]['blockers']) + [
                    'A qualified export and independent replay are required.'])
