"""Give the fixed forearm collar its own skin driver on the qualified axillary hold."""

import argparse
from copy import deepcopy
import shutil

import numpy as np

from hand_arm_swivel import descendants
from hand_axillary_check import ArmShell, HELD_SHA, qualified, record_once, verified_consumers, viewer_record
from hand_axillary_support import PARENT
from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data
from hand_coupled_grip_ik import skinned_mesh
from hand_elbow_calibration import DISTAL, SHOULDER, measure
from hand_elbow_surface import PRIOR, SurfaceField, read
from hand_elbow_surface_trial import hits
from hand_grip_motion import parity_samples
from hand_grip_transport import ELBOW
from hand_index_feasibility import write_json
from hand_lab_export import add
from hand_upper_limb_reference import support
from hand_upper_limb_support import load_checkpoint
from heatsy_gltf import load, save


COLLAR = 'ForearmCollar.L'


def arm_domain(field, original, witnesses, lattice):
    """Keep the historical moving scope even when its mixed distal rows become stationary."""
    support_ids, _, distal = support(field, original, witnesses)
    names = lattice['clip'].by_name
    rotating = descendants(lattice, names[SHOULDER]) - descendants(lattice, names[DISTAL])
    data = lattice['data']
    attrs = data['attributes']
    nodes = np.asarray(data['joints'])[attrs['JOINTS_0']]
    moving = ((attrs['WEIGHTS_0'] > 0) & np.isin(nodes, list(rotating))).any(axis=1)
    mask = np.isin(field.weld, np.unique(field.weld[moving | (support_ids >= 0)]))
    return mask, distal, support_ids >= 0


def collar_asset(parent, distal):
    """Copy the proximal skin operator exactly, including its inverse bind and local frame."""
    data = parent['data']
    slot = data['names'].index(ELBOW)
    node = data['joints'][slot]
    doc, binary = deepcopy(parent['g']), bytearray(parent['b'])
    skin, = doc['skins']
    indices = data['attributes']['JOINTS_0'].copy()
    replace = (indices == slot) & (data['attributes']['WEIGHTS_0'] > 0)
    if not replace.any() or replace[~distal].any():
        raise ValueError('Expected proximal forearm slots only on the fixed distal collar')
    indices[replace] = len(skin['joints'])
    attrs = skinned_mesh(doc)['primitives'][0]['attributes']
    attrs['JOINTS_0'] = add(doc, binary, indices, 'VEC4', 5123)
    copy = {k:v for k, v in doc['nodes'][node].items() if k in ('translation', 'rotation', 'scale')}
    copy['name'] = COLLAR
    driver = len(doc['nodes'])
    doc['nodes'].append(copy)
    doc['nodes'][parent['clip'].parent[node]]['children'].append(driver)
    skin['joints'].append(driver)
    binds = np.concatenate((data['ibm'], data['ibm'][slot:slot+1]))
    skin['inverseBindMatrices'] = add(doc, binary, binds.transpose(0, 2, 1), 'MAT4')
    return doc, binary, int(replace.any(axis=1).sum())


def build(held_run, run_name):
    seed = qualified(held_run)
    folder = output_path(run_name)
    folder.mkdir()
    source, _, witnesses = load_checkpoint()
    field = SurfaceField()
    lattice = case_data(seed/'held.glb')
    mask, distal, _ = arm_domain(field, source, witnesses, lattice)
    for name in ('source-bind.glb', 'ATTRIBUTION.md'):
        shutil.copyfile(seed/name, folder/name)
    shutil.copytree(seed/'licenses', folder/'licenses')
    manifest = read(seed/'manifest.json')
    samples, assets = [], {}
    controls = {}
    for item in manifest['cases']:
        name = item['glb']
        parent = lattice if name == 'held.glb' else case_data(seed/name)
        doc, binary, count = collar_asset(parent, distal)
        save(folder/name, doc, binary)
        actual = case_data(folder/name)
        np.testing.assert_array_equal(actual['posed'], parent['posed'])
        driver = actual['clip'].by_name[COLLAR]
        expected_world = {**parent['world'], driver:parent['world'][parent['clip'].by_name[ELBOW]]}
        for node, matrix in expected_world.items():
            np.testing.assert_array_equal(actual['world'][node], matrix)
        item['sha256'] = assets[name] = digest(folder/name)
        controls[name] = digest(seed/name)
        row = parity_samples(folder, item, [(0., expected_world, parent['posed'])], field.study.grip)
        row['samples'][0]['joints'] = {n:expected_world[j][:3, 3].tolist()
                                      for n, j in zip(actual['data']['names'], actual['data']['joints'])}
        samples.append(row)
        if name == 'held.glb':
            held = actual
    write_json(folder/'manifest.json', manifest)
    write_json(folder/'parity-samples.json', dict(manifest_sha256=digest(folder/'manifest.json'), cases=samples))
    parent = case_data(PARENT/'held.glb')
    shell = ArmShell(field, mask, source, parent, held).measure(held['posed'], held['world'])
    metrics = measure(field.study, held, read(PRIOR/'diagnosis.json'))
    raw, _ = hits(held['posed'], field.tri, field.pairs)
    patches = {k:r['patch_faces'] for k, r in metrics['grip']['contacts'].items()}
    passed = shell['passed'] and metrics['full_pass'] and not len(raw) and patches == witnesses['six_contact_patches']
    report = dict(geometry_pass=bool(passed), assets=assets, parent_assets=controls,
                  held_readback_sha256=digest(seed/'held-readback.json'), replaced_rows=count,
                  distal_vertices=int(distal.sum()), bind_and_held_identical_positions=True,
                  original_joints=len(lattice['data']['joints']), new_joint=COLLAR, shell=shell,
                  historical_raw=raw.tolist(), geometry=metrics, human_review='pending')
    write_json(folder/'collar.json', report)
    print('Static geometry', passed, 'rebound rows', count, 'added fold', shell['max_added_fold_deg'])
    return passed


def collar_receipt(held_run, run_name):
    seed, folder = qualified(held_run), output_path(run_name)
    report = read(folder/'collar.json')
    assets = {f:digest(folder/f) for f in ('held.glb', 'bind.glb')}
    if (not report['geometry_pass'] or report['held_readback_sha256'] != digest(seed/'held-readback.json')
            or report['assets'] != assets or digest(folder/'source-bind.glb') != digest(seed/'source-bind.glb')
            or report['parent_assets'] != {name:digest(seed/name) for name in assets}):
        raise ValueError('Missing or mismatched qualified forearm collar geometry')
    # Match the actual static rigs to the qualified inputs, including all four weights,
    # duplicate bind, shader normals, morphs and the new joint's parent and local frame.
    source, _, witnesses = load_checkpoint()
    _, _, distal = support(SurfaceField(), source, witnesses)
    for name in assets:
        expected, blob, _ = collar_asset(case_data(seed/name), distal)
        expected['buffers'] = [{'byteLength':len(blob)}]
        document, binary = load(folder/name)
        if document != expected or binary != blob:
            raise ValueError(f'Unexpected forearm collar material or rig in {name}')
    return dict(status='PASS', parent=HELD_SHA, assets=assets, geometry_sha256=digest(folder/'collar.json'),
                consumers=verified_consumers(folder), human_review='pending')


def qualify(held_run, run_name):
    folder = output_path(run_name)
    record_once(folder/'collar-readback.json', collar_receipt(held_run, run_name))
    viewer_record(folder, {'control':(True, 'qualified hold with separate forearm collar'),
                           'bind':(True, 'neutral bind correspondence')},
                  {'collar-readback.json':digest(folder/'collar-readback.json')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'qualify'))
    parser.add_argument('held_run')
    parser.add_argument('fresh_run')
    args = parser.parse_args()
    if args.command == 'build':
        raise SystemExit(0 if build(args.held_run, args.fresh_run) else 2)
    qualify(args.held_run, args.fresh_run)
