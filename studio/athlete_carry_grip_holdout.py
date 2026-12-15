"""Check frozen bilateral dumbbell grips at two off-grid poses of the saved carry."""

import argparse
from pathlib import Path
import re
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_carry_grip_station import (HeldGrip, SIDES, TOOL, apply_grips, measured_validation,
                                       readback, verify as verify_station, viewer_case)
from athlete_curl_diagnostic import ATHLETE as BIND_MODEL
from athlete_curl_ring import static_control
from athlete_grip_reference import CARRY, decode_static, read, skin_primitive
from carry_geometry import expected_pose
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_equipment_grip import ShaftGrip
from hand_grip_rig import HandRig
from hand_grip_study import ATHLETE, EQUIPMENT, REVIEW_PROFILE, SkinRegions, write_json
from hand_lab_validate import LabClip
from hand_shaft_contact import ShaftWall
from hand_skin_support import HandSkinSupport
from head_support_validate import equipment_triangles
from heatsy_gltf import accessor, load, save


PROFILE = 'fms-neutral-carry-holdout/1'
ARCHIVE = output_path('carry-neutral-bilateral-evening-005-final')
ARCHIVE_SHA256 = 'cd97635668fc2b4a2260b549e6a5de966735fdf67d6572ca82e0f7d949953585'
HOLDOUT_TIMES = (.413, 1.383)
COPIED_EVIDENCE = ('rig-calibration.json', 'poses.json', 'solver-input.json', 'solver-output.json')
LOWER_REGIONS = {'hip': ('pelvis.', 'upperleg01'), 'knee': ('upperleg02', 'lowerleg01'),
                 'ankle': ('lowerleg02', 'foot.', 'toe')}


def source_evidence():
    if verify_station(ARCHIVE, ARCHIVE_SHA256) != 0:
        raise ValueError('The bilateral grip source must pass its sealed static gate')
    manifest = read(ARCHIVE / 'manifest.json')
    anchor = read(ARCHIVE / 'geometry.json')['stations'][0]['paired']
    records = manifest['inputs'] + [
        fingerprint(path) for path in (ARCHIVE / 'manifest.json', ARCHIVE / anchor['glb'],
                                       Path(__file__), ROOT / 'studio/hand_shaft_contact.py')
    ]
    return manifest, anchor, records


def source_scene(records):
    """Decode the three pinned assets already verified by the source receipt."""
    sealed = {record['path'] for record in records}
    for path in (BIND_MODEL, CARRY / 'carry.glb', EQUIPMENT, ATHLETE / 'open-neutral.glb'):
        if path.relative_to(ROOT).as_posix() not in sealed:
            raise ValueError('A holdout input is missing from the sealed source: ' + path.name)
    bind = Clip(*load(BIND_MODEL))
    skin = body(bind.gltf, bind.blob)
    carry = LabClip(CARRY / 'carry.glb')
    for key in ('tri', 'ibm', 'names', 'joints'):
        np.testing.assert_array_equal(carry.data[key], skin[key], err_msg='Carry uses a different bind: ' + key)
    return SimpleNamespace(skin=skin, carry=carry, support=HandSkinSupport(bind, skin),
                           shaft=ShaftGrip.from_triangles(equipment_triangles(*load(EQUIPMENT))))


def motion_record(anchor):
    return dict(stations_s=list(HOLDOUT_TIMES), gait='BLOCKED', movement='NOT VERIFIED',
                carry=fingerprint(CARRY / 'carry.glb'), archived_glb=anchor['glb'],
                archived_manifest_sha256=ARCHIVE_SHA256)


def frozen_grips(anchor, fx):
    """Read the sealed bind-space fields, digit rotations and literal wrist seats."""
    source = Clip(*load(ARCHIVE / anchor['glb']))
    reference = Clip(*load(ATHLETE / 'open-neutral.glb'))
    node, mesh, primitive = skin_primitive(source.gltf)
    targets = primitive['targets']
    if (source.tracks or len(targets) != len(SIDES) or
            source.nodes[node].get('weights', mesh['weights']) != [1., 1.] or
            mesh['extras']['targetNames'] != ['RegisteredNeutral.' + side for side in SIDES]):
        raise ValueError('Expected the two named full-strength neutral grip targets')
    poses = read(ARCHIVE / 'poses.json')
    grips = {}
    for side, target in zip(SIDES, targets, strict=True):
        rig = HandRig.from_skin(reference, fx.skin, side)
        name = TOOL[side]
        tool = source.by_name[name]
        fit = poses[side]
        rotations = fit['rotations_xyzw']
        digits = set(rig.metacarpals).union(*rig.chains.values())
        if (set(rotations) != digits or set(target) != {'POSITION', 'NORMAL'} or
                source.parent.get(tool) != source.by_name[rig.wrist] or
                any(list(source.local(source.by_name[bone], 0.)[1]) != q for bone, q in rotations.items())):
            raise ValueError('Sealed grip does not agree with the named joint hierarchy')
        fx.shaft.check_mesh(source, name)
        fit['expected_patch_faces'] = {pad: row['patch_faces']
                                       for pad, row in anchor['sides'][side]['geometry']['pads'].items()}
        grips[side] = HeldGrip(
            rig, fit,
            {key: source.nodes[tool][key] for key in ('translation', 'rotation')},
            {key: accessor(source.gltf, source.blob, index) for key, index in target.items()},
        )
    return source, grips


def lower_setup(skin):
    attributes = skin['attributes']
    weights, joints = attributes['WEIGHTS_0'], attributes['JOINTS_0']
    regions = {}
    for name, prefixes in LOWER_REGIONS.items():
        slots = [i for i, bone in enumerate(skin['names']) if bone.startswith(prefixes)]
        mask = (weights * np.isin(joints, slots)).sum(axis=1) > .1
        regions[name] = prepare_deformation(attributes['POSITION'], skin['tri'], mask)
    return regions


def lower_shape(points, prepared):
    results = {}
    for name, region in prepared.items():
        edges, lengths, _, _ = region
        measured = measure_deformation(points, region)
        vector = points[edges[:, 1]] - points[edges[:, 0]]
        i = (np.linalg.norm(vector, axis=1) / lengths).argmin()
        results[name] = {**measured, 'minimum_edge': edges[i].tolist(), 'rest_edge_m': float(lengths[i])}
    return results


def finite_pads(wall, clip, world, points, regions):
    return {side: wall.pads(points, regions[side], world[clip.by_name[TOOL[side]]]) for side in SIDES}


def compare_patches(reference, observed):
    """Keep the exact original welded witnesses, including their shaft-side orientation."""
    return {pad: sorted(set(row['patch_faces']) - set(observed[pad]['patch_faces']))
            for pad, row in reference.items()}


def build(folder):
    archived, anchor, sources = source_evidence()
    fx = source_scene(sources)
    source, grips = frozen_grips(anchor, fx)
    times = np.asarray(fx.carry.clip.tracks[fx.carry.clip.by_name['root']]['translation'][0], float)
    audited = np.r_[times, (times[:-1] + times[1:]) / 2.]
    if any(not 0 < t < times[-1] or np.min(abs(audited - t)) < 1e-4 for t in HOLDOUT_TIMES):
        raise ValueError('Holdouts must be inside the saved stride and off the audited time grid')
    _, source_world, source_points = decode_static(source.gltf, source.blob)
    wall = ShaftWall.from_grip(fx.shaft)
    regions = {side: SkinRegions(fx.skin, grips[side].rig) for side in SIDES}
    reference = finite_pads(wall, source, source_world, source_points, regions)
    if not all(row['passed'] for pads in reference.values() for row in pads.values()):
        raise ValueError('The frozen source must independently pass the finite-wall gate')
    lower = lower_setup(fx.carry.data)

    folder.mkdir()
    rights = archived['rights_files']
    for name, digest in rights.items():
        verify_file(dict(path=name, sha256=digest), ARCHIVE)
        destination = folder / name
        destination.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ARCHIVE / name, destination)
    for name in COPIED_EVIDENCE:
        shutil.copyfile(ARCHIVE / name, folder / name)
    write_json(folder / 'motion.json', motion_record(anchor))

    cases, stations, parity = [], [], []
    equipment = np.unique(fx.shaft.faces.reshape(-1, 3), axis=0)
    mounts = [SimpleNamespace(name=TOOL[side], rig=grips[side].rig) for side in SIDES]
    for time in HOLDOUT_TIMES:
        base = static_control(fx.carry.clip, time)
        control, _, points = decode_static(base, fx.carry.b)
        context = ((points.max(axis=0) + points.min(axis=0)) / 2.).tolist()
        edited, blob, repaired = apply_grips(base, fx.carry.b, fx.carry.data, grips, fx.support)
        stamp = f'{round(time * 1000):04d}ms'
        station = {'source_time_s': time}
        for label, doc, binary, skin in (('control', base, fx.carry.b, fx.carry.data),
                                         ('paired', edited, blob, repaired)):
            paired = label == 'paired'
            identifier = f'{label}-{stamp}'
            doc['asset'].setdefault('extras', {})['neutral_carry_station'] = dict(
                profile=PROFILE, source_time_s=time, gait='BLOCKED', source_grip=ARCHIVE_SHA256)
            path = folder / (identifier + '.glb')
            save(path, doc, binary)
            clip, world, points, result = readback(path, control, fx, grips, skin, paired)
            pads = finite_pads(wall, clip, world, points, regions)
            for side in SIDES:
                item = result['sides'][side]
                loss = compare_patches(reference[side], pads[side])
                item.update(finite_wall_pads=pads[side], lost_frozen_pad_faces=loss)
                item['passed'] &= all(row['passed'] for row in pads[side].values()) and not any(loss.values())
            result['passed'] &= all(item['passed'] for item in result['sides'].values())
            station[label] = dict(glb=path.name, lower_shape=lower_shape(points, lower), **result)
            sample = expected_pose(folder, identifier, 0, 0., points, clip, world, mounts, equipment)
            parity.append(dict(id=identifier, glb=path.name, sha256=result['glb_sha256'], samples=[sample]))
            cases.extend(viewer_case(path, side, clip, world, points, grips[side].rig, identifier, paired, context)
                         for side in SIDES)
        if station['paired']['lower_shape'] != station['control']['lower_shape']:
            raise ValueError('The frozen grip changed the measured lower-body skin')
        stations.append(station)
        print(time, 'frozen grip', station['paired']['passed'], 'lower-body minimum ratios',
              {name: row['minimum'] for name, row in station['paired']['lower_shape'].items()}, flush=True)

    report = dict(schema=PROFILE, sources=sources, rights=rights, stations=stations, anchor_wall_pads=reference,
                  source_manifest_sha256=ARCHIVE_SHA256, contact_pass=all(s['paired']['passed'] for s in stations),
                  gait='BLOCKED', movement='NOT VERIFIED', human_approval='PENDING', public_ready=False)
    write_json(folder / 'geometry.json', report)
    write_json(folder / 'capture-plan.json', dict(schema=PROFILE, equipment={m.name: m.rig.wrist for m in mounts},
                                                 cases=[{k: p[k] for k in ('id', 'glb', 'sha256')} for p in parity]))
    write_json(folder / 'parity-samples.json', dict(plan_sha256=sha(folder / 'capture-plan.json'), cases=parity))
    evidence = {**rights, **{name: sha(folder / name) for name in (*COPIED_EVIDENCE, 'motion.json',
                                                                 'capture-plan.json', 'parity-samples.json')}}
    manifest = dict(schema='hand-capabilities/1', station_profile=PROFILE, review_profile=REVIEW_PROFILE,
                    cases=cases, cameraDistance=.36, inputs=sources, rights_files=rights, grip_evidence=evidence,
                    measure_sha256=sha(folder / 'geometry.json'), scope='Static bilateral grip. Loaded gait blocked.')
    write_json(folder / 'manifest.json', manifest)
    digest = sha(folder / 'manifest.json')
    write_json(folder / 'validation.json', measured_validation(report, manifest, digest))
    write_json(folder / 'grip-review-receipt.json', dict(schema=REVIEW_PROFILE, manifest_sha256=digest,
                                                        validation_sha256=sha(folder / 'validation.json')))
    print(f'{folder.name}: manifest SHA-256 {digest}', flush=True)
    return 0 if report['contact_pass'] else 2


def verify(folder, digest):
    archived, anchor, sources = source_evidence()
    verify_file(dict(path='manifest.json', sha256=digest), folder)
    manifest = read(folder / 'manifest.json')
    verify_file(dict(path='geometry.json', sha256=manifest['measure_sha256']), folder)
    report = read(folder / 'geometry.json')
    shared = {name: archived['grip_evidence'][name] for name in (*COPIED_EVIDENCE, *archived['rights_files'])}
    if (report['schema'] != PROFILE or manifest['station_profile'] != PROFILE or
            report['source_manifest_sha256'] != ARCHIVE_SHA256 or
            manifest['inputs'] != sources or report['sources'] != sources or
            manifest['rights_files'] != archived['rights_files'] or report['rights'] != archived['rights_files'] or
            manifest['grip_evidence'] != {**shared, **{name: manifest['grip_evidence'][name]
                                                      for name in ('motion.json', 'capture-plan.json',
                                                                   'parity-samples.json')}} or
            tuple(s['source_time_s'] for s in report['stations']) != HOLDOUT_TIMES or
            report['contact_pass'] != all(s['paired']['passed'] for s in report['stations']) or
            report['public_ready'] is not False or report['gait'] != 'BLOCKED' or
            report['movement'] != 'NOT VERIFIED' or report['human_approval'] != 'PENDING'):
        raise ValueError('Holdout receipt disagrees with the sealed source or static scope')
    for name, expected in manifest['grip_evidence'].items():
        verify_file(dict(path=name, sha256=expected), folder)
    plan = read(folder / 'capture-plan.json')
    parity = read(folder / 'parity-samples.json')
    expected_cases = []
    for station in report['stations']:
        for kind in ('control', 'paired'):
            row = station[kind]
            prefix = f'{kind}-{round(station["source_time_s"] * 1000):04d}ms'
            if row['glb'] != prefix + '.glb':
                raise ValueError('Holdout measurements must name their exact held GLBs')
            expected_cases.append(dict(id=prefix, glb=row['glb'], sha256=row['glb_sha256']))
    viewer = [dict(row, id=row['id'] + '-' + side.lower()) for row in expected_cases for side in SIDES]
    tool_parents = {TOOL[side]: anchor['sides'][side]['wrist'] for side in SIDES}
    if (read(folder / 'motion.json') != motion_record(anchor) or
            plan != dict(schema=PROFILE, equipment=tool_parents, cases=expected_cases) or
            parity['plan_sha256'] != sha(folder / 'capture-plan.json') or
            [{k: case[k] for k in ('id', 'glb', 'sha256')} for case in parity['cases']] != expected_cases or
            [{k: case[k] for k in ('id', 'glb', 'sha256')} for case in manifest['cases']] != viewer):
        raise ValueError('Holdout motion, consumer samples or viewer cases disagree with the measured stations')
    for case in manifest['cases']:
        verify_file(dict(path=case['glb'], sha256=case['sha256']), folder)
    for case in parity['cases']:
        (sample,) = case['samples']
        if sample['time'] != 0. or sample['equipment_instances'].keys() != tool_parents.keys():
            raise ValueError('Expected a static consumer sample with both dumbbells')
        for fields in (sample, *sample['equipment_instances'].values()):
            verify_file(dict(path=fields['surface'], sha256=fields['sha256']), folder)
    receipt = dict(schema=REVIEW_PROFILE, manifest_sha256=digest, validation_sha256=sha(folder / 'validation.json'))
    if (read(folder / 'validation.json') != measured_validation(report, manifest, digest) or
            read(folder / 'grip-review-receipt.json') != receipt):
        raise ValueError('Holdout viewer verdict differs from its measured receipt')
    print(f'{folder.name}: verified static contact={report["contact_pass"]}; loaded gait BLOCKED', flush=True)
    return 0 if report['contact_pass'] else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--verify-sha256', help='Verify an existing run against its expected manifest SHA-256')
    args = parser.parse_args()
    if not re.fullmatch(r'carry-neutral-holdout-[a-z0-9]+(?:-[a-z0-9]+)*', args.run):
        parser.error('Expected a carry-neutral-holdout-* run name')
    folder = output_path(args.run)
    return verify(folder, args.verify_sha256) if args.verify_sha256 else build(folder)


if __name__ == '__main__':
    raise SystemExit(main())
