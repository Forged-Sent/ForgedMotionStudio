"""Restore the source-defined proximal attachment of the left Heatsy sartorius.

Builds an isolated engineering fixture. Surface crossings and human review
remain independent of the source-weight and numerical parity checks.
"""

import argparse
import json
from pathlib import Path
import re
import shutil

import numpy as np

from heatsy_gltf import accessor, load, save
from heatsy_squat import BASE, ROOT
from heatsy_thigh_basis import PARENT, SAMPLE_SHA
from heatsy_validate import asset, sha


CONTROL = ROOT / 'outputs/heatsy-thigh-basis/dense'
CONTROL_SHA = '80c5e7fe05594e542033c906b8cf0bde8fa1a057e31668245b6539d289845893'
SOURCE_SHA = 'fb093c017518b139ec8ee77c9e912977499d6466e75367c11f82bb999c125933'
PART = 95
WITNESS = [62895, 63075]


def run_folder(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,60}', name):
        raise ValueError('Expected a local run name')
    return ROOT / 'outputs/heatsy-sartorius' / name


def attachment_field(source, control):
    """Use only rest data. The source's pure-pelvis tendon marks the proximal cap."""
    for field in ('POSITION', '_PART_ID', '_TENDON', '_FIBER'):
        if not np.array_equal(source['attrs'][field], control['attrs'][field]):
            raise ValueError(f'Source vertex correspondence failed for {field}')
    if source['names'] != control['names'] or not np.array_equal(source['triangles'], control['triangles']):
        raise ValueError('Source topology or skin palette mismatch')
    part = np.flatnonzero(source['attrs']['_PART_ID'][:, 0] == PART)
    if len(part) != 569 or not np.isin(WITNESS, part).all():
        raise ValueError('Missing identified left sartorius')
    pelvis = source['names'].index('pelvis')
    tendon = source['attrs']['_TENDON'][part, 0]
    cap = (source['weights'][part, pelvis] == 1) & (tendon == 1)
    height = source['positions'][part, 1]
    belly = height[tendon == 0]
    if cap.sum() != 62 or len(belly) == 0:
        raise ValueError('Expected the original pelvic cap and non-tendon belly')

    # The proximal half of the muscle transitions smoothly from the previous
    # skin field to rigid pelvis support. The knee end retains its control skin.
    lower = (belly.min() + belly.max()) / 2
    upper = height[cap].min()
    if not upper > lower:
        raise ValueError('Degenerate proximal attachment span')
    t = np.clip((height - lower) / (upper - lower), 0, 1)
    influence = t*t*(3 - 2*t)
    region = part[influence > 0]
    weights = control['weights'][region] * (1 - influence[influence > 0, None])
    weights[:, pelvis] += influence[influence > 0]
    if (not np.isfinite(weights).all() or np.any(weights < 0) or
            np.count_nonzero(weights, axis=1).max() > 4):
        raise ValueError('Attachment field exceeds available skin representation')
    recipe = dict(part=PART, side='left', witness=WITNESS, cap_vertices=part[cap].tolist(),
                  part_vertices=len(part), changed_region=region.tolist(),
                  lower_rest_y_m=float(lower), upper_rest_y_m=float(upper),
                  method='Smoothstep to rigid pelvis from midpoint of tendon-free height range to lowest original pure pelvic tendon vertex.',
                  source_roundtrip_sha256=SOURCE_SHA, parent_sha256=CONTROL_SHA,
                  animation_fit=False, anatomical_approval=False)
    return region, weights, recipe


def build(name):
    source_path = BASE / 'roundtrip.glb'
    parent_path = CONTROL / 'heatsy-squat.glb'
    if (sha(source_path) != SOURCE_SHA or sha(parent_path) != CONTROL_SHA or
            sha(CONTROL/'sample-indices.json') != SAMPLE_SHA):
        raise ValueError('Expected the pinned static source, precision control and original sample')
    source, control = asset(source_path), asset(parent_path)
    region, field, recipe = attachment_field(source, control)
    out = run_folder(name)
    out.mkdir(parents=True, exist_ok=False)
    write_derivative(out, control, region, field, recipe, Path(__file__))
    return out


def write_derivative(out, control, region, field, recipe, builder):
    """Append only the two skin attributes to the identified thigh-basis GLB."""
    from hand_lab_export import add

    parent_path = CONTROL / 'heatsy-squat.glb'
    doc, blob = load(parent_path)
    attrs = doc['meshes'][0]['primitives'][0]['attributes']
    joints, weights = (accessor(doc, blob, attrs[k]) for k in ('JOINTS_0', 'WEIGHTS_0'))
    palette = np.argsort(-field, axis=1, kind='stable')[:, :4]
    packed = np.take_along_axis(field, palette, axis=1).astype('<f4')
    packed /= packed.sum(axis=1, keepdims=True)
    palette[packed == 0] = 0
    joints[region], weights[region] = palette, packed
    binary = bytearray(blob)
    attrs['JOINTS_0'] = add(doc, binary, joints, 'VEC4', component=5123)
    attrs['WEIGHTS_0'] = add(doc, binary, weights, 'VEC4')
    path = out/'heatsy-squat.glb'
    if path.exists():
        raise FileExistsError(path)
    for filename in ('NOTICE.md', 'LICENSE', 'IMPORTER-NOTICE.md', 'sample-indices.json'):
        shutil.copyfile(CONTROL/filename, out/filename)
    shutil.copyfile(PARENT/'MOTION-CODE-MIT.txt', out/'MOTION-CODE-MIT.txt')
    save(path, doc, binary)
    decoded = asset(path)
    if not decoded['b'].startswith(blob):
        raise ValueError('Original binary prefix changed')
    for key in ('nodes', 'skins', 'animations', 'materials'):
        if decoded['g'][key] != control['g'][key]:
            raise ValueError(f'Unexpected inherited {key} change')
    protected = np.ones(len(joints), dtype=bool)
    protected[region] = False
    for key in ('JOINTS_0', 'WEIGHTS_0'):
        if not np.array_equal(decoded['attrs'][key][protected], control['attrs'][key][protected]):
            raise ValueError(f'Unrelated {key} rows changed')
    if (not np.allclose(decoded['weights'][region], field, rtol=0, atol=2e-7) or
            not np.all(decoded['weights'][recipe['cap_vertices'], control['names'].index('pelvis')] == 1)):
        raise ValueError('Delivered weights differ from the source-defined attachment')
    digest = sha(path)
    for fname in ('retarget.json', 'provenance.json'):
        report = json.loads((CONTROL/fname).read_bytes())
        if report['glb_sha256'] != CONTROL_SHA:
            raise ValueError('Unexpected precision-control metadata')
        report.update(glb_sha256=digest, attachment_parent_sha256=CONTROL_SHA,
                      sartorius_recipe=recipe, attachment_code_sha256=sha(builder),
                      anatomy_approved=False, movement_approved=False, public_ready=False)
        (out/fname).write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'Wrote {path}, SHA-256 {digest}; {len(region)} local rows, {len(recipe["cap_vertices"])} rigid pelvic attachments.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
