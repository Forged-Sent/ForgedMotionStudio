"""Transport a held MPFB grip on the same rig without refitting its shaft."""

from copy import deepcopy
from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import body, posed_vertices, preservation
from hand_grip_rig import HandRig
from hand_grip_study import SkinRegions, local_axes
from hand_grip_transport import PalmAttachment, rigid_frame
from hand_lab_export import add
from heatsy_gltf import accessor


def with_weights(skin, weights):
    return {**skin, 'attributes': {**skin['attributes'], 'WEIGHTS_0': weights}}


@dataclass(frozen=True)
class MountedGrip:
    """A static hand pose and implement attachment with explicit source faces."""

    rig: HandRig
    attachment: PalmAttachment
    rotations: dict
    support: np.ndarray
    weights: np.ndarray
    patches: dict
    exposed_half_m: float

    @classmethod
    def from_asset(cls, asset, skin, rig, equipment_node, patches, exposed_half_m):
        if asset.tracks:
            raise ValueError('A mounted grip needs a held source pose')
        source = body(asset.gltf, asset.blob)
        weights = skin['attributes']['WEIGHTS_0']
        preservation(with_weights(source, weights), skin)
        regions = SkinRegions(source, rig)
        if (not patches or any(len(set(ids)) < 3 or not set(ids) <= set(regions.pads[name])
                               for name, ids in patches.items())):
            raise ValueError('Source grip contact faces do not match the calibrated pads')
        names = tuple(name for chain in rig.chains.values() for name in chain)
        for name in (*names, *rig.metacarpals, *rig.arm):
            parent = asset.parent.get(asset.by_name[name])
            if parent != asset.by_name[rig.joints[name]['parent']]:
                raise ValueError('The held grip joint hierarchy differs at ' + name)
        world = asset.world(0.)
        wrist = rigid_frame(world[asset.by_name[rig.wrist]])
        palm = np.eye(4)
        palm[:3, :3] = wrist[:3, :3] @ local_axes(rig)
        points = posed_vertices(source, world)
        palm_faces = regions.tri[patches.get('palm', regions.pads['palm'])]
        palm[:3, 3] = points[np.unique(palm_faces)].mean(axis=0)
        attachment = PalmAttachment.bind(wrist, palm, world[asset.by_name[equipment_node]])
        # Only the static thumb-web support is transferred. The moving rig
        # keeps its own proximal arm skin and all non-thumb weight rows.
        support = np.sum([rig.joint_mass[name] for name in rig.chains['thumb']], axis=0) > 0.
        values = source['attributes']['WEIGHTS_0'][support]
        if not np.array_equal(values > 0., weights[support] > 0.):
            raise ValueError('The held grip changed the moving rig’s thumb influences')
        rotations = {name: asset.local(asset.by_name[name], 0.)[1] for name in names}
        return cls(rig, attachment, rotations, support, values, patches, exposed_half_m)

    def apply(self, document, clip, node_name):
        """Set the held digits and wrist-local implement while keeping the arm."""
        wrist = clip.by_name[self.rig.wrist]
        node = clip.by_name[node_name]
        if clip.parent.get(node) != wrist:
            raise ValueError('The implement is outside its named wrist')
        for name, rotation in self.rotations.items():
            index = clip.by_name[name]
            if index in clip.tracks:
                raise ValueError('A static grip cannot replace an animated digit')
            document['nodes'][index]['rotation'] = list(rotation)
        local = self.attachment.wrist_from_palm @ self.attachment.palm_from_equipment
        document['nodes'][node].update(translation=local[:3, 3].tolist(),
                                       rotation=Rotation.from_matrix(local[:3, :3]).as_quat().tolist())


def apply_weights(document, binary, skin, grips):
    weights = skin['attributes']['WEIGHTS_0'].copy()
    occupied = np.zeros(len(weights), dtype=bool)
    for grip in grips:
        if np.any(occupied & grip.support):
            raise ValueError('Mounted grip skin supports overlap')
        occupied |= grip.support
        weights[grip.support] = grip.weights
    (node,) = [node for node in document['nodes'] if 'skin' in node]
    (primitive,) = document['meshes'][node['mesh']]['primitives']
    primitive['attributes']['WEIGHTS_0'] = add(document, binary, weights, 'VEC4')
    document['buffers'][0]['byteLength'] = len(binary)
    return with_weights(skin, weights)


def fixed_shape(asset):
    """Read one full-strength static support target from an authored grip."""
    (node,) = [node for node in asset.nodes if 'skin' in node]
    mesh = asset.gltf['meshes'][node['mesh']]
    (primitive,) = mesh['primitives']
    (target,) = primitive['targets']
    if asset.tracks or node.get('weights', mesh['weights']) != [1.] or set(target) != {'POSITION', 'NORMAL'}:
        raise ValueError('Expected one frozen full-strength grip support target')
    return {name: accessor(asset.gltf, asset.blob, index) for name, index in target.items()}


def apply_shapes(document, binary, skin, shapes):
    """Bake independent constant support fields as sparse glTF vertex attributes."""
    (node,) = [node for node in document['nodes'] if 'skin' in node]
    (primitive,) = document['meshes'][node['mesh']]['primitives']
    attributes = {**skin['attributes']}
    for name in ('POSITION', 'NORMAL'):
        base = attributes[name]
        values = base.copy()
        occupied = np.zeros(len(base), dtype=bool)
        for shape in shapes:
            delta = shape[name]
            if delta.shape != base.shape or not np.isfinite(delta).all():
                raise ValueError('The grip support field differs from the rig vertex layout')
            rows = np.any(delta != 0., axis=1)
            if np.any(rows & occupied):
                raise ValueError('Grip support fields overlap')
            occupied |= rows
            values[rows] += delta[rows]
        if name == 'NORMAL':
            values[occupied] /= np.linalg.norm(values[occupied], axis=1)[:, None]
        if not occupied.any() or not np.isfinite(values).all():
            raise ValueError('Missing or invalid static grip support')
        indices = np.flatnonzero(occupied).astype('<u4')
        views = []
        for array in (indices, values[occupied].astype('<f4')):
            binary.extend(b'\0' * (-len(binary) % 4))
            views.append(len(document['bufferViews']))
            document['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=array.nbytes))
            binary.extend(array.tobytes())
        current = deepcopy(document['accessors'][primitive['attributes'][name]])
        if 'sparse' in current or 'bufferView' not in current:
            raise ValueError('Expected ordinary base positions and normals for the held grip')
        current['sparse'] = dict(count=len(indices), indices=dict(bufferView=views[0], componentType=5125),
                                 values=dict(bufferView=views[1]))
        if name == 'POSITION':
            current.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
        primitive['attributes'][name] = len(document['accessors'])
        document['accessors'].append(current)
        attributes[name] = values
    document['buffers'][0]['byteLength'] = len(binary)
    return {**skin, 'attributes': attributes}
