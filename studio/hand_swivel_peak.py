"""Test material-driven arm helpers at the same 3-degree fixed-wrist endpoint."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import lsq_linear
from scipy.sparse import coo_matrix
from scipy.spatial.transform import Rotation

from hand_arm_lattice_build import set_local
from hand_arm_swivel import descendants, encode, write_probe_manifest
from hand_axillary_check import ArmShell, HELD_SHA, qualified
from hand_axillary_support import PARENT
from hand_capabilities import digest, output_path
from hand_capabilities_validate import posed_vertices
from hand_contact_alignment import case_data, static_morphed_body
from hand_elbow_calibration import DISTAL, SHOULDER, measure
from hand_elbow_surface import PRIOR, SurfaceField, read
from hand_grip_motion import PARITY_LIMIT_M
from hand_index_feasibility import write_json
from hand_upper_limb_reference import support
from hand_upper_limb_support import load_checkpoint
from heatsy_gltf import save


def peak(held_run, run_name):
    seed = qualified(held_run)
    model = case_data(seed/'held.glb')
    source, _, witnesses = load_checkpoint()
    parent = case_data(PARENT/'held.glb')
    field = SurfaceField()
    index, _, distal = support(field, source, witnesses)
    data, rest = model['data'], source['data']
    names = model['clip'].by_name
    rotating = descendants(model, names[SHOULDER]) - descendants(model, names[DISTAL])
    attrs = rest['attributes']
    members = np.isin(np.array(rest['joints'])[attrs['JOINTS_0']], list(rotating))
    mass = (members*attrs['WEIGHTS_0']).sum(axis=1)
    _, first = np.unique(field.weld[index >= 0], return_index=True)
    vertices = np.flatnonzero(index >= 0)[first]
    attrs = data['attributes']
    columns = attrs['JOINTS_0'][vertices].astype(int) - len(rest['joints'])
    weights = attrs['WEIGHTS_0'][vertices].astype(float)
    rows, slots = np.where(weights > 0)
    helpers = data['joints'][len(rest['joints']):]
    W = coo_matrix((weights[rows, slots], (rows, columns[rows, slots])), shape=(len(vertices), len(helpers))).tocsr()
    fit = lsq_linear(W.toarray(), mass[vertices], bounds=(0., 1.), method='bvls', tol=1e-10)
    if not fit.success or not np.isfinite(fit.x).all():
        raise ValueError(f'Unable to fit helper swivel fractions: {fit.message}')

    folder = output_path(run_name)
    folder.mkdir()
    with TemporaryDirectory(dir=folder) as tmp:
        clip, axis = encode(model, Path(tmp)/'direct.glb')
    world = {i:np.array(m) for i, m in clip.world(1.).items()}
    doc = deepcopy(model['g'])
    for node in (names[SHOULDER], names[DISTAL]):
        doc['nodes'][node]['rotation'] = list(clip.local(node, 1.)[1])
    origin = model['world'][names[SHOULDER]][:3, 3]
    for node, fraction in zip(helpers, fit.x):
        r = Rotation.from_rotvec(axis*fraction*np.deg2rad(3.)).as_matrix()
        target = model['world'][node].copy()
        target[:3, 3] = origin + r @ (target[:3, 3]-origin)
        target[:3, :3] = r @ target[:3, :3]
        set_local(doc['nodes'][node], world[model['clip'].parent[node]], target)
        world[node] = target
    save(folder/'peak.glb', doc, model['b'])
    actual = case_data(folder/'peak.glb')
    if actual['b'] != model['b']:
        raise ValueError('Peak control changed the original binary payload')
    material = static_morphed_body(model['g'], model['b'], data)
    points = posed_vertices(material, world)
    error = float(np.linalg.norm(points-actual['posed'], axis=1).max())
    if error >= PARITY_LIMIT_M:
        raise ValueError('Material driver failed its pre-export position expectation')
    nodes = np.array(data['joints'])[attrs['JOINTS_0']]
    changed = ((attrs['WEIGHTS_0'] > 0) & np.isin(nodes, list(rotating))).any(axis=1) | (index >= 0)
    shell = ArmShell(field, np.isin(field.weld, np.unique(field.weld[changed])), source, parent, model)
    geometry = shell.measure(actual['posed'], actual['world'])
    metrics = measure(field.study, actual, read(PRIOR/'diagnosis.json'))
    shift = np.linalg.norm(actual['posed']-model['posed'], axis=1)
    v = int(np.flatnonzero(distal)[shift[distal].argmax()])
    fractions = {n:float(w) for n, w in zip(np.array(data['names'])[attrs['JOINTS_0'][v]], attrs['WEIGHTS_0'][v]) if w}
    # With no helper influence the entire moving contribution undergoes one
    # chord rotation. Its perpendicular radius determines the unavoidable slip.
    slots = attrs['JOINTS_0'][v].astype(int)
    joint_ids = np.asarray(data['joints'])[slots]
    masses = attrs['WEIGHTS_0'][v]
    if np.isin(joint_ids[masses > 0], helpers).any():
        raise ValueError('Cannot establish a helper-independent distal witness')
    rest_point = np.r_[material['attributes']['POSITION'][v], 1.]
    held_points = (np.array([model['world'][j] for j in joint_ids]) @ data['ibm'][slots] @ rest_point)[:, :3]
    radius_vector = (masses*np.isin(joint_ids, list(rotating))) @ (held_points-origin)
    weighted_radius = np.linalg.norm(np.cross(axis, radius_vector))
    predicted = 2*weighted_radius*np.sin(np.deg2rad(3.)/2)
    if abs(predicted-shift[v]) >= PARITY_LIMIT_M or weighted_radius <= PARITY_LIMIT_M:
        raise ValueError('Distal witness disagrees with its rigid chord prediction')
    patches = {key:p['patch_faces'] for key, p in metrics['grip']['contacts'].items()}
    passed = (geometry['passed'] and metrics['full_pass'] and patches == witnesses['six_contact_patches']
              and shift[v] < PARITY_LIMIT_M)
    report = dict(geometry_status='PASS' if passed else 'PARTIAL', held_sha256=HELD_SHA,
                  peak_sha256=digest(folder/'peak.glb'), driver_fractions=fit.x.tolist(),
                  fit_welds=len(vertices), mass_fit_rms=float(np.sqrt(np.mean((W@fit.x - mass[vertices])**2))),
                  peak_decode_error_m=error, shell=geometry, geometry=metrics,
                  distal_vertex=v, distal_displacement_mm=float(1000*shift[v]), distal_influences=fractions,
                  rigid_chord_prediction_mm=float(1000*predicted),
                  nominal_angle_at_distal_limit_deg=float(np.rad2deg(2*np.arcsin(PARITY_LIMIT_M/(2*weighted_radius)))),
                  human_review='pending', scope='One static 3-degree endpoint of the material-driven alternative.')
    write_json(folder/'peak.json', report)
    shutil.copytree(seed/'licenses', folder/'licenses')
    shutil.copyfile(seed/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    shutil.copyfile(seed/'held.glb', folder/'held.glb')
    entry = dict(id='material-peak', name='Material-driven 3-degree endpoint', glb='peak.glb',
                 sha256=report['peak_sha256'], notes='Static endpoint experiment. Geometry '+report['geometry_status']+'.')
    write_probe_manifest(seed, folder, model, entry, [(0., world, points)], field.study.grip)
    print(report['geometry_status'], 'added fold', geometry['max_added_fold_deg'], 'distal mm', report['distal_displacement_mm'])
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('held_run')
    parser.add_argument('fresh_run')
    args = parser.parse_args()
    raise SystemExit(0 if peak(args.held_run, args.fresh_run) else 2)
