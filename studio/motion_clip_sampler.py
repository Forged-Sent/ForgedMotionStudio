"""Sample an imported Blender rig directly on its original glTF clocks.

For isolated Blender imports only. Capture stock playback first. This
adapter never writes a key, changes FPS, or supplies world-space targets.
The caller evaluates the native armature modifier after each seek.
"""

from bisect import bisect_right
import math

import numpy as np

from heatsy_gltf import accessor


def interval(times, mode, t):
    """Bracket exact stored seconds. A key belongs to the interval on its right."""
    if mode not in ('LINEAR', 'STEP') or not math.isfinite(t):
        raise ValueError('Unsupported glTF interpolation or time')
    j = bisect_right(times, t)
    if j == 0:
        return 0, 0.
    if j == len(times) or mode == 'STEP':
        return j - 1, 0.
    return j - 1, (t - times[j - 1]) / (times[j] - times[j - 1])


def morph_track(clip):
    """Decode all authored scalar keys, including any lost on Blender import."""
    g, b = clip.gltf, clip.blob
    animation, = g['animations']
    mesh, = g['meshes']
    primitive, = mesh['primitives']
    channels = [c for c in animation['channels'] if c['target']['path'] == 'weights']
    if not channels and 'targets' not in primitive:
        return None
    channel, = channels
    node = g['nodes'][channel['target']['node']]
    names = mesh['extras']['targetNames']
    sampler = animation['samplers'][channel['sampler']]
    times = accessor(g, b, sampler['input']).ravel().astype(float)
    values = accessor(g, b, sampler['output']).astype(float)
    if (node.get('mesh') != 0 or 'skin' not in node or 'weights' in node or
            sampler.get('interpolation', 'LINEAR') != 'LINEAR' or
            not names or len(set(names)) != len(names) or len(primitive['targets']) != len(names) or
            mesh.get('weights') != [0.] * len(names) or len(times) < 2 or
            times[0] != 0 or times[-1] != clip.duration or not (np.diff(times) > 0).all() or
            values.shape != (len(times) * len(names), 1) or not np.isfinite(values).all() or
            values.min() < 0 or values.max() > 1):
        raise ValueError('Invalid diagnostic shape sampler')
    return times.tolist(), values.reshape(len(times), len(names)), names


def converted_keys(curves, clock, mode):
    """The importer's bone basis is authoritative, never its rounded frame query."""
    if (not clock or not np.isfinite(clock).all() or not (np.diff(clock) > 0).all()
            or mode not in ('STEP', 'LINEAR')):
        raise ValueError('Invalid bone sampler')
    kind = 'CONSTANT' if mode == 'STEP' else 'LINEAR'
    for curve in curves:
        if (curve is None or curve.mute or curve.modifiers or
                not np.array_equal([p.co.x for p in curve.keyframe_points], clock) or
                any(p.interpolation != kind for p in curve.keyframe_points)):
            raise ValueError('Missing or changed imported bone keys')
    result = np.array([[p.co.y for p in c.keyframe_points] for c in curves]).T
    if not np.isfinite(result).all():
        raise ValueError('Nonfinite imported bone value')
    return result


class ImportedSampler:
    """Read local Blender values after the importer's edit-bone conversion.

    Conversion of rotations uses fixed unit quaternions on either side of
    each key. It preserves the spherical arc. Interpolate that arc in the
    pose basis and let Blender do the hierarchy, shape keys and skinning.
    """

    def __init__(self, clip, rig, shapes, fps):
        from bpy_extras.anim_utils import action_get_channelbag_for_slot
        from mathutils import Quaternion, Vector

        def bag(obj):
            data = obj.animation_data
            return action_get_channelbag_for_slot(data.action, data.action_slot).fcurves

        self.duration = clip.duration
        self.tracks = []
        self.shapes = []
        self.lost_shape_keys = 0
        attrs = {'translation': 'location', 'rotation': 'rotation_quaternion', 'scale': 'scale'}
        curves = bag(rig)
        by_path = {(f.data_path, f.array_index): f for f in curves}
        for node, tracks in clip.tracks.items():
            bone = rig.pose.bones[clip.nodes[node]['name']]
            for path, (times, _, mode) in tracks.items():
                attr = attrs[path]
                count = 4 if path == 'rotation' else 3
                group = [by_path.pop((bone.path_from_id(attr), i), None) for i in range(count)]
                clock = (np.asarray(times, dtype='<f4') * fps).tolist()
                keys = converted_keys(group, clock, mode)
                if path == 'rotation':
                    if bone.rotation_mode != 'QUATERNION' or np.max(abs(np.linalg.norm(keys, axis=1) - 1)) > 1e-5:
                        raise ValueError('Invalid imported quaternion')
                    values = [Quaternion(q).normalized() for q in keys]
                else:
                    values = [Vector(v) for v in keys]
                self.tracks.append((bone, attr, times, mode, values))
        if by_path or len(curves) != sum(4 if t[1] == 'rotation_quaternion' else 3 for t in self.tracks):
            raise ValueError('Unaccounted imported curves')
        self.morph = morph_track(clip)
        if self.morph is not None:
            times, values, names = self.morph
            if shapes is None or list(shapes.key_blocks.keys())[1:] != names:
                raise ValueError('Changed Blender shape order')
            self.shapes = [shapes.key_blocks[n] for n in names]
            scalar = bag(shapes)
            if {f.data_path for f in scalar} != {s.path_from_id('value') for s in self.shapes}:
                raise ValueError('Missing Blender shape curves')
            self.lost_shape_keys = values.size - sum(len(c.keyframe_points) for c in scalar)
            if self.lost_shape_keys < 0 or len(scalar) != len(names):
                raise ValueError('Unexpected Blender shape keys')
        elif shapes is not None:
            raise ValueError('Unexpected shape binding')

    def seek(self, t):
        """Set a single local pose after frame_set. Update the dependency graph before reading."""
        if not 0 <= t <= self.duration:
            raise ValueError('Time outside imported action')
        for bone, attr, times, mode, values in self.tracks:
            i, u = interval(times, mode, t)
            value = values[i]
            if u:
                following = values[i + 1]
                value = (value.slerp(following, u) if attr == 'rotation_quaternion'
                         else value.lerp(following, u))
            setattr(bone, attr, value)
        if self.morph is not None:
            times, values, _ = self.morph
            i, u = interval(times, 'LINEAR', t)
            weights = values[i] if not u else (1. - u) * values[i] + u * values[i + 1]
            for shape, value in zip(self.shapes, weights, strict=True):
                shape.value = value


class Timeline:
    """Drive an isolated Blender timeline from its actual 24 fps scene clock.

    The imported actions are preserved for the stock comparison. While
    attached, only the local channels from the glTF sampler drive the rig.
    No baked vertex cache, retiming, persistent handler or scene script.
    """

    def __init__(self, scene, sampler, rig, shapes):
        self.scene = scene
        self.sampler = sampler
        self.owners = [obj.animation_data for obj in (rig, shapes) if obj is not None]
        self.saved = []
        self.updates = 0
        self.seconds = None
        self.failure = None

    def update(self, scene, graph=None):
        if scene != self.scene:
            return
        try:
            if (scene.render.fps, scene.render.fps_base) != (24, 1.):
                raise ValueError('Changed native playback clock')
            # Reading the two parts separately avoids losing subframe
            # precision when the integral frame number is large.
            t = (scene.frame_current + scene.frame_subframe) / 24.
            if not math.isfinite(t):
                raise ValueError('Invalid Blender time')
            # glTF holds the first/last value outside the sampler interval.
            self.sampler.seek(min(max(t, 0.), self.sampler.duration))
            self.seconds = t
            self.updates += 1
        except Exception as exc:
            # Blender can log callback errors without failing frame_set.
            # Keep the first failure sticky for the consuming job.
            if self.failure is None:
                self.failure = exc
            raise

    def attach(self):
        """Keep the callback alive for the current file only."""
        import bpy

        if self.saved or self.failure is not None:
            raise ValueError('Timeline is already attached or failed')
        self.saved = [(data.action, data.action_slot, data.use_nla) for data in self.owners]
        try:
            for data in self.owners:
                data.use_nla = False
                data.action = None
            self.update(self.scene)
            bpy.app.handlers.frame_change_pre.append(self.update)
        except Exception:
            self.restore()
            raise
        return self

    def __enter__(self):
        return self.attach()

    def restore(self):
        for data, (action, slot, nla) in zip(self.owners, self.saved, strict=True):
            data.action = action
            data.action_slot = slot
            data.use_nla = nla
        self.saved = []

    def __exit__(self, exc_type, exc, tb):
        import bpy

        try:
            bpy.app.handlers.frame_change_pre.remove(self.update)
        finally:
            self.restore()
        if exc is None and self.failure is not None:
            raise RuntimeError('Native playback callback failed') from self.failure
