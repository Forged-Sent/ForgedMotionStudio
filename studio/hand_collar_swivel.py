"""Transport the qualified forearm collar and axillary lattice through a fixed-wrist swivel."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import linprog, lsq_linear
from scipy.sparse import coo_matrix, csr_matrix, eye, hstack, vstack
from scipy.spatial.transform import Rotation

from hand_arm_lattice_build import set_local
from hand_arm_swivel import TIMES, audit_arc, descendants, encode
from hand_axillary_check import ArmShell, record_once, verified_consumers, viewer_record
from hand_axillary_support import PARENT, corner_derivative, signed_gradient
from hand_capabilities import digest, output_path
from hand_capabilities_validate import Clip, posed_vertices
from hand_contact_alignment import case_data, static_morphed_body
from hand_elbow_calibration import DISTAL, SHOULDER
from hand_elbow_held_diagnose import ring_distances
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG
from hand_elbow_surface import SurfaceField, read
from hand_forearm_collar import COLLAR, arm_domain, collar_receipt
from hand_grip_motion import PARITY_LIMIT_M
from hand_grip_transport import ELBOW, rigid_frame
from hand_index_feasibility import write_json
from hand_lab_export import add
from hand_upper_limb_support import load_checkpoint
from heatsy_gltf import load, save


DRIVER_KEYS = np.arange(33)/16
CONSUMER_TIMES = {0., .328125, .515625, .828125, 1., 1.171875, 1.484375, 1.671875, 2.}


def qualified_collar(held_run, collar_run):
    folder = output_path(collar_run)
    if read(folder/'collar-readback.json') != collar_receipt(held_run, collar_run):
        raise ValueError('A current full held Gate A is required before driving the collar')
    return folder


def material_fractions(model, source, field, distal, mobile):
    """Follow the original moving mass at the chest; taper through the proximal forearm to the pin."""
    nodes = model['clip'].by_name
    moving = descendants(source, nodes[SHOULDER]) - descendants(source, nodes[DISTAL])
    original = source['data']
    old = original['attributes']
    mass = (old['WEIGHTS_0'] * np.isin(np.array(original['joints'])[old['JOINTS_0']], list(moving))).sum(axis=1)
    rings = ring_distances(field.weld[field.tri], np.unique(field.weld[distal]))[field.weld]
    vertices = np.flatnonzero(mobile)
    elbow = model['world'][nodes[ELBOW]][:3, 3]
    closest = vertices[np.linalg.norm(model['posed'][vertices]-elbow, axis=1).argmin()]
    width = rings[closest]
    if not np.isfinite(width) or width <= 0:
        raise ValueError('Unable to span the material between elbow and pinned collar')
    u = np.clip(rings/width, 0, 1)
    target = mass*u*u*(3-2*u)
    _, first = np.unique(field.weld[vertices], return_index=True)
    representatives = vertices[first]
    data = model['data']
    helpers = [node for node in data['joints'] if model['g']['nodes'][node]['name'].startswith('ArmLattice')]
    if helpers != data['joints'][len(original['joints']):-1]:
        raise ValueError('Unexpected lattice joint order')
    attrs = data['attributes']
    weights = attrs['WEIGHTS_0'][representatives]
    slots = attrs['JOINTS_0'][representatives].astype(int) - len(original['joints'])
    rows, cols = np.where(weights > 0)
    design = coo_matrix((weights[rows, cols], (rows, slots[rows, cols])), shape=(len(first), len(helpers))).toarray()
    fit = lsq_linear(design, target[representatives], bounds=(0., 1.), method='bvls', tol=1e-10)
    if not fit.success:
        raise ValueError(fit.message)
    return helpers, np.clip(fit.x, 0., 1.), dict(welds=len(first), closest_elbow_vertex=int(closest),
            taper_rings=int(width), target_rms=float(np.mean((design@fit.x-target[representatives])**2)**.5))


class SwivelField:
    """Exact chord rotation of each weighted helper contribution, differentiated by swivel fraction."""

    def __init__(self, model, mobile, helpers, axis, direct_world):
        data = static_morphed_body(model['g'], model['b'], model['data'])
        attrs = data['attributes']
        self.axis = axis
        names = model['clip'].by_name
        self.origin = model['world'][names[SHOULDER]][:3, 3]
        self.angle = np.deg2rad(3.)
        self.mobile = np.flatnonzero(mobile)
        per_vertex = attrs['JOINTS_0'][mobile].astype(int)
        lookup = {node:i for i, node in enumerate(helpers)}
        helper_slots = np.array([lookup.get(node, -1) for node in data['joints']])
        mapped = helper_slots[per_vertex]
        self.weights = attrs['WEIGHTS_0'][mobile].astype(float)
        if np.any((mapped < 0) & (self.weights > 0)):
            raise ValueError('Expected only lattice influences inside the material field')
        self.slots = np.maximum(mapped, 0)
        operators = np.array([model['world'][j] for j in data['joints']]) @ data['ibm']
        material = np.c_[attrs['POSITION'][mobile], np.ones(mobile.sum())]
        self.radii = np.einsum('nsij,nj->nsi', operators[per_vertex, :3], material) - self.origin
        world = {**direct_world, names[COLLAR]:model['world'][names[COLLAR]]}
        self.base = posed_vertices(data, world)

    def evaluate(self, fractions, derivative=False):
        rotation = Rotation.from_rotvec((fractions*self.angle)[:, None]*self.axis).as_matrix()
        radii = np.einsum('nsij,nsj->nsi', rotation[self.slots], self.radii)
        points = self.base.copy()
        points[self.mobile] = (self.weights[:, :, None]*(self.origin+radii)).sum(axis=1)
        if not derivative:
            return points
        velocity = self.weights[:, :, None]*self.angle*np.cross(self.axis, radii)
        rows = np.broadcast_to(3*self.mobile[:, None, None]+np.arange(3), velocity.shape)
        columns = np.broadcast_to(self.slots[:, :, None], velocity.shape)
        matrix = coo_matrix((velocity.ravel(), (rows.ravel(), columns.ravel())),
                            shape=(points.size, len(fractions))).tocsr()
        return points, matrix


def constrain_folds(field, shell, start):
    """Minimize the helper adjustment within both fold envelopes and the expanded strain limits."""
    cap = MAX_FOLD_INCREASE_DEG - .35
    edges, rest, _, _ = shell.material
    count = len(start)

    def constraints(points):
        angle = shell.angles(points)
        turn = (angle-shell.parent+180.) % 360. - 180.
        lengths = np.linalg.norm(points[edges[:, 1]]-points[edges[:, 0]], axis=1)
        ratio = lengths/rest
        errors = np.r_[abs(angle)-shell.original-cap, abs(turn)-cap, 100*(.505-ratio), 100*(ratio-1.99)]
        return errors, angle, turn, lengths

    fractions = start.copy()
    history = []
    for _ in range(12):
        points, coordinate_map = field.evaluate(fractions, derivative=True)
        error, angle, turn, lengths = constraints(points)
        violation = float(max(0., error.max()))
        ratio = lengths/rest
        history.append(dict(worst_constraint=violation, max_added_deg=float((abs(angle)-shell.original).max()),
                            max_turn_deg=float(abs(turn).max()), edge_range=[float(ratio.min()), float(ratio.max())]))
        if violation < .01:
            break
        gradient = signed_gradient(points, shell.tri, shell.hinges, shell.common)
        fold = corner_derivative(shell.tri[shell.hinges].reshape(-1, 6), gradient, len(points)) @ coordinate_map
        unit = (points[edges[:, 1]]-points[edges[:, 0]])/(lengths*rest)[:, None]
        stretch = corner_derivative(edges, np.stack((-unit, unit), axis=1), len(points)) @ coordinate_map
        jac = vstack((fold.multiply(np.sign(angle)[:, None]), fold.multiply(np.sign(turn)[:, None]),
                      -100*stretch, 100*stretch)).tocsr()
        # Retain all nearby constraints, including ones that passed at the start of this step.
        active = error > -5.
        limit = hstack((jac[active], csr_matrix((active.sum(), count)), -np.ones((active.sum(), 1))))
        identity = eye(count)
        absolute = hstack((vstack((identity, -identity)), vstack((-identity, -identity)), csr_matrix((2*count, 1))))
        result = linprog(np.r_[np.zeros(count), np.full(count, .001), 1.],
                         A_ub=vstack((limit, absolute)), b_ub=np.r_[-error[active], np.zeros(2*count)],
                         bounds=list(zip(np.maximum(-.25, -fractions), np.minimum(.25, 1-fractions)))
                                + [(0., None)]*(count+1), method='highs')
        if not result.success:
            raise ValueError(result.message)
        options = [np.clip(fractions+scale*result.x[:count], 0, 1) for scale in (1., .5, .25, .125)]
        values = [max(0., constraints(field.evaluate(option))[0].max()) for option in options]
        if min(values) >= violation-1e-6:
            break
        fractions = options[int(np.argmin(values))]
    return fractions, history


def driven_world(model, clip, time, axis, nodes, fractions):
    world = {node:np.asarray(m) for node, m in clip.world(time).items()}
    root = model['clip'].by_name[SHOULDER]
    origin = model['world'][root][:3, 3]
    relative = rigid_frame(world[root])[:3, :3] @ rigid_frame(model['world'][root])[:3, :3].T
    angle = Rotation.from_matrix(relative).as_rotvec() @ axis
    rotations = Rotation.from_rotvec((angle*fractions)[:, None]*axis).as_matrix()
    for node, rotation in zip(nodes, rotations):
        target = model['world'][node].copy()
        target[:3, 3] = origin + rotation @ (target[:3, 3]-origin)
        target[:3, :3] = rotation @ target[:3, :3]
        world[node] = target
    return world


def export(model, path, direct, axis, helpers, fractions):
    doc, blob = deepcopy(direct.gltf), bytearray(direct.blob)
    animation, = doc['animations']
    animation['name'] = 'FixedWristCollarSwivelStudy'
    time_index = add(doc, blob, DRIVER_KEYS, 'SCALAR')
    names = model['clip'].by_name
    nodes = [*helpers, names[COLLAR]]
    drivers = np.r_[fractions, 0.]
    poses = [driven_world(model, direct, t, axis, nodes, drivers) for t in DRIVER_KEYS]
    for node in nodes:
        parent = model['clip'].parent[node]
        locals_ = []
        for world in poses:
            local = {}
            set_local(local, world[parent], world[node])
            locals_.append(local)
        for key, kind in [('rotation', 'VEC4'), ('translation', 'VEC3')]:
            values = np.array([p[key] for p in locals_])
            # A quaternion and its negative represent the same frame.
            if key == 'rotation':
                for i in range(1, len(values)):
                    if values[i] @ values[i-1] < 0:
                        values[i] *= -1
            if np.max(abs(values-values[0])) < 1e-9:
                continue
            sampler = len(animation['samplers'])
            animation['samplers'].append(dict(input=time_index, output=add(doc, blob, values, kind), interpolation='LINEAR'))
            animation['channels'].append(dict(sampler=sampler, target=dict(node=node, path=key)))
    save(path, doc, blob)
    gltf, binary = load(path)
    if not binary.startswith(model['b']) or gltf['nodes'] != model['g']['nodes'] or gltf['skins'] != model['g']['skins']:
        raise ValueError('The motion export changed the qualified static rig')
    clip = Clip(gltf, binary)
    return clip


def build(held_run, collar_run, fresh_run):
    seed = qualified_collar(held_run, collar_run)
    folder = output_path(fresh_run)
    folder.mkdir()
    model = case_data(seed/'held.glb')
    field = SurfaceField()
    source, _, witnesses = load_checkpoint()
    lattice = case_data(output_path(held_run)/'held.glb')
    mask, distal, mobile = arm_domain(field, source, witnesses, lattice)
    helpers, start, fit = material_fractions(model, source, field, distal, mobile)
    with TemporaryDirectory(dir=folder) as tmp:
        direct, axis = encode(model, Path(tmp)/'original-drivers.glb')
    peak = {i:np.asarray(m) for i, m in direct.world(1.).items()}
    material = SwivelField(model, mobile, helpers, axis, peak)
    shell = ArmShell(field, mask, source, case_data(PARENT/'held.glb'), model)
    fractions, fit['steps'] = constrain_folds(material, shell, start)
    clip = export(model, folder/'swivel.glb', direct, axis, helpers, fractions)
    data = static_morphed_body(model['g'], model['b'], model['data'])
    positions = posed_vertices(data, clip.world(1.))
    error = float(np.linalg.norm(positions-material.evaluate(fractions), axis=1).max())
    if error >= PARITY_LIMIT_M:
        raise ValueError(f'Decoded peak differs from the constrained material field by {error} m')
    fit.update(initial_fractions=start.tolist(), fractions=fractions.tolist(), axis=axis.tolist(),
               asset_sha256=digest(folder/'swivel.glb'), collar_readback_sha256=digest(seed/'collar-readback.json'),
               peak_position_error_m=error, channels=len(clip.gltf['animations'][0]['channels']))
    write_json(folder/'drivers.json', fit)
    shutil.copytree(seed/'licenses', folder/'licenses')
    for name in ('ATTRIBUTION.md', 'held.glb'):
        shutil.copyfile(seed/name, folder/name)
    print('Material field', fit['steps'], 'GLB error', error, flush=True)


def audit(held_run, collar_run, run_name):
    seed = qualified_collar(held_run, collar_run)
    folder = output_path(run_name)
    fit = read(folder/'drivers.json')
    if (digest(folder/'swivel.glb') != fit['asset_sha256'] or digest(folder/'held.glb') != digest(seed/'held.glb')
            or digest(seed/'collar-readback.json') != fit['collar_readback_sha256']):
        raise ValueError('The motion or static qualification changed')
    source, _, witnesses = load_checkpoint()
    field = SurfaceField()
    mask, distal, _ = arm_domain(field, source, witnesses, case_data(output_path(held_run)/'held.glb'))
    return audit_arc(seed, folder, case_data(seed/'held.glb'), Clip(*load(folder/'swivel.glb')), np.array(fit['axis']),
                     field, source, case_data(PARENT/'held.glb'), witnesses, mask, distal,
                     receipt='collar-readback.json', parity_times=CONSUMER_TIMES)


def elbow_skin_motion(model, source, clip):
    """Measure a held-space elbow patch selected on the original rig before it moves."""
    slot = model['clip'].by_name[ELBOW]
    origin = model['world'][slot][:3, 3]
    data = source['data']
    attrs = data['attributes']
    arm = np.array([n.endswith('.L') and n.startswith(('upperarm', 'lowerarm')) for n in data['names']])
    mass = (arm[attrs['JOINTS_0']]*attrs['WEIGHTS_0']).sum(axis=1)
    _, first = np.unique(np.round(attrs['POSITION'], 7), axis=0, return_index=True)
    within = np.linalg.norm(model['posed'][first]-origin, axis=1) <= .045
    patch = first[within & (mass[first] >= .5)]
    world = {j:np.asarray(m) for j, m in clip.world(1.).items()}
    displacement = world[slot][:3, 3] - origin
    travel = np.linalg.norm(displacement)
    if not len(patch) or travel <= .001:
        raise ValueError('Missing moving elbow or original material witnesses')
    material = static_morphed_body(model['g'], model['b'], model['data'])
    shift = posed_vertices(material, world)[patch] - model['posed'][patch]
    along = shift @ (displacement/travel)
    return dict(vertex_ids=patch.tolist(), elbow_m=float(travel), min_projected_m=float(along.min()),
                median_projected_m=float(np.median(along)), max_projected_m=float(along.max()),
                over_half_joint_travel=int((along > travel/2).sum()), passed=bool(np.median(along) > travel/2))


def decision(held_run, collar_run, run_name):
    seed = qualified_collar(held_run, collar_run)
    folder = output_path(run_name)
    result = read(folder/'swivel.json')
    fit = read(folder/'drivers.json')
    if (result['arc_sha256'] != fit['asset_sha256'] or result['arc_sha256'] != digest(folder/'swivel.glb')
            or result['held_sha256'] != digest(folder/'held.glb') or result['held_sha256'] != digest(seed/'held.glb')
            or result['held_readback_sha256'] != digest(seed/'collar-readback.json')
            or fit['collar_readback_sha256'] != result['held_readback_sha256']):
        raise ValueError('Motion geometry receipt does not identify the delivered rig')
    evidence = verified_consumers(folder, {'control':'held.glb', 'swivel':'swivel.glb'})
    parity = read(folder/'parity-samples.json')
    times = {r['id']:[s['time'] for s in r['samples']] for r in parity['cases']}
    if times != {'control':[0.], 'swivel':sorted(CONSUMER_TIMES)}:
        raise ValueError('Consumer readback must cover the held, peak, return and interpolated arm poses')
    passed = all(result['poses'][s['pose']]['passed'] for s in result['samples'])
    if ([r['time_s'] for r in result['samples']] != TIMES.tolist() or
            passed != (result['geometry_status'] == 'PASS')):
        raise ValueError('Incomplete sampled swivel decision')
    for name in ('drivers.json', 'swivel.json'):
        evidence[name] = digest(folder/name)
    source, _, _ = load_checkpoint()
    tissue = elbow_skin_motion(case_data(seed/'held.glb'), source, Clip(*load(folder/'swivel.glb')))
    passed = passed and tissue['passed']
    record_once(folder/'decision.json', dict(technical_status='PASS' if passed else 'PARTIAL',
                arc_sha256=result['arc_sha256'], evidence=evidence, elbow_skin=tissue, human_review='pending',
                scope='Sampled two-second three-degree diagnostic on the qualified held grip.'))
    viewer_record(folder, {'control':(True, 'qualified static hold'),
                           'swivel':(passed, 'sampled fixed-wrist arm geometry and consumer parity')},
                  {**evidence, 'decision.json':digest(folder/'decision.json')})
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'audit', 'decision'))
    parser.add_argument('held_run')
    parser.add_argument('collar_run')
    parser.add_argument('motion_run')
    args = parser.parse_args()
    commands = {'build':build, 'audit':audit, 'decision':decision}
    result = commands[args.command](args.held_run, args.collar_run, args.motion_run)
    raise SystemExit(2 if result is False else 0)
