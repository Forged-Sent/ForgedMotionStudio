"""Bind the live Studio's 24 fps wrist and apparel readbacks to a native run."""
import hashlib
import json

import numpy as np


def frames(folder, model_sha, wrist_sha, surfaces=3):
    receipt = json.loads((folder/'journey.json').read_bytes())
    rows = receipt['surfaces']
    if receipt['status'] != 'PASS' or receipt['errors'] or len(rows) != 97:
        raise ValueError('Incomplete Studio frame sweep')
    result = {}
    for index, row in enumerate(rows):
        time = index/24
        if (row['model'] != model_sha or row['before']['model'] != wrist_sha
                or row['frame'] != index or row['seconds'] != time or len(row['files']) != surfaces
                or row['before']['hash'] != row['files'][0]['hash']):
            raise ValueError(f'Unmatched model, clock or body at frame {index}')
        result[time] = row
    return result


def compare(folder, row, native, decoded):
    """Compare indexed float32 world positions without realignment or welding."""
    direct, reference = [], []
    for i, (file, actual, expected) in enumerate(zip(row['files'],native,decoded,strict=True)):
        name = f"surface-{row['frame']}-{i}.f32"
        if file['file'] != name or file['vertices'] != len(actual):
            raise ValueError('Unexpected surface file or vertex count')
        raw = (folder/name).read_bytes()
        if len(raw) != 12*len(actual) or hashlib.sha256(raw).hexdigest() != file['hash']:
            raise ValueError('Changed browser surface')
        xyz = np.frombuffer(raw,dtype='<f4').reshape(-1,3)
        for target, dst in ((actual,direct),(expected,reference)):
            if xyz.shape != target.shape:
                raise ValueError('Different surface dimensions')
            error = float(np.linalg.norm(xyz-target,axis=1).max())
            if not np.isfinite(error):
                raise ValueError('Non-finite surface error')
            dst.append(error)
    return dict(frame=row['frame'], blender_m=direct, decoded_m=reference)
