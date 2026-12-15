"""Compare the coordinate derivative in the existing Blender and Chromium consumers."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from heatsy_gltf import load
from heatsy_squat import ROOT, sample
from heatsy_thigh_basis import PARENT, PARENT_SHA, folder_for
from heatsy_validate import sha


def read(path):
    return json.loads(path.read_bytes())


def run_logged(command, log, cwd=ROOT, env=None):
    with log.open('x', encoding='utf-8') as stream:
        subprocess.run(command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)


def browser(out):
    # The standard reviewer requests canonical paths. Serve a private copy
    # rooted in work/ so its ordinary GLTFLoader opens the actual derivative.
    with TemporaryDirectory(prefix='thigh-basis-', dir=ROOT/'work') as tmp:
        site = Path(tmp)
        shutil.copytree(ROOT/'studio/heatsy-squat', site/'studio/heatsy-squat')
        shutil.copytree(ROOT/'node_modules/three', site/'node_modules/three')
        for source, url in [(out/'heatsy-squat.glb', 'outputs/heatsy-repair/heatsy-squat.glb'),
                            (PARENT/'selections.json', 'outputs/heatsy-repair/selections.json'),
                            (ROOT/'outputs/bodyweight/squat-technical.glb', 'outputs/bodyweight/squat-technical.glb')]:
            target = site/url
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if sha(source) != sha(target):
                raise ValueError('Unexpected reviewer input')
        env = dict(os.environ, FMS_HEATSY_OUTPUT=str(out), FMS_HEATSY_QUERY='repair=final', FMS_HEATSY_GPU='1')
        run_logged(['node', str(ROOT/'studio/heatsy_squat_capture.mjs'), '--poses-only'],
                   out/'chromium.log', cwd=site, env=env)


def verify(name):
    out = folder_for(name)
    path = out/'heatsy-squat.glb'
    equivalence = read(out/'equivalence.json')
    if (sha(PARENT/'heatsy-squat.glb') != PARENT_SHA or equivalence['parent_sha256'] != PARENT_SHA
            or equivalence['glb_sha256'] != sha(path) or not equivalence['geometry_pass']
            or (out/'consumer-comparison.json').exists()):
        raise ValueError('Use a fresh equivalence-checked derivative')
    run_logged(['node', 'studio/validate_gltf.mjs', str(path)], out/'gltf.log')
    parent = out/'parent-control'
    parent.mkdir()
    for filename in ('heatsy-squat.glb','retarget.json','sample-indices.json','NOTICE.md','LICENSE',
                     'IMPORTER-NOTICE.md','provenance.json'):
        shutil.copyfile(PARENT/filename, parent/filename)
    for fixture in (parent, out):
        run_logged([str(ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'), '--background',
                    '--factory-startup', '-t', '2', '--python-exit-code', '1', '--python',
                    'studio/heatsy_thigh_native.py', '--', str(fixture)], fixture/'blender.log')
    browser(out)
    native, chromium = read(out/'blender-parity.json'), read(out/'poses-preview.json')
    for result in (native, chromium):
        if result['status'] != 'PASS' or result['glb_sha256'] != sha(path):
            raise ValueError('Consumer report disagrees with the tested asset')
    indices = read(out/'sample-indices.json')
    if indices != read(PARENT/'sample-indices.json') or len(indices) != 1107:
        raise ValueError('Changed historical landmark scope')
    phases = [0, .25, .5, .75, 1, .123, .337, .611]
    if [p['phase'] for p in chromium['samples']] != phases or [p['phase'] for p in native['poses']] != phases:
        raise ValueError('Changed historical pose scope')
    g, b = load(path)
    timing = read(out/'retarget.json')
    rows = []
    for web, blender in zip(chromium['samples'], native['poses']):
        pos, normal, world = sample(g, b, web['phase']*timing['duration'], indices=indices, normals=True)
        joints = g['skins'][0]['joints']
        bone_error = max(np.max(abs(np.array(web['bones'][g['nodes'][i]['name'].replace('.', '')])
                                    .reshape(4,4).T-world[i])) for i in joints)
        rows.append(dict(phase=web['phase'], native_vs_web_m=float(np.max(abs(np.array(web['positions'])-blender['positions']))),
                         web_vs_raw_m=float(np.max(abs(web['positions']-pos))),
                         native_vs_raw_m=blender['max_position_component_error_m'],
                         web_normal_component=float(np.max(abs(web['normals']-normal))),
                         web_joint_component=float(bone_error)))
    if not all(np.isfinite(list(row.values())).all() for row in rows):
        raise ValueError('Nonfinite consumer comparison')
    maxima = {k:max(row[k] for row in rows) for k in rows[0] if k != 'phase'}
    control = read(parent/'blender-parity.json')
    dense, parent_dense = (read(f/'native-whole-surface.json') for f in (out, parent))
    if (control['status'] != 'FAIL' or control['glb_sha256'] != PARENT_SHA or
            parent_dense['glb_sha256'] != PARENT_SHA or dense['glb_sha256'] != sha(path) or
            dense['vertices'] != equivalence['vertices'] or parent_dense['vertices'] != dense['vertices']):
        raise ValueError('Dense native geometry or parent control disagreement')
    passed = all(np.isfinite(v) and v < 1e-5 for v in maxima.values()) and dense['passed']
    report = dict(consumer_pass=bool(passed), overall='PARTIAL', deformation_resolved=False,
                  public_ready=False, anatomy_approved=False, movement_approved=False, tolerance=1e-5,
                  glb_sha256=sha(path), parent_sha256=PARENT_SHA, poses=rows, maximum=maxima,
                  dense_native_component_m=dense['maximum_component_m'],
                  parent_dense_native_component_m=parent_dense['maximum_component_m'],
                  blender=native['blender'], chromium=chromium['browser'])
    (out/'consumer-comparison.json').write_text(json.dumps(report, indent=2))
    print('Strict consumer comparison:', maxima, 'PASS' if passed else 'FAIL', flush=True)
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    raise SystemExit(0 if verify(parser.parse_args().run) else 2)
