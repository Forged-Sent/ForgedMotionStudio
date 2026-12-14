"""Apply opengym3d-motion/1 directions and axial references to the MPFB bind.

Both families use the same world-to-local solve. The floor projection consumes
measured clearances. It cannot independently seat four support patches.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body, posed_vertices
from hand_deformation_lab import unit
from hand_grip_rig import direction_frame, perpendicular
from heatsy_gltf import load
from locomotion import SIDES, StandingRig, basis, point, write_tracks
from motion_clips import ROOT, checked_profile, motion, pinned


ATHLETE = ROOT / 'outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb'
ATHLETE_SHA = '3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da'
BODY_NOTICE = ROOT / 'studio/licenses/MPFB-ASSETS-CC0.md'
BODY_NOTICE_SHA = 'f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c'
RIG = 'mpfb-default-163'

# Head -> anatomical endpoint, spanning the MPFB split and twist joints.
SEGMENTS = {
    'spine': ('spine04', 'spine01'), 'chest': ('spine01', 'neck01'),
    'neck': ('neck01', 'head'), 'head': ('head', None),
}
for side in SIDES:
    for segment, start, end in (
        ('thigh', 'upperleg01', 'lowerleg01'), ('shin', 'lowerleg01', 'foot'),
        ('foot', 'foot', 'toe3-1'), ('upper_arm', 'upperarm01', 'lowerarm01'),
        ('forearm', 'lowerarm01', 'wrist'), ('hand', 'wrist', 'finger3-1'),
    ):
        SEGMENTS[f'{segment}.{side}'] = (f'{start}.{side}', f'{end}.{side}')


def frame(axis, reference):
    axis = unit(axis)
    return direction_frame(axis, perpendicular(reference, axis))


def yup(vector):
    return np.array(motion.blender_to_yup(vector))


def bind_body():
    """Retain only the pinned skin, its original geometry and bind data."""
    pinned(ATHLETE, ATHLETE_SHA)
    pinned(BODY_NOTICE, BODY_NOTICE_SHA)
    g, b = load(ATHLETE)
    g.pop('animations')
    # The pinned GLB stores geometry and binds first. No historical motion,
    # PNGs, apparel or graphics should travel inside a diagnostic.
    skin, = g['skins']
    primitive, = g['meshes'][0]['primitives']
    keep = {*primitive['attributes'].values(), primitive['indices'], skin['inverseBindMatrices']}
    if (len(skin['joints']) != 163 or keep != set(range(8)) or
            any(g['accessors'][i]['bufferView'] != i for i in keep)):
        raise ValueError('Unknown MPFB storage layout')
    g.pop('images')
    g.pop('textures')
    g['materials'] = [dict(name='Technical clay', doubleSided=True, pbrMetallicRoughness=dict(
        baseColorFactor=[.48, .54, .60, 1.], metallicFactor=0., roughnessFactor=.88))]
    g['accessors'] = g['accessors'][:len(keep)]
    g['bufferViews'] = g['bufferViews'][:len(keep)]
    end = max(view['byteOffset'] + view['byteLength'] for view in g['bufferViews'])
    g['buffers'][0]['byteLength'] = end
    return g, bytearray(b[:end])


class CanonicalRig:
    def __init__(self, g, b):
        self.skin = body(g, b)
        self.bind = StandingRig(Clip(g, b), self.skin)
        self.nodes = self.bind.clip.by_name
        self.axes = {}
        if set(SEGMENTS) != set(motion.DIR_BONES):
            raise ValueError('Incomplete canonical mapping')
        for bone, (start, end) in SEGMENTS.items():
            node = self.nodes[start]
            axis = self.direction(self.bind.world, bone)
            reference = [0., 0., 1.]
            # Use anatomical roll cues for the MPFB A-pose relative to
            # the source T-pose. Its bent elbow points toward flexion and
            # index-to-little spacing distinguishes palm from dorsum.
            if bone.startswith('upper_arm.'):
                reference = self.direction(self.bind.world, 'forearm.' + bone[-1])
            elif bone.startswith(('hand.', 'forearm.')):
                s = bone[-1]
                reference = (point(self.bind.world, self.nodes['finger2-1.' + s]) -
                             point(self.bind.world, self.nodes['finger5-1.' + s]))
            elif bone.startswith('foot.'):
                reference = [0., 1., 0.]
            self.axes[bone] = (node, frame(axis, reference))

    def direction(self, world, bone):
        start, end = SEGMENTS[bone]
        if end is None:
            return unit(basis(world, self.nodes[start])[:, 1])
        return unit(point(world, self.nodes[end]) - point(world, self.nodes[start]))

    def shoulder(self, pose, side, target, chest):
        """Same shoulder shares as build_exercise, relative to the posed chest."""
        rest = chest @ self.axes['upper_arm.' + side][1][:, 0]
        cross = np.cross(rest, target)
        angle = np.arctan2(np.linalg.norm(cross), rest @ target)
        follow = np.clip((np.degrees(angle) - 30.) / 120., 0., 1.)
        # Emit explicit neutral keys below the follow threshold too.
        turn = unit(cross) * angle * follow if follow else np.zeros(3)
        for prefix, share in (('clavicle.', .22), ('shoulder01.', .40)):
            node = self.nodes[prefix + side]
            partial = Rotation.from_rotvec(turn * share).as_matrix()
            pose.orient(node, partial @ chest @ basis(self.bind.world, node))

    def share_twist(self, pose, side, share):
        """Split axial wrist rotation without changing wrist location or hand aim."""
        wrist, distal = (self.nodes[n + side] for n in ('wrist.', 'lowerarm02.'))
        relative = Rotation.from_matrix(pose.changes[wrist][:3, :3])
        rest = self.bind.locals[wrist]
        q = (relative * Rotation.from_matrix(rest[:3, :3]).inv()).as_quat()
        angle = 2 * np.arctan2(q[:3] @ unit(rest[:3, 3]), q[3])
        angle = (angle + np.pi) % (2 * np.pi) - np.pi
        before, split = pose.world(wrist), pose.world(distal)
        axis = unit(before[:3, 3] - split[:3, 3])
        turn = Rotation.from_rotvec(axis * angle * share).as_matrix()
        pose.orient(distal, turn @ split[:3, :3])
        pose.orient(wrist, before[:3, :3])
        if np.max(abs(pose.world(wrist) - before)) >= 1e-6:
            raise ValueError('Twist distribution changed the hand pose')

    def apply(self, sample, origin, scale, floor, twist_share=0.):
        """Solve each rotation in world space before writing parent-local TRS."""
        pose = self.bind.pose()
        root = self.bind.root
        pelvis = np.column_stack([yup(sample['pelvis'][key]) for key in ('left', 'up', 'forward')])
        pose.orient(root, Rotation.from_matrix(pelvis).as_matrix() @ basis(self.bind.world, root))
        position = origin + scale * yup(sample['root'])
        pose.move(root, position)
        for bone, (node, rest) in self.axes.items():
            aim = frame(yup(sample['dirs'][bone]), yup(sample['twists'][bone]))
            delta = aim @ rest.T
            if bone == 'chest':
                chest = delta
            if bone.startswith('upper_arm.'):
                self.shoulder(pose, bone[-1], aim[:, 0], chest)
            pose.orient(node, delta @ basis(self.bind.world, node))
        if twist_share:
            for side in SIDES:
                self.share_twist(pose, side, twist_share)
        world = {node: pose.world(node) for node in self.skin['joints']}
        surface = posed_vertices(self.skin, world)
        correction = floor - surface[:, 1].min()
        pose.move(root, position + [0., correction, 0.])
        return pose.changes, float(correction)

    def bake(self, document, binary, data, request, bind_height, clearances):
        profile = checked_profile(request)
        times = np.array([s['time_s'] for s in data['frames']], dtype='<f4')
        scale = point(self.bind.world, self.bind.root)[1] / bind_height
        origin = point(self.bind.world, self.bind.root).copy()
        origin[1] = data['pelvis_origin_m'][2] * scale
        tracks, offsets = {}, []
        for sample, floor in zip(data['frames'], clearances, strict=True):
            changes, correction = self.apply(sample, origin, scale, scale * floor, profile.forearm_twist_share)
            offsets.append(correction)
            for node, transform in changes.items():
                q = Rotation.from_matrix(transform[:3, :3]).as_quat()
                keys = tracks.setdefault((node, 'rotation'), [])
                keys.append(-q if keys and np.dot(keys[-1], q) < 0 else q)
            root = self.bind.root
            tracks.setdefault((root, 'translation'), []).append(changes[root][:3, 3].copy())
        write_tracks(document, binary, times, tracks, request['variation_id'])
        return dict(scale=float(scale), root_origin_m=origin.tolist(), vertical_corrections_m=offsets,
                    segments=SEGMENTS, channels=len(tracks))
