"""Encode the single rejected static reference for local importer measurements."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil

import numpy as np

from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data
from hand_coupled_grip_ik import skinned_mesh
from hand_elbow_calibration import measure
from hand_elbow_surface import PRIOR, SurfaceField, read
from hand_elbow_surface_trial import hits
from hand_grip_motion import PARITY_LIMIT_M, parity_samples
from hand_index_feasibility import write_json
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_upper_limb_reference import probe_pairs, support
from hand_upper_limb_support import CHECKPOINT, JOINT_SHA, load_checkpoint
from heatsy_gltf import save


def encode(source_run, export_run):
    case, _, witnesses = load_checkpoint()
    source = output_path(source_run)
    report = read(source/'endpoint.json')
    raw = source/'raw-world-m.npy'
    if (report['geometric_gate'] is not False or report['checkpoint_sha256'] != JOINT_SHA
            or digest(raw) != report['raw_world_sha256']):
        raise ValueError('Expected the measured, rejected static study')
    q = np.load(raw, allow_pickle=False)
    p = case['posed']
    if q.shape != p.shape or not np.isfinite(q).all():
        raise ValueError('Invalid raw body surface')
    field = SurfaceField()
    index, _, distal = support(field, case, witnesses)
    np.testing.assert_array_equal(q[index < 0], p[index < 0])
    folder = output_path(export_run)
    folder.mkdir()
    for name in ('ATTRIBUTION.md', 'licenses'):
        src = CHECKPOINT/name
        (shutil.copytree if src.is_dir() else shutil.copyfile)(src, folder/name)
    doc, binary = deepcopy(case['g']), bytearray(case['b'])
    mesh = skinned_mesh(doc)
    if doc.get('animations') or 'weights' in next(n for n in doc['nodes'] if 'skin' in n):
        raise ValueError('Expected a static checkpoint with mesh-level weights')
    linear = skin_linear(case['data'], case['world'])
    normal_delta = smooth_normals(q, field.tri, field.weld)-smooth_normals(p, field.tri, field.weld)
    target = {}
    hand = np.unique(np.concatenate(list(field.study.contact_ids.values())))
    for key, delta in [('POSITION', q-p), ('NORMAL', normal_delta)]:
        selected = np.linalg.norm(delta, axis=1) > 1e-12
        if selected[hand].any() or (key == 'POSITION' and selected[distal].any()):
            raise ValueError('Reference target reaches a pinned region')
        if np.linalg.svd(linear[selected], compute_uv=False).min() < .05:
            raise ValueError('Ill-conditioned skin operator')
        local = np.zeros_like(q)
        local[selected] = np.linalg.solve(linear[selected], delta[selected, :, None])[..., 0]
        target[key] = sparse(doc, binary, local)
    mesh['primitives'][0]['targets'].append(target)
    mesh['weights'].append(1.)
    mesh['extras']['targetNames'].append('RejectedHeldUpperLimbDiagnostic')
    path = folder/'rejected.glb'
    save(path, doc, binary)
    decoded = case_data(path)
    if not decoded['b'].startswith(case['b']) or decoded['g']['nodes'] != case['g']['nodes']:
        raise ValueError('Inherited binary data or node transforms changed')
    error = np.linalg.norm(decoded['posed']-q, axis=1).max()
    np.testing.assert_array_equal(decoded['posed'][index < 0], p[index < 0])
    pairs = probe_pairs(field, decoded['posed'], index >= 0, .00075)
    proper, qualified = hits(decoded['posed'], field.tri, pairs)
    np.testing.assert_array_equal(proper, report['endpoint_raw'])
    previous = report['qualified_changes']
    np.testing.assert_array_equal(qualified, sorted(previous['persisted']+previous['entered']))
    exact = measure(field.study, decoded, read(PRIOR/'diagnosis.json'))
    if (error >= PARITY_LIMIT_M or exact['full_pass'] or not exact['grip_pass']
            or exact['swivel_boundary']['passed'] or exact['elbow_deformation']['passed']
            or exact['grip']['deformation']['forearm']['passed']):
        raise ValueError('Decoded endpoint differs from the measured decision')
    for name, patch in exact['grip']['contacts'].items():
        if patch['patch_faces'] != witnesses['six_contact_patches'][name]:
            raise ValueError('Verified patch changed')
    manifest = read(CHECKPOINT/'manifest.json')
    entry, = manifest['cases']
    entry.update(name='Rejected static upper-limb reference', glb=path.name, sha256=digest(path),
                 notes='Held Gate A failed. Static importer diagnostic. Movement and human approval pending.')
    write_json(folder/'manifest.json', manifest)
    # Independent expectation is the raw reference, before quantization and GLB decoding.
    sample = parity_samples(folder, entry, [(0., case['world'], q)], field.study.grip)
    write_json(folder/'parity-samples.json', dict(manifest_sha256=digest(folder/'manifest.json'), cases=[sample]))
    write_json(folder/'readback.json', dict(glb_sha256=digest(path), raw_sha256=digest(raw),
               endpoint_sha256=digest(source/'endpoint.json'), script_sha256=digest(Path(__file__)),
               max_world_error_m=float(error), proper=proper.tolist(), qualified=qualified.tolist(),
               geometry=exact, animation_count=0, status='REJECTED'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_run')
    parser.add_argument('export_run')
    args = parser.parse_args()
    encode(args.source_run, args.export_run)
