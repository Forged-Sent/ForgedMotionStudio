"""Bind held-pose decisions to two independent builds and both consuming runtimes."""

import argparse
import json
from pathlib import Path

from hand_capabilities import digest, output_path
from hand_elbow_field import DEFAULT
from hand_elbow_calibration_gallery import verify
from hand_grip_motion import PARITY_LIMIT_M
from hand_index_feasibility import write_json


def read(path):
    return json.loads(path.read_bytes())


def seal(run,repeat,protection,notes):
    folder,other = output_path(run),output_path(repeat)
    if folder.resolve()==other.resolve():
        raise ValueError('A separate repeat build is required')
    manifest = folder/'manifest.json'
    if (folder/'validation.json').exists() or (folder/'visual-review.json').exists():
        raise FileExistsError('Held evidence already sealed')
    entries,gate,_captures,_supplemental = verify(folder,'combined')
    inputs = ['diagnosis.json','iterate-audit.json','gate-a.json','remaining-folds.json','manifest.json','parity-samples.json']
    for ident,row in entries.items():
        inputs.extend([row['glb'],ident+'-measurement.json',ident+'-0-equipment.f32',ident+'-0-surface.f32'])
    repeated = {}
    for name in inputs:
        if digest(folder/name)!=digest(other/name):
            raise ValueError('Repeat mismatch: '+name)
        repeated[name] = digest(folder/name)
    preservation = read(protection)
    if preservation['status']!='PASS' or preservation['changed'] or preservation['unique_files']<24095:
        raise ValueError('Protected files did not verify')
    if gate['gate_a']!='BLOCKED' or any(r['result']['gate_a'] for r in gate['cases'].values()):
        raise ValueError('This rejected-static review cannot promote a passing pose')
    expected = {k:r['sha256'] for k,r in entries.items()}
    files = [folder/'blender-parity.json',folder/'capture/browser.json']
    for path in files:
        result = read(path)
        if (result['status']!='PASS' or result['manifest_sha256']!=digest(manifest)
                or result['samples_sha256']!=digest(folder/'parity-samples.json') or result['tolerance_m']!=PARITY_LIMIT_M
                or {r['id']:r['glb_sha256'] for r in result['cases']}!=expected):
            raise ValueError('Unbound consumer result: '+path.name)
        for case in result['cases']:
            samples = case['samples']
            if (not case['passed'] or len(samples)!=1 or samples[0]['time']!=0 or not samples[0]['passed']
                    or not all(0<=samples[0][k]<PARITY_LIMIT_M for k in ('surface_m','equipment_m','joint_m'))):
                raise ValueError('Failed held-pose correspondence')
    status = []
    for k,sha in expected.items():
        checked = folder/(k+'.glb.gltf.json')
        validation = read(checked)
        if validation['glb_sha256']!=sha or validation['issues']['numErrors']:
            raise ValueError('Failed glTF verification')
        files.append(checked)
        status.append(dict(id=k,glb_sha256=sha,technical_pass=False,grip_pass=gate['cases'][k]['result']['grip'],
                      status='Held arm crossings exceed zero',control=k=='control'))
    review = folder/'validation.json'
    write_json(review,dict(schema='hand-capabilities-validation/1',manifest_sha256=digest(manifest),cases=status,
        gate_a='BLOCKED',movement='BLOCKED',human_approved=False,repeat_run=repeat,repeat_sha256=repeated,
        preservation_sha256=digest(protection),checks_sha256={p.relative_to(folder).as_posix():digest(p) for p in files}))
    write_json(folder/'visual-review.json',dict(schema='hand-capabilities-visual-review/1',
        manifest_sha256=digest(manifest),validation_sha256=digest(review),cases={
        k:dict(visual='PARTIAL — held silhouette only',notes=notes if k=='combined' else
               'Held comparison. Intersecting surfaces remain in the measured arm scope.') for k in entries}))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    parser.add_argument('--repeat',required=True)
    parser.add_argument('--preservation',type=Path,required=True)
    parser.add_argument('--visual-notes',required=True)
    args = parser.parse_args()
    seal(args.run,args.repeat,args.preservation,args.visual_notes)
