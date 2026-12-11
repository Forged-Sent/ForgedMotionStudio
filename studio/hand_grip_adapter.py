"""Offline placement of a frozen MPFB grip at a rigid dumbbell target."""

from copy import deepcopy
from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from athlete_grip_reference import skin_primitive
from hand_capabilities_validate import body, preservation
from hand_deformation_lab import unit
from hand_equipment_grip import ShaftGrip, proper
from hand_grip_rig import (ANGLE_TOLERANCE_DEG, POSITION_TOLERANCE_M, HandRig, WristTarget,
                          angle_between, axial_angle, direction_frame, perpendicular)
from hand_grip_study import SkinRegions
from hand_reusable_export import sparse
from hand_shaft_contact import ShaftWall
from hand_skin_support import HandSkinSupport, posed_world
from heatsy_gltf import accessor


HELD_PRESETS = ('NEUTRAL_DUMBBELL', 'SUPINATED_DUMBBELL')
DISTAL_ROLL_SHARE = .57
ARM_AXIS_TOLERANCE_RAD = 1e-5


def axis_frame(axis, hinge):
    return direction_frame(axis, perpendicular(hinge, axis))


def frame_errors(actual, target):
    return (float(np.linalg.norm(actual[:3, 3] - target[:3, 3])),
            float(np.rad2deg(Rotation.from_matrix(actual[:3, :3].T @ target[:3, :3]).magnitude())))


@dataclass(frozen=True)
class EquipmentTarget(WristTarget):
    equipment_world: np.ndarray | None = None


def solve_equipment_target(clip, rig, world_from_equipment, wrist_from_equipment):
    """Reach a complete tool frame by upper-arm swing, elbow flexion and forearm roll.

    The posed MPFB forearm segments form one rail. A tool frame that makes the
    implied upper arm too short or too long is unreachable with a neutral wrist.
    """
    if clip.tracks:
        raise ValueError('Reach requires an explicit held arm seed')
    equipment = proper(world_from_equipment)
    goal = proper(equipment @ np.linalg.inv(proper(wrist_from_equipment)))
    names = rig.arm
    arm = [clip.by_name[name] for name in names]
    old = clip.world(0.)
    upper, elbow, forearm, wrist = [proper(old[i]) for i in arm]
    translations = [np.asarray(clip.local(i, 0.)[0]) for i in arm[1:]]
    to_elbow, to_forearm, to_wrist = translations
    distal_axis = unit(to_wrist)
    original_distal = Rotation.from_quat(clip.local(arm[2], 0.)[1])
    wrist_local = Rotation.from_quat(clip.local(arm[3], 0.)[1])
    if ((rig.wrist_rest.inv() * wrist_local).magnitude() > ARM_AXIS_TOLERANCE_RAD or
            angle_between(original_distal.apply(distal_axis), unit(to_forearm)) > ARM_AXIS_TOLERANCE_RAD):
        return EquipmentTarget('UNREACHABLE', 'Seed is outside the calibrated neutral-wrist forearm rail')

    forearm_rotation = goal[:3, :3] @ wrist_local.as_matrix().T
    forearm_position = goal[:3, 3] - forearm_rotation @ to_wrist
    elbow_position = forearm_position - forearm_rotation @ original_distal.inv().apply(to_forearm)
    origin = upper[:3, 3]
    old_upper, old_lower = elbow[:3, 3] - origin, wrist[:3, 3] - elbow[:3, 3]
    new_upper, new_lower = elbow_position - origin, goal[:3, 3] - elbow_position
    bend = float(np.rad2deg(angle_between(new_upper, new_lower)))
    length_error = float(abs(np.linalg.norm(new_upper) - np.linalg.norm(to_elbow)))
    info = dict(elbow_bend_deg=bend, upper_length_error_m=length_error)
    if length_error >= POSITION_TOLERANCE_M:
        return EquipmentTarget('UNREACHABLE', 'Target forearm line misses the upper-arm reach sphere', measurements=info)
    if not 2. <= bend <= 145.:
        return EquipmentTarget('UNREACHABLE', 'Elbow bend outside the construction range', measurements=info)

    old_hinge = unit(np.cross(old_upper, old_lower))
    new_hinge = unit(np.cross(new_upper, new_lower))
    terminal = forearm_rotation @ distal_axis
    old_terminal = forearm[:3, :3] @ distal_axis
    aim = axis_frame(terminal, new_hinge) @ axis_frame(old_terminal, old_hinge).T
    palmar = rig.frame['normal']
    roll = axial_angle(aim @ wrist[:3, :3] @ palmar, goal[:3, :3] @ palmar, terminal)
    distal = roll * DISTAL_ROLL_SHARE
    proximal = roll - distal
    turns = np.rad2deg((roll, proximal, distal)).tolist()
    info.update(zip(('roll_deg', 'proximal_roll_deg', 'distal_roll_deg'), turns, strict=True))
    if np.any(np.abs(turns) > [110., 48., 78.]):
        return EquipmentTarget('UNREACHABLE', 'Axial roll outside the construction range', measurements=info)

    distal_local = original_distal * Rotation.from_rotvec(distal_axis * distal)
    elbow_rotation = forearm_rotation @ distal_local.as_matrix().T
    elbow_position = forearm_position - elbow_rotation @ to_forearm
    new_upper = elbow_position - origin
    new_hinge = unit(np.cross(new_upper, goal[:3, 3] - elbow_position))
    upper_rotation = (axis_frame(unit(new_upper), new_hinge) @ axis_frame(unit(old_upper), old_hinge).T
                      @ upper[:3, :3])
    parent = proper(old[clip.parent[arm[0]]])[:3, :3]
    rotations = {
        names[0]: Rotation.from_matrix(parent.T @ upper_rotation).as_quat(),
        names[1]: Rotation.from_matrix(upper_rotation.T @ elbow_rotation).as_quat(),
        names[2]: distal_local.as_quat(),
    }
    evaluated = posed_world(clip, {i: rotations[name] for i, name in zip(arm[:3], names[:3], strict=True)}, 0.)
    actual = proper(evaluated[arm[-1]])
    position_error, orientation_error = frame_errors(actual, goal)
    info.update(position_error_m=position_error, orientation_error_deg=orientation_error)
    if info['position_error_m'] >= POSITION_TOLERANCE_M or info['orientation_error_deg'] >= ANGLE_TOLERANCE_DEG:
        return EquipmentTarget('UNREACHABLE', 'Evaluated wrist misses the rigid tool target', measurements=info)
    return EquipmentTarget('REACHABLE', 'Full tool frame reached with a neutral local wrist',
                           rotations, actual, info, equipment)


@dataclass(frozen=True)
class HeldGrip:
    """One side, exact skin and shaft, and a frozen field tied to the named digit pose."""

    rig: HandRig
    skin: dict
    regions: SkinRegions
    support: HandSkinSupport
    shaft: ShaftGrip
    wall: ShaftWall
    preset: str
    wrist_from_equipment: np.ndarray
    digit_rotations: dict
    field: dict
    joint_rest_offsets: dict

    @classmethod
    def from_asset(cls, rest, held, tool, side, preset, field_name, shaft):
        if held.tracks or preset not in HELD_PRESETS:
            raise ValueError('Expected an evidenced held dumbbell preset')
        skin = body(held.gltf, held.blob)
        rest_skin = body(rest.gltf, rest.blob)
        # Rest supplies the axes, welds and strain reference. The pinned held
        # source supplies the exact base attributes to which its field applies.
        for name in ('tri', 'joints', 'names', 'ibm'):
            if not np.array_equal(skin[name], rest_skin[name]):
                raise ValueError('Grip source changes calibrated MPFB ' + name)
        if skin['attributes']['POSITION'].shape != rest_skin['attributes']['POSITION'].shape:
            raise ValueError('The held grip has a different MPFB vertex layout')
        rig = HandRig.from_skin(rest, rest_skin, side)
        support = HandSkinSupport(rest, skin)
        mesh_node, mesh, primitive = skin_primitive(held.gltf)
        names = mesh['extras']['targetNames']
        if names.count(field_name) != 1:
            raise ValueError('Missing unambiguous frozen grip field')
        index = names.index(field_name)
        target = primitive['targets'][index]
        node = held.nodes[mesh_node]
        if node.get('weights', mesh['weights'])[index] != 1. or set(target) != {'POSITION', 'NORMAL'}:
            raise ValueError('The grip requires its exact full-strength position and normal field')
        field = {name: accessor(held.gltf, held.blob, id_) for name, id_ in target.items()}
        scope = support.sides[side].surface
        digits = (*rig.metacarpals, *(name for chain in rig.chains.values() for name in chain))
        slots = [skin['names'].index(name) for name in digits]
        attrs = skin['attributes']
        driven = (np.isin(attrs['JOINTS_0'], slots) & (attrs['WEIGHTS_0'] > 0.)).any(axis=1)
        if (np.any(driven & ~scope) or any(values.shape != attrs[name].shape or not np.isfinite(values).all() or
                np.any(values[~scope]) for name, values in field.items())):
            raise ValueError('Grip rotations or field affect unrelated skin')
        for i, weight in enumerate(node.get('weights', mesh['weights'])):
            if i != index and weight != 0. and any(
                    np.any(accessor(held.gltf, held.blob, value)[scope]) for value in primitive['targets'][i].values()):
                raise ValueError('The frozen field relies on another corrective in its hand scope')

        world = held.world(0.)
        mount = proper(world[held.by_name[tool]])
        wrist = proper(world[held.by_name[rig.wrist]])
        offsets = {name: (held.local(held.by_name[name], 0.)[0], held.local(held.by_name[name], 0.)[2])
                   for name in rig.joints}
        grip = cls(rig, skin, SkinRegions(rest_skin, rig), support, shaft, ShaftWall.from_grip(shaft), preset,
                   proper(np.linalg.solve(wrist, mount)),
                   {name: held.local(held.by_name[name], 0.)[1] for name in digits}, field, offsets)
        grip.check_target(held, tool)
        return grip

    def check_target(self, clip, tool):
        preservation(body(clip.gltf, clip.blob), self.skin)
        for name, props in self.rig.joints.items():
            if (sum(node.get('name') == name for node in clip.nodes) != 1 or
                    clip.parent.get(clip.by_name[name]) != clip.by_name[props['parent']]):
                raise ValueError('Target uses a different named anatomical hierarchy at ' + name)
            translation, _, scale = clip.local(clip.by_name[name], 0.)
            if not np.allclose((translation, scale), self.joint_rest_offsets[name], atol=1e-6, rtol=0):
                raise ValueError('Target changes the calibrated joint offset or scale at ' + name)
        if (sum(node.get('name') == tool for node in clip.nodes) != 1 or
                clip.parent.get(clip.by_name[tool]) != clip.by_name[self.rig.wrist]):
            raise ValueError('The implement is outside its named anatomical wrist')
        self.shaft.check_mesh(clip, tool)

    def place(self, clip, tool, world_from_equipment):
        self.check_target(clip, tool)
        return solve_equipment_target(clip, self.rig, world_from_equipment, self.wrist_from_equipment)

    def export(self, clip, tool, station, *, seated):
        """Keep the tool seat and arm in both exports. Apply the field only at its pose."""
        self.check_target(clip, tool)
        if (station.status != 'REACHABLE' or station.equipment_world is None or
                set(station.rotations) != set(self.rig.arm[:-1])):
            raise ValueError('Cannot export an unreachable grip target')
        doc, binary = deepcopy(clip.gltf), bytearray(clip.blob)
        _, mesh, primitive = skin_primitive(doc)
        if clip.tracks or primitive.get('targets'):
            raise ValueError('Grip authoring needs a held seed with no active skin correctives')
        seat = self.wrist_from_equipment
        wrist = clip.by_name[self.rig.wrist]
        actual = posed_world(clip, {clip.by_name[name]: q for name, q in station.rotations.items()}, 0.)
        position, angle = frame_errors(proper(actual[wrist]) @ seat, proper(station.equipment_world))
        if position >= POSITION_TOLERANCE_M or angle >= ANGLE_TOLERANCE_DEG:
            raise ValueError('The grip placement no longer reaches its equipment target on this seed and seat')
        rotations = {**station.rotations, **self.digit_rotations} if seated else station.rotations
        for name, quat in rotations.items():
            doc['nodes'][clip.by_name[name]]['rotation'] = list(quat)
        doc['nodes'][clip.by_name[tool]].update(translation=seat[:3, 3].tolist(),
                                               rotation=Rotation.from_matrix(seat[:3, :3]).as_quat().tolist())
        doc['asset'].setdefault('extras', {})['held_grip'] = dict(side=self.rig.side, preset=self.preset,
                                                                 seated=seated, public_ready=False)
        if seated:
            primitive['targets'] = [{key: sparse(doc, binary, values) for key, values in self.field.items()}]
            mesh.setdefault('extras', {})['targetNames'] = ['RegisteredHeldGrip.' + self.rig.side]
            mesh['weights'] = [1.]
            doc['buffers'][0]['byteLength'] = len(binary)
        return doc, binary
