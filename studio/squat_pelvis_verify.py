"""Measure a new pelvis skin and combine its independent geometry and consumer evidence."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from squat_arm_clearance import measure as arm_clearance
from squat_contact import CONTROL, sole_regions
from squat_contact_build import dump
from squat_contact_measure import geometry, measure
from squat_counterbalance_measure import measure as arm_path
from squat_pelvis_audit import PARENT, PARENT_SHA, ROOT
from squat_pelvis_skin import MOTION
from hand_capabilities_validate import posed_vertices, sha
from hand_contact_geometry import closest_surface
from hand_elbow_field import crossing_depth
from qa_glb import run_qa, summarise
from validate_squat import audit_qa, strict_motion


def read(path):
    return json.loads(path.read_bytes())


def witness_geometry(model):
    records = []
    assets = {name:geometry(p) for name,p in [('parent',PARENT),('candidate',model)]}
    for seconds,faces in [(22/30,[84795,85341]),(46/30,[84439,85287])]:
        row = dict(seconds=seconds,faces=faces)
        for name,(data,clip) in assets.items():
            points = posed_vertices(data,clip.world(seconds))
            triangles = points[data['tri'][faces]]
            gap = closest_surface(triangles[:1],triangles[1:])['gap_m']
            straddle = crossing_depth(points,data['tri'],np.array([faces]))[0]
            row[name] = dict(triangle_gap_mm=1000*gap,edge_plane_margin_mm=1000*straddle)
        records.append(row)
    return records


def motion_checks(model):
    digest = sha(model)
    control, control_clip = geometry(CONTROL)
    regions = sole_regions(posed_vertices(control,control_clip.world(0)))
    data,clip = geometry(model)
    sole = measure(data,clip,regions)
    parent = read(PARENT.with_name('sole-motion.json'))['after']
    # Test the same sole IDs, joint trajectories and seam against the qualified
    # control values. The entire skinned surface also retains its floor bound.
    checks = {k: sole[k]==parent[k] for k in ('patches','knee_speeds','hip_drop_m','standing','bottom')}
    checks['closure'] = sole['max_skin_loop_error_mm']<=min(.1,parent['max_skin_loop_error_mm'])
    checks['floor'] = sole['min_skin_height_mm']>=max(-1.,parent['min_skin_height_mm'])
    path = arm_path(model)
    clearance = arm_clearance(model)
    checks['arm_path'] = path['status']=='PASS' and path['wrist_motion']==read(PARENT.with_name('arm-path.json'))['wrist_motion']
    checks['clearance'] = clearance['sampled_surfaces_separated']
    results,times = run_qa(str(model),read(model.with_name('recipe.json')))
    qa = dict(summary=summarise(results),results=results,samples=len(times))
    checks['qa'] = audit_qa(qa)[0] and qa['summary']['fails']==0
    strict = strict_motion(model)
    checks['strict_motion'] = strict['status']=='PASS'
    subprocess.run(['node','studio/validate_gltf.mjs',str(model)],cwd=ROOT,check=True)
    gltf = read(Path(str(model)+'.gltf.json'))
    inherited = read(Path(str(PARENT)+'.gltf.json'))['issues']
    warnings = lambda report: sorted(m['code'] for m in report['messages'] if m['severity']==1)
    checks['gltf'] = (gltf['glb_sha256']==digest and gltf['issues']['numErrors']==0
                      and not gltf['issues']['truncated'] and warnings(gltf['issues'])==warnings(inherited))
    return dict(glb_sha256=digest,checks={k:bool(v) for k,v in checks.items()},sole=sole,arm_path=path,arm_clearance=clearance,
                opengym=qa,strict_motion=strict,validator_issues=gltf['issues'])


def decision(folder):
    model = folder/PARENT.name
    digest = sha(model)
    provenance = read(folder/'provenance.json')
    movement = read(folder/'motion-checks.json')
    audit = read(folder/'crossings/audit.json')
    dense = read(folder/'shape-120hz.json')
    consumer = read(folder/'consumers/consumer-comparison.json')
    if (sha(PARENT)!=PARENT_SHA or digest!=movement['glb_sha256'] or digest!=provenance['glb_sha256']
            or provenance['parent_sha256']!=PARENT_SHA or sha(folder/MOTION)!=sha(PARENT.with_name(MOTION))
            or sha(folder/'recipe.json')!=sha(PARENT.with_name('recipe.json'))
            or provenance['motion_sha256']!=sha(folder/MOTION) or provenance['recipe_sha256']!=sha(folder/'recipe.json')
            or audit['parent_sha256']!=PARENT_SHA or audit['candidate_sha256']!=digest
            or sha(folder/'crossings/pairs.npz')!=audit['pairs_sha256']
            or audit['tool_sha256']!=sha(ROOT/'studio/squat_pelvis_audit.py')
            or dense['parent_sha256']!=PARENT_SHA or dense['candidate_sha256']!=digest
            or dense['tool_sha256']!=sha(ROOT/'studio/squat_pelvis_shape.py') or dense['samples']!=365
            or dense['quarter_samples']!=182 or dense['root_events']<=0
            or consumer['cases']['candidate']['sha256']!=digest or consumer['cases']['control']['sha256']!=PARENT_SHA):
        raise ValueError('Inconsistent source, model or evidence identity')
    for entry in [consumer['recording'],*consumer['browser']['captures'],
                  *(image for phase in consumer['views'].values() for image in phase['sections'])]:
        if sha(folder/'consumers'/entry['file'])!=entry['sha256']:
            raise ValueError('Changed consumer evidence: '+entry['file'])
    rows = audit['measurements']
    with np.load(PARENT.with_name('crossings')/'face-pairs.npz',allow_pickle=False) as parent:
        np.testing.assert_array_equal([r['seconds'] for r in rows],parent['seconds'])
    onset,bottom = rows[44],rows[92]
    if (len(rows)!=183 or not audit['full_key_and_midpoint_series'] or audit['frozen_proximal_faces']!=28162
            or bottom['proper']['parent']!=244 or bottom['corner']['parent']!=16
            or onset['named_margin_mm'][0][0]<=0 or bottom['named_margin_mm'][0][1]<=3):
        raise ValueError('Incomplete timeline or mismatched control witnesses')
    shape = {k:max(row['quality'][k]['incoming'] for row in rows)
             for k in ('edge_under_half','edge_over_double','area_under_tenth')}
    peak_fold = max(r['quality']['dihedral_change_deg']['maximum'] for r in rows)
    required = ('proper','margin','corner','corner_margin','outside_proper','outside_margin','outside_corner','outside_corner_margin')
    motion_gates = {'patches','knee_speeds','hip_drop_m','standing','bottom','closure','floor',
                    'arm_path','clearance','qa','strict_motion','gltf'}
    if set(movement['checks'])!=motion_gates:
        raise ValueError('Incomplete motion gates')
    checks = dict(no_incoming=all(row[k]['incoming']==0 for row in rows for k in required),
                  improved_bottom=bottom['proper']['candidate']<bottom['proper']['parent'],
                  named_witnesses_clear=onset['named_margin_mm'][1][0]==0 and bottom['named_margin_mm'][1][1]==0,
                  no_added_strain_or_collapse=not any(shape.values()), hinge_increase_within_10deg=peak_fold<=10,
                  quarter_keys_and_flattenings=dense['status']=='NO_NEW_SHAPE_FAILURES' and
                      not any(dense['peak_new'].values()) and dense['root_witnesses_over_10']==0,
                  native_and_browser=consumer['status']=='PASS' and consumer['limit_m']==1e-5,
                  **movement['checks'])
    return dict(scoped_engineering_status='PASS' if all(checks.values()) else 'PARTIAL',
                checks=checks,parent_sha256=PARENT_SHA,glb_sha256=digest,peak_added_fold_deg=peak_fold,
                max_new_shape_failures=shape, bottom_proper=bottom['proper'],bottom_corner=bottom['corner'],
                first_witness_margin_mm=onset['named_margin_mm'],bottom_witness_margin_mm=bottom['named_margin_mm'],
                witness_geometry=witness_geometry(model),
                all_sampled_surfaces_clear=all(row[k]['candidate']==0 for row in rows for k in required),
                evidence_sha256={n:sha(folder/n) for n in ('provenance.json','motion-checks.json','crossings/audit.json','shape-120hz.json','consumers/consumer-comparison.json')},
                movement_approved=False,appearance_approved=False,public_ready=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('motion','decision'))
    parser.add_argument('run_folder',type=Path)
    args = parser.parse_args()
    folder = args.run_folder.resolve()
    pelvis_runs = ROOT/'outputs/bodyweight-pelvis'
    residual_runs = ROOT/'outputs/bodyweight-residuals'
    if folder.parent == residual_runs and args.stage == 'motion':
        from squat_residuals import CONTROL_SHA, read_control
        read_control()
        provenance = read(folder/'provenance.json')
        from squat_knee_support import ABDOMEN_SHA, source
        if provenance['parent_sha256'] == ABDOMEN_SHA:
            source()
        if (provenance['parent_sha256'] not in (CONTROL_SHA, ABDOMEN_SHA)
                or provenance['glb_sha256'] != sha(folder/PARENT.name)
                or sha(folder/MOTION) != sha(PARENT.with_name(MOTION))
                or sha(folder/'recipe.json') != sha(PARENT.with_name('recipe.json'))):
            parser.error('Residual skin or normalized sources differ from the identified export')
    elif folder.parent != pelvis_runs:
        parser.error('Expected an isolated pelvis run or a residual skin motion check')
    if args.stage=='motion':
        result = motion_checks(folder/PARENT.name)
        dump(folder/'motion-checks.json',result)
        passed = all(result['checks'].values())
    else:
        result = decision(folder)
        dump(folder/'decision.json',result)
        passed = result['scoped_engineering_status']=='PASS'
    print(result['checks'])
    raise SystemExit(0 if passed else 2)
