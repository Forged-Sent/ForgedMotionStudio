"""Read the pinned LibHand model and authored poses without the OGRE runtime."""

import hashlib
import re
import struct
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'work/hand-research/libhand'
REVISION = 'd4e85aea22cd4e591e97befb3a24ab37dcd05664'
BLEND = CACHE / 'hand_model/blender/hand.blend'
SKELETON = CACHE / 'hand_model/ogre/hand.skeleton'
BLEND_SHA256 = '6a4ad9aa78a57fa3c30b3da4c126b66df4dd209d9d2ec201c98b513d93210086'
FINGERS = tuple(f'finger{digit}joint{joint}' for digit in range(1, 6) for joint in range(1, 4))
POSE_JOINTS = (*FINGERS, 'metacarpals', 'carpals', 'root')
POSE_FILES = {'open': 'poses/stop_it.yml', 'relaxed': 'poses/relaxed.yml', 'closed': 'poses/fist.yml'}


def git_object(path):
    return subprocess.check_output(['git', '-C', str(CACHE), 'show', f'{REVISION}:{path}'])


def read_pose(data):
    """LibHand's .yml files use either OpenCV XML or OpenCV YAML."""
    text = data.decode('ascii')
    if text.startswith('<?xml'):
        entries = [(joint.tag, joint.text.split()) for joint in ET.fromstring(text).find('hand_joints')]
    elif text.startswith('%YAML:1.0'):
        entries = [(name, values.split(',')) for name, values in
                   re.findall(r'(?m)^ +([a-z0-9]+): *\[([^\]]+)\]', text.split('hand_joints:', 1)[1])]
    else:
        raise ValueError('Unrecognized LibHand pose format')
    if len(entries) != len(POSE_JOINTS) or {name for name, _ in entries} != set(POSE_JOINTS):
        raise ValueError('Unexpected LibHand pose joint identities')
    pose = {name: np.array(values, dtype=float) for name, values in entries}
    if any(angles.shape != (3,) or not np.isfinite(angles).all() for angles in pose.values()):
        raise ValueError('Invalid LibHand joint angles')
    return pose


def read_binding(data):
    """Read the v1.10 bone and parent records of the pinned hand.skeleton."""
    header = b'\x00\x10[Serializer_v1.10]\n'
    if not data.startswith(header):
        raise ValueError('Unexpected LibHand skeleton version')
    offset = len(header)
    bones, parents = [], {}
    while offset < len(data):
        kind, size = struct.unpack_from('<HI', data, offset)
        if kind == 0x2000 and size == 36:
            # The v1.10 chunk size omits the newline-terminated bone name.
            end_name = data.index(b'\n', offset + 6)
            name = data[offset + 6:end_name].decode('ascii')
            handle, *values = struct.unpack_from('<H7f', data, end_name + 1)
            if handle != len(bones) or not np.isfinite(values).all():
                raise ValueError('Invalid LibHand bind record')
            bones.append((name, values[:3], values[3:]))
            offset = end_name + 1 + 30
        elif kind == 0x3000 and size == 10:
            child, parent = struct.unpack_from('<2H', data, offset + 6)
            if child in parents or not 0 <= parent < child < len(bones):
                raise ValueError('Invalid LibHand parent record')
            parents[child] = parent
            offset += size
        elif kind == 0x4000 and offset + size == len(data):
            # This source includes a final unused animation record.
            offset += size
        else:
            raise ValueError('Unexpected LibHand skeleton record')
    if (len(bones) != 22 or len({name for name, _, _ in bones}) != 22
            or set(parents) != set(range(1, len(bones)))):
        raise ValueError('Unexpected LibHand skeleton hierarchy')
    return bones, parents


def matching_frame(wrist, middle, radial, ulnar, volar):
    """Independent radial, longitudinal and palmar axes with the given handedness."""
    def unit(vector):
        length = np.linalg.norm(vector)
        if not np.isfinite(length) or length < 1e-12:
            raise ValueError('Degenerate palm landmarks')
        return vector / length

    long = unit(middle - wrist)
    across = radial - ulnar
    across -= long * np.dot(across, long)
    across = unit(across)
    normal = np.cross(across, long)
    if np.dot(normal, volar) < 0:
        normal = -normal
    frame = np.column_stack((across, long, normal))
    if not np.isfinite(frame).all() or abs(np.linalg.det(frame)) < .999999:
        raise ValueError('Invalid hand comparison frame')
    return frame


def verified_sources():
    inputs = {}
    for path in (BLEND, SKELETON, CACHE / 'hand_model/hand_model_license.txt', CACHE / 'license.txt'):
        relative = path.relative_to(CACHE).as_posix()
        upstream = git_object(relative)
        working = path.read_bytes()
        if path.suffix == '.txt':
            working = working.replace(b'\r\n', b'\n')
        if working != upstream:
            raise ValueError(f'Local LibHand source differs from the pinned revision: {relative}')
        inputs[relative] = hashlib.sha256(upstream).hexdigest()
    if inputs[BLEND.relative_to(CACHE).as_posix()] != BLEND_SHA256:
        raise ValueError('Unexpected LibHand Blender file')
    poses = {}
    for name, path in POSE_FILES.items():
        payload = git_object(path)
        inputs[path] = hashlib.sha256(payload).hexdigest()
        poses[name] = read_pose(payload)
    return inputs, poses
