"""Bind glass-box geometry measurements, matched held captures and consumer validation."""

import argparse
from pathlib import Path

import numpy as np

from hand_capabilities import ROOT, digest, output_path
from hand_contact_alignment import case_data
from hand_elbow_calibration import extra_pair_scopes
from hand_elbow_diagnostics import arm_crossing_pairs
from hand_elbow_surface import DEFAULT, PRIOR, SEED_SHA, SurfaceField, as_set, paired_gaps, read
from hand_elbow_surface_trial import hits, in_partition
from hand_grip_motion import PARITY_LIMIT_M, parity_samples
from hand_index_feasibility import write_json


CASES = dict(control='Original held elbow',combined='Previous combined hold',placement='Full-surface arm placement',
             weights='Rest-ordered crease planes',nearest='Nearest crease planes',joint='Joint clearance trial')


def torso_clearance(folder):
    """Measure the closest actual triangles after the torso intersections clear."""
    field = SurfaceField()
    pairs = field.pairs[field.torso_face[field.pairs].any(axis=1)]
    cases = {}
    for ident in ('combined', 'placement', 'joint'):
        path = folder / (ident + '.glb')
        measurement = read(folder / (ident + '-measurement.json'))
        sha = digest(path)
        if sha != measurement['glb_sha256']:
            raise ValueError('Unbound surface measurement for ' + ident)
        points = case_data(path)['posed']
        raw = as_set(hits(points, field.tri, pairs)[0])
        if len(raw) != measurement['expanded']['torso_raw']:
            raise ValueError('Torso crossing count differs from decoded endpoint scan')
        proper = np.array([tuple(pair) in raw for pair in pairs])
        gaps = paired_gaps(points, field.tri, pairs, proper)
        closest = int(np.argmin(gaps))
        cases[ident] = dict(glb_sha256=sha, proper_pairs=len(raw),
                            minimum_gap_m=float(gaps[closest]), face_ids=pairs[closest].tolist())
    write_json(folder/'torso-clearance.json', dict(
        field_sha256=digest(folder/'collision-field.json'), pairs=len(pairs), cases=cases,
        scope='Minimum Euclidean triangle gap among swept nonadjacent torso-influenced pairs at the decoded hold.'))


def bundle(folder):
    if (folder/'manifest.json').exists():
        raise FileExistsError('Use a fresh run')
    s = SurfaceField()
    ref = read(PRIOR/'manifest.json')['cases'][0]
    entries,parity,decisions = [],[],{}
    for ident,label in CASES.items():
        row = read(folder/(ident+'-measurement.json'))
        path = folder/(ident+'.glb')
        if digest(path)!=row['glb_sha256'] or ident=='combined' and digest(path)!=SEED_SHA:
            raise ValueError('Unbound pose measurements')
        case = case_data(path)
        raw = np.array(row['expanded']['raw'],dtype=int).reshape(-1,2)
        for scope in extra_pair_scopes(s.study).values():
            reported,_ = arm_crossing_pairs(case['posed'],s.tri,s.weld,scope)
            if reported!=int(in_partition(raw,scope,len(s.tri)).sum()):
                raise ValueError('Supplemental proper crossings missing from fresh endpoint scan')
        entry = {k:ref[k] for k in ('handFrame','contextFocus','contextDistance','wristFocus','focus','fingerFocus','contactDistance')}
        entry.update(id=ident,name=label,glb=path.name,sha256=row['glb_sha256'],notes='Experimental static upper-limb comparison.')
        entries.append(entry)
        parity.append(parity_samples(folder,entry,[(0.,case['world'],case['posed'])],s.study.grip))
        decisions[ident] = dict(glb_sha256=digest(path),measurement_sha256=digest(folder/(ident+'-measurement.json')),
            geometric_gate_a=row['geometry_gate'],wider_strain_pass=row['wider_strain_pass'],grip_pass=row['geometry']['grip_pass'])
    manifest = folder/'manifest.json'
    write_json(manifest,dict(schema='hand-capabilities/1',bilateral_allowed=False,side='L',cameraDistance=.47,cases=entries))
    write_json(folder/'parity-samples.json',dict(manifest_sha256=digest(manifest),cases=parity))
    write_json(folder/'decision.json',dict(checkpoint='64c6ec8',manifest_sha256=digest(manifest),cases=decisions,
        held_gate='BLOCKED' if not any(c['geometric_gate_a'] for c in decisions.values()) else 'PENDING CONSUMERS',
        human_approved=False,exercise_approved=False,accepted_articulated_range_deg=None))


def seal(folder,repeat,protection,notes):
    manifest = folder/'manifest.json'
    decision = read(folder/'decision.json')
    if folder.resolve()==repeat.resolve() or decision['held_gate']!='BLOCKED':
        raise ValueError('This results seal requires an independent build and a blocked trial')
    m = digest(manifest)
    entries = read(manifest)['cases']
    checks = {}
    source = ['manifest.json','decision.json','parity-samples.json','collision-field.json','neighborhood.npz',
              'representation.json','reference-space.json']
    for item in entries:
        ident = item['id']
        source.extend([item['glb'],ident+'-measurement.json',ident+'-0-surface.f32',ident+'-0-equipment.f32'])
    for name in source:
        sha = digest(folder/name)
        if digest(repeat/name)!=sha:
            raise ValueError('Independent build mismatch: '+name)
        checks[name] = sha
    for name in ('blender-parity.json','capture/browser.json'):
        consumer = read(folder/name)
        if (consumer['status']!='PASS' or consumer['manifest_sha256']!=m or consumer['samples_sha256']!=checks['parity-samples.json']
                or consumer['tolerance_m']!=PARITY_LIMIT_M or
                [(r['id'],r['glb_sha256']) for r in consumer['cases']]!=[(r['id'],r['sha256']) for r in entries]):
            raise ValueError('Stale or incomplete consumer evidence')
        for case in consumer['cases']:
            if not case['passed'] or len(case['samples'])!=1 or not case['samples'][0]['passed']:
                raise ValueError('Consumer correspondence failed')
            sample = case['samples'][0]
            if sample['time'] != 0 or any(not 0 <= sample[key] < PARITY_LIMIT_M
                                          for key in ('surface_m', 'equipment_m', 'joint_m')):
                raise ValueError('Held sample exceeds the correspondence limit')
        checks[name] = digest(folder/name)
    preservation = read(protection)
    if (preservation['status']!='PASS' or preservation['changed'] or preservation['unique_files']!=24612
            or preservation['start_sha256']!='6535c70a8cf3818a74b679e6a40d33ad8418a36b7329c08f5f390ef3262e5e82'
            or digest(ROOT/preservation['start'])!=preservation['start_sha256']):
        raise ValueError('Baseline preservation failed')
    gallery = read(folder/'surface-render.json')
    if gallery['case_order'] != list(CASES) or gallery['human_approved']:
        raise ValueError('Gallery case list or approval state differs')
    for base, bindings in ((ROOT, gallery['inputs']), (folder, gallery['outputs'])):
        if any(digest(base/name) != sha for name, sha in bindings.items()):
            raise ValueError('Gallery evidence changed after rendering')
    checks['surface-render.json'] = digest(folder/'surface-render.json')
    rows = []
    for item in entries:
        ident = item['id']
        check = read(folder/(item['glb']+'.gltf.json'))
        if check['glb_sha256']!=item['sha256'] or check['issues']['numErrors']:
            raise ValueError('glTF validation failed')
        checks[item['glb']+'.gltf.json'] = digest(folder/(item['glb']+'.gltf.json'))
        rows.append(dict(id=ident,glb_sha256=item['sha256'],technical_pass=False,status='Held arm intersections',
                         grip_pass=decision['cases'][ident]['grip_pass']))
    write_json(folder/'validation.json',dict(schema='hand-capabilities-validation/1',manifest_sha256=m,cases=rows,
        historical_gate_a='BLOCKED',expanded_upper_limb='BLOCKED',movement='BLOCKED',human_approved=False,
        preservation_sha256=digest(protection),evidence_sha256=checks,repeat_run=repeat.name))
    write_json(folder/'visual-review.json',dict(schema='hand-capabilities-visual-review/1',manifest_sha256=m,
        validation_sha256=digest(folder/'validation.json'),cases={r['id']:dict(visual='PARTIAL — held pose',
        notes=notes if r['id']=='joint' else 'See the matched surface comparisons for this held case.') for r in rows}))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('bundle','seal','torso-clearance'))
    parser.add_argument('--run',default=DEFAULT)
    parser.add_argument('--repeat')
    parser.add_argument('--preservation',type=Path)
    parser.add_argument('--notes')
    args = parser.parse_args()
    if args.action=='bundle':
        bundle(output_path(args.run))
    elif args.action=='torso-clearance':
        torso_clearance(output_path(args.run))
    elif args.repeat and args.preservation and args.notes:
        seal(output_path(args.run),output_path(args.repeat),args.preservation,args.notes)
    else:
        parser.error('Seal requires a repeat build, preservation proof and visual observations')
