"""Isolated hand transform recipes and output guard; no Blender dependency."""
from pathlib import Path
import sys
import unittest
import json
import tempfile
from unittest.mock import patch
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_capabilities import output_path,signed_roll,unit,LANE,CASES,THUMB_CASES,digest,support_prerequisites,support_translation,lower_head_base_translation,require_reviewed_poses,cupping_child,flexion_direction_pair,DEFAULT_CUPPING_TESTS,CLOSURE_CASES,reviewed_component_groups


class HandCapabilityRecipeTests(unittest.TestCase):
    def test_component_sources_require_unique_complete_reviewed_ownership(self):
        with tempfile.TemporaryDirectory() as temp,patch('hand_capabilities.LANE',Path(temp)),patch('hand_capabilities.support_prerequisites') as review:
            for run,ids in {'a':['cup'],'b':['ring','tip'],'duplicate':['cup']}.items():
                p=Path(temp)/run;p.mkdir();(p/'manifest.json').write_text(json.dumps({'cases':[{'id':i} for i in ids]}))
            review.side_effect=lambda run,ids:dict(run=run)
            groups=reviewed_component_groups(['a','b'],['cup','ring','tip'])
            self.assertEqual([g['required'] for g in groups],[['cup'],['ring','tip']])
            review.assert_any_call('a',('cup',));review.assert_any_call('b',('ring','tip'))
            for runs,ids in [(['a'],['tip']),(['a','duplicate'],['cup']),(['a','a'],['cup']),(['a','b'],['cup'])]:
                with self.assertRaises(ValueError):reviewed_component_groups(runs,ids)
            review.side_effect=ValueError('Stale/failed visual evidence')
            with self.assertRaises(ValueError):reviewed_component_groups(['a','b'],['cup','ring'])

    def test_terminal_flexion_requires_explicit_proxy_and_preserves_old_default(self):
        self.assertEqual(flexion_direction_pair('finger4-3.L','distal-flexion'),('finger4-2.L','finger4-3.L'))
        self.assertEqual(flexion_direction_pair('finger4-2.L','digit-flexion'),('finger4-2.L','finger4-3.L'))
        for joint,axis in [('finger1-3.L','distal-flexion'),('finger4-3.R','distal-flexion'),('finger4-2.L','distal-flexion'),('finger4-3.L','digit-flexion')]:
            with self.assertRaises(ValueError):flexion_direction_pair(joint,axis)
        self.assertEqual(len(DEFAULT_CUPPING_TESTS),6)
        self.assertTrue(set(DEFAULT_CUPPING_TESTS).isdisjoint(CLOSURE_CASES))

    def test_lower_head_fixture_preserves_points_and_clears_nonpalm_body(self):
        points=np.array([[0.,0.,0.],[0.,0.,.01]])
        original=points.copy();palm=np.array([True,False])
        position,record=lower_head_base_translation(points,palm,np.zeros(3),*np.eye(3))
        np.testing.assert_array_equal(points,original)
        self.assertAlmostEqual(position[2]-.1255,.0104)
        self.assertAlmostEqual(record['selected']['palm_vertex_gap_m'],.0104)
        # Placement may fail the contact gate; it must never conceal the blocker.
        self.assertGreater(record['selected']['palm_vertex_gap_m'],.005)
        with self.assertRaises(ValueError):
            lower_head_base_translation(points,np.zeros(2,dtype=bool),np.zeros(3),*np.eye(3))

    def test_lower_head_flat_palm_clearance(self):
        points=np.array([[0.,0.,0.],[.01,.01,0.]])
        position,record=lower_head_base_translation(points,np.ones(2,dtype=bool),np.zeros(3),*np.eye(3))
        self.assertAlmostEqual(position[2]-.1255,.0004)
        self.assertAlmostEqual(record['selected']['palm_vertex_gap_m'],.0004)

    def test_cupping_axes_never_use_thumb_right_or_terminal_joint(self):
        self.assertEqual(cupping_child('metacarpal4.L'),'finger5-1.L')
        self.assertEqual(cupping_child('finger3-2.L'),'finger3-3.L')
        for name in ('finger1-1.L','finger2-1.R','finger2-3.L','wrist.L','metacarpal5.L'):
            with self.assertRaises(ValueError):cupping_child(name)

    def test_combination_requires_every_reviewed_component(self):
        with tempfile.TemporaryDirectory() as temp,patch('hand_capabilities.LANE',Path(temp)):
            folder=Path(temp)/'cup';folder.mkdir();manifest=folder/'manifest.json'
            rows=[{'id':name,'sha256':name+'-hash'} for name in ('cup-ring-ray','cup-pinky-ray')]
            manifest.write_text(json.dumps({'cases':rows}));pre={'run':'cup','manifest_sha256':digest(manifest)}
            require_reviewed_poses(rows,pre,('cup-ring-ray','cup-pinky-ray'))
            with self.assertRaises(ValueError):require_reviewed_poses(rows[:1],pre,('cup-ring-ray','cup-pinky-ray'))
            rows[1]['sha256']='different-palm-pose'
            with self.assertRaises(ValueError):require_reviewed_poses(rows,pre,('cup-ring-ray','cup-pinky-ray'))

    def test_signed_axial_roll_projects_off_axis_component(self):
        self.assertAlmostEqual(signed_roll([1,0,.2],[0,1,.3],[0,0,1]),np.pi/2)
        self.assertAlmostEqual(signed_roll([0,1,0],[1,0,0],[0,0,1]),-np.pi/2)
        self.assertAlmostEqual(signed_roll([0,1,0],[0,1,0],[0,0,1]),0)

    def test_degenerate_frame_rejected(self):
        for vector in ([0,0,0],[float('nan'),0,0]):
            with self.assertRaises(ValueError):unit(vector)
        with self.assertRaises(ValueError):signed_roll([0,0,1],[0,1,0],[0,0,1])

    def test_fresh_run_path_cannot_target_existing_lanes(self):
        for name in ('../equipment-library','/absolute','C:/outside','a/b',''):
            with self.assertRaises(ValueError):output_path(name)
        self.assertEqual(output_path('review-01'),LANE/'review-01')

    def test_no_bilateral_or_unsupported_contact_case_is_generated(self):
        self.assertEqual(CASES,('neutral','wrist-only-control','forearm-rotation','wrist-flexion'))

    def test_thumb_trials_are_bounded_single_root_changes(self):
        self.assertEqual({c['degrees'] for c in THUMB_CASES.values()},{-30,-20,-15,15,30})
        self.assertTrue(all(c['joint']=='finger1-1.L' and c['axis']=='thumb-plane' and c['base']=='forearm-rotation' for c in THUMB_CASES.values()))

    def test_support_placement_does_not_move_or_resize_hand(self):
        # Flat palm, shorter than exposed shaft: unchanged equipment rests 0.4 mm above it.
        points=np.array([[x,y,0.] for x in np.linspace(-.03,.03,7) for y in np.linspace(-.04,.06,401)])
        original=points.copy();mask=np.ones(len(points),dtype=bool)
        position,record=support_translation(points,mask,mask,np.zeros(3),np.array([1.,0,0]),np.array([0,1.,0]),np.array([0,0,1.]))
        np.testing.assert_array_equal(points,original)
        self.assertAlmostEqual(position[2],.0174,places=5)
        self.assertLess(record['selected']['palm_vertex_gap_m'],.001)

    def test_empty_support_region_is_rejected(self):
        points=np.zeros((3,3));mask=np.zeros(3,dtype=bool)
        with self.assertRaises(ValueError):support_translation(points,mask,mask,np.zeros(3),np.eye(3)[0],np.eye(3)[1],np.eye(3)[2])

    def test_changed_recipe_cannot_inherit_visual_review(self):
        with tempfile.TemporaryDirectory() as temp,patch('hand_capabilities.LANE',Path(temp)):
            folder=Path(temp)/'proof';folder.mkdir();manifest=folder/'manifest.json'
            rows=[{'id':id_,'sha256':id_+'-hash'} for id_ in ('neutral','forearm-rotation','wrist-flexion')]
            manifest.write_text(json.dumps({'cases':rows}));prerequisites={'run':'proof','manifest_sha256':digest(manifest)}
            require_reviewed_poses(rows,prerequisites)
            rows[1]['sha256']='unreviewed-new-pose'
            with self.assertRaises(ValueError):require_reviewed_poses(rows,prerequisites)

    def test_equipment_requires_the_selected_thumb_pose_bytes(self):
        with tempfile.TemporaryDirectory() as temp,patch('hand_capabilities.LANE',Path(temp)):
            folder=Path(temp)/'thumb';folder.mkdir();manifest=folder/'manifest.json'
            rows=[{'id':'thumb-plane-m15','sha256':'reviewed-thumb'}]
            manifest.write_text(json.dumps({'cases':rows}));prerequisites={'run':'thumb','manifest_sha256':digest(manifest)}
            require_reviewed_poses(rows,prerequisites,('thumb-plane-m15',))
            with self.assertRaises(ValueError):require_reviewed_poses([],prerequisites,('thumb-plane-m15',))
            rows[0]['sha256']='changed-thumb'
            with self.assertRaises(ValueError):require_reviewed_poses(rows,prerequisites,('thumb-plane-m15',))

    def test_support_requires_current_technical_visual_and_browser_evidence(self):
        with tempfile.TemporaryDirectory() as temp,patch('hand_capabilities.LANE',Path(temp)):
            folder=Path(temp)/'proof';folder.mkdir();(folder/'capture').mkdir()
            glb=folder/'neutral.glb';glb.write_bytes(b'fixture')
            manifest=folder/'manifest.json';manifest.write_text(json.dumps({'cases':[{'glb':glb.name,'sha256':digest(glb)}]}))
            validation=folder/'validation.json';data={'manifest_sha256':digest(manifest),'cases':[{'id':id_,'technical_pass':True} for id_ in ('neutral','forearm-rotation','wrist-flexion')]}
            validation.write_text(json.dumps(data))
            browser=folder/'capture/report.json';browser.write_text(json.dumps({'status':'PASS','file_sha256':{'manifest.json':digest(manifest)}}))
            review=folder/'visual-review.json';record={'manifest_sha256':digest(manifest),'validation_sha256':digest(validation),'browser_report_sha256':digest(browser),'cases':{c['id']:{'visual':'PASS engineering only'} for c in data['cases']}}
            review.write_text(json.dumps(record));self.assertEqual(support_prerequisites('proof')['run'],'proof')
            record['cases']['neutral']['visual']='FAIL';review.write_text(json.dumps(record))
            with self.assertRaises(ValueError):support_prerequisites('proof')
            record['cases']['neutral']['visual']='PASS';review.write_text(json.dumps(record))
            glb.write_bytes(b'changed')
            with self.assertRaises(ValueError):support_prerequisites('proof')
            glb.write_bytes(b'fixture');browser.write_text('{}')
            with self.assertRaises(ValueError):support_prerequisites('proof')
            validation.write_text('{}')
            with self.assertRaises((ValueError,KeyError)):support_prerequisites('proof')


if __name__=='__main__':unittest.main()
