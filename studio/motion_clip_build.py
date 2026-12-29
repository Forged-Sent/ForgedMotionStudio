"""Build a fresh local diagnostic from one exact, checked source profile."""

import argparse
from copy import deepcopy
from hashlib import sha256
import numpy as np

from animation_recipe import fingerprint
from hand_capabilities_validate import sha
from heatsy_gltf import save
from motion_clip_contacts import floor_summary
from motion_clip_geometry import inspect, patches, source_evidence, source_plan, source_samples
from motion_clip_rig import ATHLETE, BODY_NOTICE, EXPORT_NOTICE, RIG, CanonicalRig, bind_body
from motion_clip_shoulder import apply_shoulder, checked_shoulder, shoulder_skin
from motion_clip_surface import apply_surface, checked_surface
from motion_clip_wrist_fit import apply_fit, checked_fit, fitted_skin
from motion_clips import FPS, PROFILES, candidate, checked_profile, directory, encoded, normalize, open_pack, selected, write


# Bound the angular span of LINEAR quaternion keys for native subframe
# playback. The original clock and end poses are preserved in motion.json.
SUBDIVISIONS = 8


def build(run, variation, wrist_fit=None, *, normalized=None, shoulder_fit=None, surface_fit=None, elbow_fit=None,
          rolling_fit=False, planted_fit=False, crossings_only=False, toe_roll=False,
          distal_fit=False, ease_repeat=False, source_path=False):
    if variation not in PROFILES:
        raise ValueError('Expected registered variation')
    path = directory(wrist_fit) / 'wrist-fit.json' if wrist_fit is not None else None
    shoulder = directory(shoulder_fit) / 'shoulder-fit.json' if shoulder_fit is not None else None
    surface = directory(surface_fit) / 'surface-fit.json' if surface_fit is not None else None
    elbow = directory(elbow_fit) / 'elbow-fit.json' if elbow_fit is not None else None
    return build_folder(directory(run) / variation, path, normalized=normalized,
                        shoulder_path=shoulder, surface_path=surface, elbow_path=elbow, rolling_fit=rolling_fit,
                        planted_fit=planted_fit, crossings_only=crossings_only, toe_roll=toe_roll,
                        distal_fit=distal_fit, ease_repeat=ease_repeat, source_path=source_path)


def measure_source(folder, *, normalized=None, scratch_root=None):
    """Write source evidence even when the target body or consumers are absent."""
    variation = folder.name
    request = candidate(variation)
    profile = checked_profile(request)
    scratch = {} if scratch_root is None else dict(scratch_root=scratch_root)
    data, receipt = selected(request, normalized, **scratch)
    g, b, _ = open_pack(profile.pack)
    folder.mkdir(parents=True)
    write(folder / 'motion.json', data)
    dense = normalize(profile.pack, profile.clip, g, b, receipt, FPS * SUBDIVISIONS, **scratch)
    if dense['frames'][::SUBDIVISIONS] != data['frames']:
        raise ValueError('Resampling changed a source key')
    # Preserve the supplied canonical keys. Reconstruct only the missing
    # subframes and surface evidence from the verified named action.
    dense['frames'][::SUBDIVISIONS] = data['frames']
    write(folder / 'bake.json', dense)
    times = np.arange(2 * (len(dense['frames']) - 1) + 1, dtype=float) / (2 * dense['fps'])
    height, rows = source_samples(g, b, profile, times)
    evidence = source_evidence(rows, profile)
    holdouts, slip = source_plan(folder, g, b, profile, times, dense['fps'], rows)
    floor = floor_summary(rows + list(holdouts.values()), profile.contact)
    evidence.update(floor=floor, patch_slip=slip, contact_pass=(
        evidence['contact_pass'] and floor['passed'] and slip['passed']
        and all(row['body_min_m'] >= -evidence['floor_band_m'] for row in holdouts.values())))
    write(folder / 'source.json', dict(**receipt, normalized=fingerprint(folder / 'motion.json', folder),
                                       bind_pelvis_m=height, evidence=evidence, samples=rows,
                                       holdouts=list(holdouts.values())))
    if not evidence['pattern_observed']:
        raise ValueError('Family motion pattern absent from the decoded source')
    return request, dense, height, rows, times, holdouts, evidence


def build_folder(folder, fit_path=None, *, normalized=None, shoulder_path=None, surface_path=None, elbow_path=None,
                 rolling_fit=False, planted_fit=False, crossings_only=False, toe_roll=False,
                 distal_fit=False, ease_repeat=False, source_path=False, scratch_root=None):
    variation = folder.name
    if source_path and (ease_repeat or not (distal_fit and planted_fit)):
        raise ValueError('Source path requires the fitted stationary derivative without repeat easing')
    if ease_repeat and not (distal_fit and planted_fit):
        raise ValueError('Eased repeat requires the fitted stationary derivative')
    if distal_fit and (elbow_path is None or not (planted_fit or toe_roll)):
        raise ValueError('Distal fit requires the shaped planted or toe-roll control')
    if toe_roll and (not crossings_only or elbow_path is None):
        raise ValueError('Toe roll requires the fitted crossing and elbow control')
    if elbow_path is not None and not (surface_path is not None and (crossings_only or planted_fit)):
        raise ValueError('Elbow fit requires the pinned surface and contact controls')
    if planted_fit and (PROFILES[variation].constraint != 'stationary-palm-toe' or surface_path is None):
        raise ValueError('Planted fit requires the fitted stationary control')
    if crossings_only and rolling_fit:
        raise ValueError('Choose one rolling correction')
    if (rolling_fit or crossings_only) and (PROFILES[variation].constraint != 'rolling-sole' or surface_path is None):
        raise ValueError('Rolling fit requires the fitted rolling-sole control')
    fit = checked_fit(fit_path, variation) if fit_path is not None else None
    if shoulder_path is not None and fit is None:
        raise ValueError('Shoulder control requires the pinned wrist fit')
    if surface_path is not None and shoulder_path is None:
        raise ValueError('Surface control requires the pinned shoulder fit')
    shoulder = checked_shoulder(shoulder_path) if shoulder_path is not None else None
    surface = checked_surface(surface_path) if surface_path is not None else None
    if elbow_path is not None:
        from motion_clip_elbow import apply_elbow, checked_elbow
        elbow = checked_elbow(elbow_path, corrective=toe_roll or distal_fit)
    request, dense, height, rows, times, holdouts, evidence = measure_source(
        folder, normalized=normalized, scratch_root=scratch_root)
    profile = checked_profile(request)
    document, binary = bind_body()
    rig = CanonicalRig(document, binary)
    solve = rig.bake(document, binary, dense, request, height, rows, patches(rig.skin, profile.contact, False))
    retarget = dict(schema='fms-clip-retarget/2', profile=request, rig=RIG, body=fingerprint(ATHLETE),
                    notice=fingerprint(BODY_NOTICE), source=fingerprint(folder / 'source.json', folder),
                    bake=fingerprint(folder / 'bake.json', folder), solve=solve, public_ready=False)
    document['asset']['extras'] = dict(diagnostic=dict(
        variation=variation, motion_sha256=sha(folder / 'motion.json'), source_clip=profile.clip,
        source_sha256=profile.pack.sha256, retarget_sha256=sha256(encoded(retarget) + b'\n').hexdigest(),
        source_receipt_sha256=sha(folder / 'source.json'),
        constraint=profile.constraint, source_contacts_pass=evidence['contact_pass'],
        movement_approved=False, notice_sha256=request['notice_sha256'],
        motion_license='CC0-1.0', generation_state='diagnostic', public_ready=False))
    if fit is not None:
        # Verify the complete control before modifying the fresh buffer.
        solve['wrist_fit'] = apply_fit(document, binary, rig.skin, fit, folder)
        write(folder / 'wrist-fit.json', fit)
    # The pinned historical control above inherits the old synthetic-motion
    # notice. Only the corrected source notice belongs on the new export.
    document['asset']['copyright'] = EXPORT_NOTICE
    document['asset']['extras']['diagnostic']['asset_id'] = profile.asset
    if shoulder is not None:
        document['asset']['extras']['diagnostic']['retarget_sha256'] = sha256(encoded(retarget) + b'\n').hexdigest()
        wrist_skin = fitted_skin(rig.skin, fit)
        solve['shoulder_fit'] = apply_shoulder(document, binary, wrist_skin, shoulder, folder)
        write(folder / 'shoulder-fit.json', shoulder)
        if surface is not None:
            document['asset']['extras']['diagnostic']['retarget_sha256'] = sha256(encoded(retarget) + b'\n').hexdigest()
            parent = shoulder_skin(wrist_skin, shoulder)
            solve['surface_fit'] = apply_surface(document, binary, parent, surface, folder)
            write(folder / 'surface-fit.json', surface)
    restart = None
    if rolling_fit or crossings_only or planted_fit:
        document['asset']['extras']['diagnostic']['retarget_sha256'] = sha256(encoded(retarget) + b'\n').hexdigest()
        if planted_fit:
            from motion_clip_planted import refine
            if ease_repeat or source_path:
                restart = (deepcopy(document), binary, rig, profile, rows, deepcopy(solve))
            document, binary = refine(folder, document, binary, rig, profile, rows, solve)
        else:
            from motion_clip_landing import refine
            document, binary = refine(folder, document, binary, rig, profile, rows, solve,
                                      crossings_only=crossings_only)
    if elbow_path is not None:
        document['asset']['extras']['diagnostic']['retarget_sha256'] = sha256(encoded(retarget) + b'\n').hexdigest()
        solve['elbow_fit'] = apply_elbow(document, binary, elbow, folder)
        write(folder / 'elbow-fit.json', elbow)
        if toe_roll:
            from motion_clip_toe_roll import refine
            document['asset']['extras']['diagnostic']['retarget_sha256'] = sha256(encoded(retarget) + b'\n').hexdigest()
            document, binary = refine(folder, document, binary, rig, profile, rows, solve, elbow)
        if distal_fit:
            from motion_clip_distal_fit import refine
            document['asset']['extras']['diagnostic']['retarget_sha256'] = sha256(encoded(retarget) + b'\n').hexdigest()
            document, binary = refine(folder, document, binary, solve,
                                      restart=(*restart, elbow) if restart is not None else None,
                                      source_path=source_path)
    write(folder / 'retarget.json', retarget)
    document['asset']['extras']['diagnostic']['retarget_sha256'] = sha(folder / 'retarget.json')
    save(folder / 'diagnostic.glb', document, binary)
    report = inspect(folder, profile, rig, dense, solve, rows, times, holdouts,
                     evidence['patch_slip']['gaps_m'])
    print(folder, report['glb_sha256'], 'surface seam', report['loop_surface_m'],
          'strain', report['strain_pass'], 'contacts', report['supports'], flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--source-only', action='store_true', help='Stop before loading the MPFB athlete')
    mode.add_argument('--wrist-fit', help='Run containing the pinned experimental wrist fit')
    opts = parser.parse_args()
    if opts.source_only:
        folder = directory(opts.run) / opts.variation
        *_, evidence = measure_source(folder)
        print(folder / 'source.json', {k: v for k, v in evidence.items() if k != 'patch_slip'},
              'dense phases', evidence['patch_slip']['phases'])
    else:
        build(opts.run, opts.variation, opts.wrist_fit)
    raise SystemExit(2)  # A diagnostic sample is not a qualified exercise.
