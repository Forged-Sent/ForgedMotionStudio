"""A held upper-body corrective for the two private Walk stride controls.

The shoulder-to-chest pose must be static. A different pose or moving arm
needs a different solve. Neither the original skin nor a joint is edited.
"""

from hashlib import sha256

import numpy as np
from scipy.sparse import eye
from scipy.sparse.linalg import spsolve

from athlete_grip_reference import skin_primitive
from hand_reusable import smooth_normals
from heatsy_gltf import accessor
from motion_clip_corrective import operators_at
from motion_clip_crease import unit
from motion_clip_flank import laplacian, patch, solve_patch, surface_domain, transport
from motion_clip_strain import norm
from motion_clips import encoded
from squat_portable import require


def masks(skin):
    """Use the existing flank bounds, excluding low ribs, face and elbow."""
    weld, left = patch(skin, 'L')
    _, right = patch(skin, 'R')
    a = skin['attributes']
    # Six neck points have a minor jaw influence. Fixing them separately
    # from the rest of the neck leaves a sharp fold at the boundary.
    allowed = ('spine', 'neck', 'breast', 'clavicle', 'shoulder', 'upperarm')
    proximal = np.array([n.startswith(allowed) for n in skin['names']])
    torso = (proximal[a['JOINTS_0']] * a['WEIGHTS_0']).sum(axis=1) > .85
    free = (left | right) & (a['POSITION'][:, 1] > 1.16) & torso
    # Smooth normals need the other corners of each moved face, including
    # UV duplicates. Include the next ring when proving the pose is fixed.
    tri = skin['tri']

    def ring(mask):
        return np.isin(weld, weld[tri[mask[tri].any(axis=1)]])

    shade = ring(free) & torso
    return weld, free, shade, ring(shade)


def station(clip, skin, support):
    """Prove a common animated ancestor from the graph, even between keys."""
    anchor = clip.by_name['spine05']
    a = skin['attributes']
    slots = np.unique(a['JOINTS_0'][support][a['WEIGHTS_0'][support] > 0])
    paths = {}
    for slot in slots:
        node = skin['joints'][slot]
        while node != anchor and node not in paths:
            require(node in clip.parent and node not in clip.tracks, 'Upper pose is not held')
            paths[node] = clip.nodes[node]
            node = clip.parent[node]
    # The common parent may translate and rotate. Retain the original
    # packed non-unit scales in the signature. The residual anisotropy
    # remains subject to full-stride measurement.
    while True:
        require('scale' not in clip.tracks.get(anchor, {}) and 'matrix' not in clip.nodes[anchor]
                and min(clip.nodes[anchor].get('scale', [1.])) > 0., 'Invalid carry ancestor')
        paths[anchor] = {k: v for k, v in clip.nodes[anchor].items() if k not in clip.tracks.get(anchor, {})}
        if anchor not in clip.parent:
            break
        anchor = clip.parent[anchor]
    index, mesh, primitive = skin_primitive(clip.gltf)
    require('weights' not in clip.nodes[index] and 'weights' not in clip.tracks.get(index, {})
            and mesh['weights'] == [1., 1.]
            and mesh['extras']['targetNames'] == ['RegisteredNeutral.L', 'RegisteredNeutral.R']
            and len(primitive['targets']) == 2, 'Expected both static hands')
    for target in primitive['targets']:
        for channel in ('POSITION', 'NORMAL'):
            require(not accessor(clip.gltf, clip.blob, target[channel])[support].any(),
                    'Hand target overlaps upper field')
    return sha256(encoded(paths)).hexdigest()


def gradient_step(domain, center, linear):
    """Recover edge vectors without the spatial derivative of the weights.

    Use one blend at each edge midpoint. These vectors need not integrate
    to a surface, so solve for the nearest compatible displacements, with
    the boundary fixed. The diagonal limits propagation far from a crease.
    """
    rows, free, bind, _, edges, lengths = domain
    u, v = edges.T
    mean = (linear[u] + linear[v]) * .5
    wanted = np.einsum('nij,nj->ni', mean, bind[u] - bind[v])
    residual = (wanted - (center[u] - center[v])) * (10. / lengths[:, None])**2
    rhs = np.zeros_like(bind)
    np.add.at(rhs, u, residual)
    np.add.at(rhs, v, -residual)
    system = laplacian(len(rows), edges, lengths)[free][:, free] + .2 * eye(free.sum())
    correction = np.zeros_like(bind)
    correction[free] = spsolve(system, rhs[free])
    require(np.isfinite(correction).all(), 'Nonfinite upper displacement')
    return correction


def fit(clip, skin):
    """One pose, one welded field. Fit never reads the shorter stride."""
    weld, active, shade, support = masks(skin)
    pose = station(clip, skin, support)
    domain = surface_domain(skin, weld, active)
    rows, free = domain[:2]
    center, linear = transport(skin, rows, operators_at(clip, skin, [0.]))
    delta = gradient_step(domain, center[0], linear[0])
    # Mean transport can leave a local kink. Restore signed area and
    # adjacent normal constraints against the same transported bind frame.
    refined = solve_patch('held', domain, center + delta, linear, np.ones((1, 1)), bind_linear=linear)
    offsets = np.linalg.solve(linear[0], delta[..., None])[..., 0] + refined[:, 0]
    displacement = np.zeros_like(skin['attributes']['POSITION'])
    displacement[rows] = offsets * .001
    shading = normal_delta(clip, skin, weld, shade, displacement[weld])
    return dict(station_sha256=pose, rows=rows[free].tolist(),
                offsets_m=displacement[rows[free]].tolist(), normals=shading.tolist())


def normal_delta(clip, skin, weld, shade, delta):
    """Pull back the corrected posed normals through the actual skin blend."""
    center, linear = transport(skin, np.arange(len(weld)), operators_at(clip, skin, [0.]))
    xyz = center[0] * .001 + np.einsum('nij,nj->ni', linear[0], delta)
    desired = smooth_normals(xyz, skin['tri'], weld)[shade]
    pulled = np.linalg.solve(linear[0, shade], desired[..., None])[..., 0]
    return (unit(pulled) - skin['attributes']['NORMAL'][shade]).astype('<f4')


def target(clip, skin, field):
    """Expand the same stored positions and normals for either stride."""
    weld, active, shade, support = masks(skin)
    require(station(clip, skin, support) == field['station_sha256'], 'Different held pose')
    rows = np.unique(weld[active])
    values = np.asarray(field['offsets_m'], float)
    require(np.array_equal(rows, field['rows']) and values.shape == (len(rows), 3)
            and np.isfinite(values).all() and norm(values).max() <= .022, 'Invalid upper field')
    a = skin['attributes']
    delta = np.zeros_like(a['POSITION'], dtype=float)
    delta[rows] = values
    delta = delta[weld]
    require(not delta[~active].any(), 'Unexpected upper support')
    normals = np.asarray(field['normals'], float)
    require(normals.shape == (shade.sum(), 3) and np.isfinite(normals).all()
            and np.max(abs(norm(a['NORMAL'][shade] + normals) - 1.)) < 1e-6, 'Invalid upper normals')
    shading = np.zeros_like(delta)
    shading[shade] = normals
    return dict(POSITION=delta.astype('<f4'), NORMAL=shading.astype('<f4'))
