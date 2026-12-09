"""Build and verify a live Blender material-normal review of the Cycle 8 arm."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

from hand_axillary_support import PARENT, PINS
from hand_capabilities_validate import Clip, body, posed_vertices, sha
from hand_collar_normals import FACES, unit
from hand_contact_alignment import static_morphed_body
from hand_elbow_held_reference import fold_edges
from heatsy_gltf import accessor, load
from squat_contact_build import BLENDER


ROOT = Path(__file__).resolve().parents[1]
LANE = ROOT / 'outputs/hand-capabilities'
CASES = {
    'bind': ('cycle8-collar/bind.glb', '7098b72efcdb170a6c8b16f041a537fd81dbda9c448a69d5320f6894dc9773dd'),
    'held': ('cycle8-collar/held.glb', 'f20556f83ca83dbd10dbf0cc12f5f448876dd7887f634144cc5385dac5ed01ba'),
    'swivel': ('cycle8-material-arc/swivel.glb', 'd3f74bc557e70a7f85b703dec9a15e84d7ee9559f59f96442cbbf089cfa72cd7'),
}


def review_patch(tri):
    held, expected = CASES['held']
    if sha(LANE / held) != expected or sha(PARENT / 'support-map.npz') != PINS['support-map.npz']:
        raise ValueError('The original held patch and support map are required')
    document, blob = load(LANE / held)
    source = body(document, blob)
    np.testing.assert_array_equal(tri, source['tri'])
    points = posed_vertices(static_morphed_body(document, blob, source), Clip(document, blob).world(0))
    center = points[np.unique(tri[[62370, 62357, 81571, 81570]])].mean(axis=0)
    with np.load(PARENT / 'support-map.npz', allow_pickle=False) as support:
        mobile = np.zeros(len(points), dtype=bool)
        mobile[support['vertices']] = True
    _, weld = np.unique(np.round(source['attributes']['POSITION'], 7), axis=0, return_inverse=True)
    hinges = fold_edges(SimpleNamespace(tri=tri, weld=weld), mobile & (np.linalg.norm(points-center, axis=1) <= .05))
    faces = np.unique(hinges)
    common = weld[tri[FACES[0]], None] == weld[tri[FACES[1]]]
    left, right = np.where(common)
    if len(faces) != 238 or len(hinges) != 316 or len(left) != 2:
        raise ValueError('Expected the established 714-corner axillary review patch')
    return faces, np.stack((left, right))


def prepare(model, path, case):
    doc, blob = load(model)
    data = body(doc, blob)
    clip = Clip(doc, blob)
    node, = [n for n in doc['nodes'] if 'skin' in n]
    mesh = doc['meshes'][node['mesh']]
    if any(c['target']['path'] == 'weights' for a in doc.get('animations', []) for c in a['channels']):
        raise ValueError('This scene supports fixed grip morph weights')
    normal = data['attributes']['NORMAL'].astype(float)
    for weight, target in zip(node.get('weights', mesh['weights']), mesh['primitives'][0]['targets'], strict=True):
        if weight and 'NORMAL' in target:
            normal += weight * accessor(doc, blob, target['NORMAL'])
    morphed = static_morphed_body(doc, blob, data)
    points = posed_vertices(morphed, clip.world(0))
    faces, seam = review_patch(data['tri'])
    times = np.linspace(0, clip.duration, 129) if case == 'swivel' else np.array([0.])
    operators = []
    for time in times:
        world = clip.world(float(time))
        operators.append(np.asarray([world[j] for j in data['joints']]) @ data['ibm'])
    np.savez(path, points=points, tri=data['tri'], normal=unit(normal), times=times,
             rest=morphed['attributes']['POSITION'], operators=operators,
             joints=data['attributes']['JOINTS_0'], weights=data['attributes']['WEIGHTS_0'],
             faces=faces, seam_faces=FACES, seam=seam)


def build(case, destination):
    name, expected = CASES[case]
    model = LANE / name
    if sha(model) != expected:
        raise ValueError('Unexpected arm geometry or animation')
    destination = destination.resolve()
    destination.mkdir(parents=True, exist_ok=False)
    worker = Path(__file__).with_name('hand_axilla_blender.py').resolve()
    inputs = {path: sha(path) for path in (model, Path(__file__), worker)}
    scene = destination / (case + '.blend')
    with TemporaryDirectory(dir=destination) as temporary:
        reference = Path(temporary) / 'reference.npz'
        prepare(model, reference, case)
        for operation in ('build', 'verify'):
            command = [str(BLENDER), '--background', '--factory-startup', '--disable-autoexec', '-t', '2']
            if operation == 'verify':
                command.append(str(scene))
            command += ['--python-exit-code', '1', '--python', str(worker), '--', operation,
                        str(model), expected, str(scene), str(reference)]
            with (destination / (operation + '.log')).open('x', encoding='utf-8') as log:
                subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    if any(sha(path) != value for path, value in inputs.items()):
        raise ValueError('Source changed during native review')
    for filename in ('ATTRIBUTION.md', 'licenses'):
        source = model.parent / filename
        if source.is_dir():
            shutil.copytree(source, destination / filename)
        else:
            shutil.copyfile(source, destination / filename)
    measured = json.loads((destination / 'readback.json').read_bytes())
    receipt = dict(status=measured['status'], blend_sha256=sha(scene),
                   readback_sha256=sha(destination / 'readback.json'),
                   source_sha256={path.name: value for path, value in inputs.items()},
                   renders_sha256={name: sha(destination / name)
                                   for name in ('default_import.png', 'transported.png')},
                   scope='Blender review scene with live normal transport. Default GLB import measured separately.',
                   human_review='pending')
    (destination / 'decision.json').write_text(json.dumps(receipt, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(case, measured['status'], 'worst corner error in degrees', measured['max_corner_error_deg'])
    return measured['status'] == 'PASS'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('new_directory', type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if build(args.case, args.new_directory) else 2)
