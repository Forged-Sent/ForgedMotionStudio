"""Independent hand diagnostics distinguish rigid transport from skin folding."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_capabilities_validate import (LANE,candidate_path,causal_assessment,
    manifest_path,masks,node_parity,preservation,rigid_core_error,screen,matched_endpoint,
    articulation_target,articulation_errors,posed_vertices,cupping_target,cupping_errors,support_surface)


class HandCapabilitiesContracts(unittest.TestCase):
    def test_lower_head_support_selects_outer_cap_of_world_lowest_head(self):
        def cap(x):return [[x,-.02,-.02],[x,.02,-.02],[x,0,.02]]
        parts=[dict(center=np.array([x,0,0]),triangles=np.array([cap(x-.0275),cap(x+.0275)])) for x in (-.098,.098)]
        matrix=np.eye(4);matrix[:3,:3]=[[0,-1,0],[1,0,0],[0,0,1]]
        selected=support_surface(parts,matrix,'lower-head-base')
        np.testing.assert_allclose(selected[:,:,0],-.1255)
        np.testing.assert_allclose(support_surface(parts,matrix,'upper-head-underside')[:,:,0],.0705)
        matrix[:3,:3]=[[0,1,0],[-1,0,0],[0,0,1]]
        np.testing.assert_allclose(support_surface(parts,matrix,'lower-head-base')[:,:,0],.1255)
        with self.assertRaises(ValueError):support_surface(parts[:1],matrix,'lower-head-base')
        with self.assertRaises(ValueError):support_surface(parts,matrix,'unknown')

    def cupping_fixture(self):
        _,base,_=self.thumb_fixture();names=base['clip'].by_name;parent=base['clip'].parent;world=base['world']
        for digit in range(2,6):
            for segment in (1,2,3):
                name=f'finger{digit}-{segment}.L'
                if name not in names:names[name]=len(names)
                i=names[name];world[i]=np.eye(4);world[i][:3,3]=[(3-digit)*.02,.1+(segment-1)*.025,0]
                parent[i]=names['wrist.L'] if segment==1 else names[f'finger{digit}-{segment-1}.L']
            name=f'metacarpal{digit-1}.L';names[name]=len(names);world[names[name]]=np.eye(4)
            world[names[name]][:3,3]=[(3-digit)*.01,.04,0];parent[names[name]]=names['wrist.L']
            parent[names[f'finger{digit}-1.L']]=names[name]
        return base

    def test_cupping_derives_axis_and_preserves_thumb_and_unselected_digits(self):
        base=self.cupping_fixture();names=base['clip'].by_name
        spec=dict(base='thumb-plane-m20',rotations=[dict(joint='finger3-1.L',axis='digit-flexion',degrees=15)])
        target,affected,axes=cupping_target(spec,base,'L')
        self.assertLess(target[names['finger3-2.L']][2,3],0)
        np.testing.assert_allclose(target[names['finger3-1.L']][:3,3],base['world'][names['finger3-1.L']][:3,3])
        for name in ('finger1-1.L','finger1-2.L','finger2-1.L','finger5-2.L'):
            np.testing.assert_array_equal(target[names[name]],base['world'][names[name]])
        self.assertEqual(affected,{names[f'finger3-{i}.L'] for i in (1,2,3)})

    def test_cupping_rejects_duplicate_reverse_order_or_unsupported_dof(self):
        base=self.cupping_fixture()
        def rotation(joint='finger3-1.L',axis='digit-flexion',degrees=15):return dict(joint=joint,axis=axis,degrees=degrees)
        invalid=[[rotation(),rotation()],[rotation('finger3-2.L'),rotation()],
                 [rotation('finger1-1.L')],[rotation('finger3-3.L')],[rotation('finger3-1.R')],
                 [rotation(axis='palm-longitudinal')],[rotation(degrees=31)],[rotation(degrees=float('nan'))]]
        for rows in invalid:
            with self.assertRaises(ValueError):cupping_target(dict(base='thumb-plane-m20',rotations=rows),base,'L')
        rows=[rotation('metacarpal2.L','palm-longitudinal',-10),rotation(),rotation('finger3-2.L')]
        target,_,_=cupping_target(dict(base='thumb-plane-m20',rotations=rows),base,'L')
        self.assertTrue(all(np.isfinite(m).all() for m in target.values()))

    def test_distal_proxy_preserves_pivot_and_moves_only_terminal_subtree(self):
        base=self.cupping_fixture();names=base['clip'].by_name
        spec=dict(base='thumb-plane-m20',rotations=[dict(joint='finger4-3.L',axis='distal-flexion',degrees=15)])
        target,affected,axes=cupping_target(spec,base,'L');dip=names['finger4-3.L']
        self.assertEqual(affected,{dip})
        np.testing.assert_allclose(target[dip][:3,3],base['world'][dip][:3,3],atol=1e-15)
        # A point beyond the DIP bends toward this fixture's palm normal (-Z).
        tip=np.array([0,.02,0,1.])
        self.assertLess((target[dip]@tip)[2],(base['world'][dip]@tip)[2])
        for i in base['world']:
            if i!=dip:np.testing.assert_array_equal(target[i],base['world'][i])
        self.assertIn('geometric proxy',axes[0]['axis_definition'])

    def test_distal_axis_rejects_wrong_joint_axis_and_reversed_ancestry(self):
        base=self.cupping_fixture()
        def row(joint,axis):return dict(joint=joint,axis=axis,degrees=15)
        invalid=[[row('finger4-2.L','distal-flexion')],[row('finger4-3.L','digit-flexion')],
                 [row('finger4-3.L','palm-longitudinal')],[row('finger1-3.L','distal-flexion')],
                 [row('finger4-3.R','distal-flexion')],[row('metacarpal3.L','distal-flexion')],
                 [row('finger4-3.L','distal-flexion'),row('finger4-2.L','digit-flexion')]]
        for rotations in invalid:
            with self.assertRaises(ValueError):cupping_target(dict(base='thumb-plane-m20',rotations=rotations),base,'L')

    def test_cupping_full_mesh_and_all_local_dofs_cannot_be_waived(self):
        base=self.cupping_fixture();names=base['clip'].by_name;parent=base['clip'].parent;world=base['world']
        ordered=sorted(names,key=names.get);positions=[];indices=[]
        for name in ['wrist.L']+[f'finger{d}-1.L' for d in range(1,6)]:
            i=names[name]
            for offset in ((0,0,0),(.003,0,0),(0,.003,0)):
                positions.append(world[i][:3,3]+offset);indices.append([i,0,0,0])
        data=dict(names=ordered,joints=list(range(len(ordered))),ibm=np.array([np.linalg.inv(world[i]) for i in range(len(ordered))]),
                  tri=np.arange(len(positions)).reshape(-1,3),attributes=dict(POSITION=np.array(positions),JOINTS_0=np.array(indices),WEIGHTS_0=np.tile([1.,0,0,0],(len(positions),1))))
        base['data']=data;base['posed']=posed_vertices(data,world)
        base['local']={n:np.linalg.inv(world[parent[i]])@world[i] if i in parent else world[i] for n,i in names.items()}
        spec=dict(base='thumb-plane-m20',rotations=[dict(joint='finger3-1.L',axis='digit-flexion',degrees=15)])
        target,_,_=cupping_target(spec,base,'L')
        case=dict(data=data,world=target,clip=base['clip'],posed=posed_vertices(data,target),
                  local={n:np.linalg.inv(target[parent[i]])@target[i] if i in parent else target[i] for n,i in names.items()})
        regions=masks(data,'L')
        self.assertTrue(cupping_errors(spec,base,case,regions)[0]['passed'])
        case['local']['finger2-1.L'][0,3]+=.001
        self.assertFalse(cupping_errors(spec,base,case,regions)[0]['passed'])
        case['local']['finger2-1.L'][0,3]-=.001;case['posed'][0,0]+=.00002
        self.assertFalse(cupping_errors(spec,base,case,regions)[0]['passed'])

    def thumb_fixture(self):
        names={n+'.L':i for i,n in enumerate(('wrist','finger1-1','finger1-2','finger2-1','finger3-1','finger5-1'))}
        positions=((0,0,0),(.02,.02,0),(.04,.03,.02),(.02,.1,0),(0,.1,0),(-.02,.1,0))
        world={i:np.eye(4) for i in range(6)}
        for i,p in enumerate(positions):world[i][:3,3]=p
        parent={1:0,2:1,3:0,4:0,5:0}
        local={n:np.linalg.inv(world[parent[i]])@world[i] if i in parent else world[i] for n,i in names.items()}
        data=dict(names=list(names),joints=list(range(6)),ibm=np.array([np.linalg.inv(world[i]) for i in range(6)]),
                  attributes={'POSITION':np.array([[.04,.03,.02]]),'JOINTS_0':np.array([[2,0,0,0]]),'WEIGHTS_0':np.array([[1.,0,0,0]])})
        base=dict(world=world,clip=SimpleNamespace(by_name=names,parent=parent),local=local,data=data)
        spec=dict(joint='finger1-1.L',axis='thumb-plane',degrees=-15,base='forearm-rotation')
        target,_=articulation_target(spec,world,names,parent,'L')
        case=dict(world=target,clip=base['clip'],data=data,posed=posed_vertices(data,target),
                  local={n:np.linalg.inv(target[parent[i]])@target[i] if i in parent else target[i] for n,i in names.items()})
        return spec,base,case

    def test_isolated_thumb_target_rejects_changed_other_digit_or_mesh(self):
        spec,base,case=self.thumb_fixture()
        self.assertTrue(articulation_errors(spec,base,case,'L')['passed'])
        case['local']['finger2-1.L'][0,3]+=.001
        self.assertFalse(articulation_errors(spec,base,case,'L')['passed'])
        spec,base,case=self.thumb_fixture();case['posed'][0,0]+=.00002
        self.assertFalse(articulation_errors(spec,base,case,'L')['passed'])

    def test_isolated_thumb_rejects_wrong_axis_transform_and_invalid_contract(self):
        spec,base,case=self.thumb_fixture()
        self.assertFalse(articulation_errors({**spec,'axis':'longitudinal'},base,case,'L')['passed'])
        for change in ({'axis':'invented'},{'degrees':31},{'degrees':float('nan')},{'degrees':True},
                       {'joint':'finger2-1.L'},{'base':'neutral'}):
            with self.assertRaises(ValueError):articulation_errors({**spec,**change},base,case,'L')
        self.assertTrue(np.isfinite(articulation_target({**spec,'degrees':-20},base['world'],base['clip'].by_name,base['clip'].parent,'L')[1]).all())

    def test_control_must_reach_same_orientation_and_position(self):
        a=np.eye(4);b=a.copy()
        self.assertTrue(matched_endpoint(a,b)['passed'])
        b[:2,:2]=[[0.,-1.],[1.,0.]]
        self.assertFalse(matched_endpoint(a,b)['passed'])
        b=a.copy();b[0,3]=.00002
        self.assertFalse(matched_endpoint(a,b)['passed'])

    def test_rigid_core_compares_mesh_transport_not_just_bone_origins(self):
        before=np.array([[0.,0,0],[.1,0,0],[0,.1,0]])
        transform=np.array([[0.,-1,0,1],[1,0,0,2],[0,0,1,3],[0,0,0,1]])
        after=(np.c_[before,np.ones(3)]@transform.T)[:,:3]
        mask=np.array([True,True,False])
        self.assertLess(rigid_core_error(before,after,np.eye(4),transform,mask),1e-12)
        after[1,0]+=.002
        self.assertAlmostEqual(rigid_core_error(before,after,np.eye(4),transform,mask),.002)
        with self.assertRaises(ValueError):rigid_core_error(before,after,np.eye(4),transform,np.zeros(3,bool))

    def test_boundary_core_and_index_metacarpal_are_distinct(self):
        names=['wrist.L','lowerarm02.L','finger1-1.L','metacarpal1.L','finger2-1.L']
        weights=np.array([[1.,0,0,0],[.5,.5,0,0],[.99,.01,0,0],[.5,.5,0,0],[1,0,0,0]])
        indices=np.array([[0,1,2,3],[0,1,2,3],[0,1,2,3],[2,3,0,1],[3,0,1,2]])
        result=masks({'attributes':{'JOINTS_0':indices,'WEIGHTS_0':weights},'names':names},'L')
        np.testing.assert_array_equal(result['core'],[True,False,False,True,True])
        np.testing.assert_array_equal(result['wrist_boundary'],[False,True,False,False,False])
        self.assertTrue(result['thumb_web'][3])
        self.assertFalse(result['thumb_web'][4])

    def test_screen_cannot_pass_empty_or_severely_folded_region(self):
        record=dict(ordinary_edges=4,triangles=2,minimum=.5,maximum=2.,triangles_below_tenth_area=0)
        self.assertTrue(screen(record))
        for key,value in [('ordinary_edges',0),('triangles',0),('minimum',.49),('maximum',2.01),('triangles_below_tenth_area',1)]:
            self.assertFalse(screen({**record,key:value}))

    def test_node_parity_requires_all_joints_and_finite_points(self):
        names={'wrist.L':0,'finger1-1.L':1};world={0:np.eye(4),1:np.eye(4)}
        expected={name:[0,0,0] for name in names}
        self.assertTrue(node_parity(expected,world,names)['passed'])
        expected['wrist.L'][0]=.00002
        self.assertFalse(node_parity(expected,world,names)['passed'])
        expected['wrist.L'][0]=float('nan')
        with self.assertRaises(ValueError):node_parity(expected,world,names)
        with self.assertRaises(ValueError):node_parity({},world,names)

    def test_every_attribute_and_bind_is_preserved(self):
        baseline=dict(names=['wrist.L'],attributes={'POSITION':np.array([[0.,0,0]]),'WEIGHTS_0':np.array([[1.,0,0,0]])},
                      tri=np.array([[0,0,0]]),ibm=np.eye(4)[None])
        preservation(deepcopy(baseline),baseline)
        changed=deepcopy(baseline);changed['ibm'][0,0,3]=.001
        with self.assertRaises(AssertionError):preservation(changed,baseline)
        changed=deepcopy(baseline);changed['attributes']['POSITION'][0,0]=.001
        with self.assertRaises(AssertionError):preservation(changed,baseline)

    def test_causality_does_not_blame_weights_when_transforms_fail(self):
        checks={key:True for key in ('preservation','bone_lengths','orthonormal_transforms','blender_node_parity','hand_local_dofs','rigid_core','wrist_boundary_screen','thumb_web_screen')}
        checks['wrist_boundary_screen']=False
        self.assertIn('coupled hypotheses',causal_assessment(checks,False))
        checks['rigid_core']=False
        self.assertIn('do not attribute',causal_assessment(checks,False))

    def test_reports_and_inputs_cannot_escape_run(self):
        with self.assertRaises(ValueError):manifest_path(LANE.parent/'equipment-library/manifest.json')
        self.assertEqual(manifest_path(LANE/'fixture/manifest.json'),(LANE/'fixture/manifest.json').resolve())
        with self.assertRaises(ValueError):candidate_path(LANE/'fixture','../baseline.glb')


if __name__=='__main__':unittest.main()
