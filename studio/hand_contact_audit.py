"""Recheck exported witness geometry and immutable baseline hashes, read-only."""
import argparse
import json
from pathlib import Path
import numpy as np

from hand_capabilities import ROOT, output_path, digest
from hand_contact_alignment import case_data, SOURCE
from head_support_validate import equipment_triangles, point_triangle_distances


def validate_witness(witness):
    for key in ('hand_point','equipment_point','hand_normal','equipment_normal'):
        value=np.asarray(witness[key],float)
        if value.shape!=(3,) or not np.isfinite(value).all():raise ValueError('Non-finite or malformed witness')
    if not np.isfinite(witness['gap_m']) or witness['gap_m']<0:raise ValueError('Invalid witness gap')
    for key in ('hand_face_index','equipment_face_index'):
        if type(witness[key]) is not int or witness[key]<0:raise ValueError('Invalid witness face')


def audit(run, protected, label=None):
    if label:output_path(label)
    folder=output_path(run);destination=folder/('artifact-audit'+('-'+label if label else '')+'.json')
    if destination.exists():raise FileExistsError('Refusing to overwrite audit')
    manifest=json.loads((folder/'manifest.json').read_text())
    validation=json.loads((folder/'validation.json').read_text())
    if validation['manifest_sha256']!=digest(folder/'manifest.json'):raise ValueError('Stale validation')
    before=case_data(SOURCE);records=[]
    # One frozen right-handed frame for every case: X across, Y palm normal,
    # Z longitudinal. It is the A-fit frame with columns reordered, not a
    # separate frame refitted to each equipment candidate.
    axes=manifest['cases'][0]['handFrame']
    across=np.array(axes['across']);across/=np.linalg.norm(across)
    normal=np.array(axes['normal']);normal/=np.linalg.norm(normal)
    basis=np.column_stack([across,normal,np.cross(across,normal)])
    if not np.allclose(basis.T@basis,np.eye(3),atol=1e-6,rtol=0):raise ValueError('Invalid common contact frame')
    reference=np.eye(4);reference[:3,:3]=basis
    reference[:3,3]=before['world'][before['clip'].by_name['wrist.L']][:3,3]
    inverse=np.linalg.inv(reference)
    reference_point=lambda p:(inverse@np.r_[p,1])[:3].tolist()
    for entry in manifest['cases']:
        path=folder/entry['glb'];record=next(r for r in validation['cases'] if r['id']==entry['id'])
        if digest(path)!=entry['sha256'] or entry['sha256']!=record['glb_sha256']:raise ValueError('Changed GLB')
        case=case_data(path);hand=case['posed'][case['data']['tri']]
        matrix=case['world'][case['clip'].by_name['Dumbbell']]
        local=equipment_triangles(case['g'],case['b']);equipment=local@matrix[:3,:3].T+matrix[:3,3]
        maximum=0.;normal_error=0.;count=0
        for region in record['contacts'].values():
            for key in ('nearest_equipment','shaft'):
                witness=region[key];validate_witness(witness);count+=1
                for name,triangles in (('hand',hand),('equipment',equipment)):
                    triangle=triangles[witness[name+'_face_index']]
                    point=np.array(witness[name+'_point'])
                    maximum=max(maximum,float(point_triangle_distances(point[None],triangle[None])[0,0]))
                    normal=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0]);normal/=np.linalg.norm(normal)
                    normal_error=max(normal_error,float(np.max(abs(normal-witness[name+'_normal']))))
                maximum=max(maximum,abs(np.linalg.norm(np.array(witness['hand_point'])-witness['equipment_point'])-witness['gap_m']))
        arm=entry['contactAlignment']['arm']
        if arm:
            start,end=arm['changed_binary_span']
            if case['b'][:start]!=before['b'][:start] or case['b'][end:]!=before['b'][end:]:raise ValueError('Unexpected binary change')
        elif case['b']!=before['b']:raise ValueError('Fixed-pose binary changed')
        if maximum>1e-8 or normal_error>1e-8:raise ValueError('Surface witness mismatch')
        reference_contacts={}
        for name,region in record['contacts'].items():
            reference_contacts[name]={}
            for target in ('nearest_equipment','shaft'):
                w=region[target]
                reference_contacts[name][target]=dict(hand_point=reference_point(w['hand_point']),equipment_point=reference_point(w['equipment_point']),
                    hand_normal=(basis.T@w['hand_normal']).tolist(),equipment_normal=(basis.T@w['equipment_normal']).tolist(),gap_m=w['gap_m'])
        records.append(dict(id=entry['id'],witness_pairs=count,maximum_witness_error_m=maximum,
                            maximum_normal_error=normal_error,binary_scope_pass=True,
                            in_reference_frame=dict(equipment_matrix=(inverse@matrix).tolist(),
                                arm_joint_matrices={n:(inverse@case['world'][case['clip'].by_name[n]]).tolist() for n in ('wrist.L','lowerarm01.L','lowerarm02.L')},
                                palm_axes={n:(basis.T@record['frame'][n]).tolist() for n in ('across','normal','longitudinal')},
                                joint_positions={n:reference_point(p) for n,p in record['frame']['joint_positions'].items()},contacts=reference_contacts)))
    hashes=json.loads(Path(protected).read_text());changed=[]
    for name,expected in hashes.items():
        path=ROOT/name
        if not path.is_file() or digest(path)!=expected:changed.append(name)
    if changed:raise ValueError('Protected evidence changed: '+repr(changed))
    result=dict(status='PASS',manifest_sha256=digest(folder/'manifest.json'),validation_sha256=digest(folder/'validation.json'),
                script_sha256=digest(__file__),protected_manifest_sha256=digest(protected),protected_files=len(hashes),changed=[],cases=records,
                common_contact_frame=dict(to_world=reference.tolist(),units='metres',axes='X across; Y palm normal; Z longitudinal; origin original wrist; equipment local +X follows shaft'),
                scope='Witness membership and winding normals, permitted binary span, and protected file hashes; not grip acceptance.')
    destination.write_text(json.dumps(result,indent=2));return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True);parser.add_argument('--protected',type=Path,required=True);parser.add_argument('--label')
    args=parser.parse_args();print(json.dumps(audit(args.run,args.protected,args.label),indent=2))
