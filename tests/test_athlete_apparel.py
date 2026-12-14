"""Local asset checks for the actual skinned, owner-branded squat derivative."""
import json
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
import athlete_apparel as outfit
import athlete_armhole as armhole
from athlete_apparel_bind import components, piercings
import athlete_proof as proof
import athlete_frame_check as frame_check
import athlete_print_check as print_check
from athlete_garments import (balance_panel, cuff_axes, cut, distribute_cuff_strain, panel_clearance, relax_seam, seam_allowance,
                              settle_cuffs, shorten_diagonals, turn_edge)
from athlete_graphite import LANE, digest, image_bytes
from athlete_prints import texel_faces, verify_prints
from athlete_shorts_check import CONTROL_SHA, RELIEVED_SHA, SETTLED_SHA, outline_step, panel_strain, strain
from athlete_tee_check import bend, hinges, stretch
from athlete_tee_strain import compare_poses, geometry
from athlete_yoke import bridge_fold, share_tension, support_shirt
from heatsy_gltf import accessor, load


OUT = LANE / 'apparel-v1'
PRIOR = LANE / 'apparel-v3'
PRINTS = LANE / 'apparel-v4'
TURNED = LANE / 'apparel-v5'
PANEL = LANE / 'apparel-v6'
LINED = LANE / 'apparel-v7'
EYES = LANE / 'apparel-v9'
CURRENT = LANE / 'apparel-v11'
CREASES = LANE / 'apparel-v12'
NEUTRAL = LANE / 'apparel-v13'
SETTLED = LANE / 'apparel-v14'
RELIEVED = LANE / 'apparel-v15'
SLIDING = LANE / 'apparel-v16'


class ApparelTests(unittest.TestCase):
    @unittest.skipUnless((SLIDING / outfit.MODEL).exists(), 'Requires local v16 shorts')
    def test_cuffs_include_high_lining_and_keep_low_shell_rows(self):
        doc, blob = load(SLIDING / outfit.MODEL)
        part, = doc['meshes'][2]['primitives']
        tri = accessor(doc, blob, part['indices']).reshape(-1, 3)
        attrs = {k: accessor(doc, blob, part['attributes'][k])
                 for k in ('POSITION', 'TEXCOORD_0')}
        low = np.flatnonzero(attrs['POSITION'][:, 1] < .75)
        trim = np.flatnonzero(attrs['TEXCOORD_0'][:, 1] >= .75)
        self.assertEqual(len(np.setdiff1d(trim, low)), 10)
        self.assertGreater(len(np.setdiff1d(low, trim)), 0)
        np.testing.assert_array_equal(frame_check.cuff_rows(attrs, tri), np.union1d(low, trim))
        with self.assertRaisesRegex(ValueError, 'facing topology'):
            frame_check.cuff_rows(attrs, tri[:-1])
        attrs['TEXCOORD_0'] = attrs['TEXCOORD_0'].copy()
        attrs['TEXCOORD_0'][trim[-1], 1] = .5
        with self.assertRaisesRegex(ValueError, 'facing UV'):
            frame_check.cuff_rows(attrs, tri)

    def test_early_shorts_keep_the_lower_shell_without_fabric_uvs(self):
        attrs = {'POSITION': np.array([[0., .74, 0.], [0., .75, 0.], [0., .7, 0.]])}
        shell = np.tile([0, 1, 2], (6557, 1))
        np.testing.assert_array_equal(frame_check.cuff_rows(attrs, shell), [0, 2])

    def test_armhole_keeps_every_fixed_neighbour_of_a_mobile_corner(self):
        bind = np.array([[.198,1.31,0], [.28,1.31,0], [.27,1.28,0],
                         [.29,1.28,0], [.19,1.30,0]])
        faces = np.array([[0,1,2], [0,2,4], [2,1,3]])
        # The last point is sewn trim inside the pocket. Vertex 3 belongs
        # only to fixed faces, but all other perimeter points must remain.
        ids, local, gain = armhole.armhole_patch(bind, faces, 4)
        np.testing.assert_array_equal(ids[local], faces[:2])
        np.testing.assert_array_equal(ids, [0,1,2,4])
        np.testing.assert_array_equal(gain, [1,0,0,0])
        with self.assertRaisesRegex(ValueError, 'Missing underarm'):
            armhole.armhole_patch(bind, faces, 0)

    def test_neighbour_can_collapse_while_the_donor_fold_improves(self):
        # Moving the shared corner opens the wide face, but flattens
        # the triangle on the opposite side of the same stitch.
        points = np.array([[0.,0,0], [2.,0,0], [0.,2,0], [0.,-.2,0]])
        faces = np.array([[0,1,2], [1,0,3]])
        lifted = points.copy()
        lifted[0,1] = -.19
        armhole.check_fan(points, lifted, faces[:1])
        with self.assertRaisesRegex(ValueError, 'fan'):
            armhole.check_fan(points, lifted, faces)
        # Absolute area alone misses a reflection and a long thin sliver.
        for scale in ([1,-1,1], [3,1/3,1]):
            with self.assertRaisesRegex(ValueError, 'fan'):
                armhole.check_fan(points, points*scale, faces)
        for value in (0, np.nan):
            invalid = points.copy()
            invalid[3,1] = value
            with self.assertRaisesRegex(ValueError, 'triangle'):
                armhole.check_fan(points, invalid, faces)

    def test_armhole_guard_samples_actual_skin_between_safe_keys(self):
        triangle = np.array([[0.,0,0], [1.,0,0], [.5,1.,0]])
        faces = np.array([[0,1,2]])
        before = np.stack([triangle, triangle])
        after = before.copy()
        after[:,2,1] -= .15
        op = np.tile(np.eye(4), (2,3,1,1))
        armhole.check_intervals(before, after, op, [0.,1.], lambda t: op[0], faces)

        def skin(t):
            matrix = op[0].copy()
            matrix[2,1,3] = -.8*np.sin(t*np.pi)
            return matrix

        # Identical posed endpoints pass. Only the skeleton's motion
        # reveals that the correction consumes most of the free altitude.
        with self.assertRaisesRegex(ValueError, 'fan'):
            armhole.check_intervals(before, after, op, [0.,1.], skin, faces)
        with self.assertRaisesRegex(ValueError, 'sequence'):
            armhole.check_intervals(before, after, op, [0.,0.], skin, faces)

    def test_panel_energy_gradient_includes_shared_corners_and_both_standing_cuts(self):
        faces = np.array([[0,1,2], [1,0,3]])
        edges = np.array([[0,1], [1,2], [2,0], [0,3], [3,1]]).T
        left, right, _ = hinges(faces)
        base = np.array([[0.,0,0], [4.,0,0], [.3,1.7,0], [2.,1.,.8]])
        gain = np.array([1.,.7,1.,0.])
        charts = [armhole.standing_basis(base*scale, faces)
                  for scale in ([.48,1.,1.], [1.,2.3,.8])]
        evaluate = armhole.panel_energy(base, faces, edges, (left, right), gain,
                                        charts, np.full(5, 3.))
        x = np.array([.12,.2,-.08, .04,-.03,.05, -.25,-.27,.06, 0.,0.,0.])
        value, grad = evaluate(x)
        self.assertGreater(value, 0)
        np.testing.assert_array_equal(grad[-3:], 0)
        step = 1e-6
        numerical = [(evaluate(x+h)[0]-evaluate(x-h)[0])/(2*step)
                     for h in step*np.eye(len(x))]
        np.testing.assert_allclose(grad, numerical, rtol=1e-6, atol=1e-7)

    def test_panel_solve_preserves_unloaded_rigid_pose_and_refuses_failed_fit(self):
        points = np.array([[0.,0,0], [4.,0,0], [0.,5,0], [4.,5,0]])
        tri = np.array([[0,1,2], [2,1,3]])
        frames = np.stack([points, points[:,[1,2,0]]+[3.,2.,1.]])
        result = armhole.fit_panel(points, frames, tri, np.ones(4))
        np.testing.assert_allclose(result, frames, atol=1e-12)
        with patch.object(armhole, 'minimize') as solve:
            solve.return_value.success = False
            with self.assertRaisesRegex(ValueError, 'Underarm solve failed'):
                armhole.fit_panel(points, frames, tri, np.ones(4))

    def test_underarm_altitude_catches_collapse_with_plausible_edge_lengths(self):
        tri = np.array([[0,1,2]])
        base = np.array([[0.,0,0],[.01,0,0],[.005,.005,0]])
        candidate = np.stack([base,base,base])
        control = candidate.copy()
        candidate[1,2,1] = .00005
        edges = stretch(candidate,tri,base)
        self.assertEqual((edges['peak'],edges['below_half']),(1.,0))
        report = compare_poses(control,candidate,tri)
        worst = report['worst_relative_altitude']
        self.assertEqual((worst['face'],worst['frame']),(0,1))
        self.assertAlmostEqual(worst['ratio'],.01)
        self.assertAlmostEqual(worst['candidate_mm'],.05)
        self.assertAlmostEqual(worst['candidate_area_mm2'],.25)
        self.assertAlmostEqual(report['candidate']['minimum']['scale'],.01)
        self.assertEqual(report['candidate']['new_below_half'],1)
        candidate[0] = candidate[1]
        report = compare_poses(control,candidate,tri)
        self.assertAlmostEqual(report['candidate']['minimum']['scale'],1.)
        self.assertAlmostEqual(report['candidate_vs_control']['minimum']['scale'],.01)
        self.assertEqual(report['candidate']['new_over_two'],1)
        candidate[1,2,1] = 0
        with self.assertRaisesRegex(ValueError,'triangle'):
            compare_poses(control,candidate,tri)

    def test_principal_scale_and_altitude_ignore_rigid_motion(self):
        tri = np.array([[0,1,2]])
        base = np.array([[0.,0,0],[3.,0,0],[0,4.,0]])
        self.assertAlmostEqual(geometry(base,tri)[2][0],2.4)
        control = np.stack([base,base])
        other = np.stack([base,base[:,[2,0,1]]+[2.,-1.,.4]])
        report = compare_poses(control,other,tri)
        self.assertAlmostEqual(report['worst_relative_altitude']['ratio'],1.)
        for name in ('control','candidate','candidate_vs_control'):
            self.assertAlmostEqual(report[name]['maximum']['scale'],1.)
            self.assertAlmostEqual(report[name]['minimum']['scale'],1.)
        with self.assertRaisesRegex(ValueError,'matching tee'):
            compare_poses(control,other[:1],tri)

    def test_tee_stretch_uses_both_standing_references_and_includes_open_edges(self):
        faces = np.array([[0,1,2]])
        old = np.array([[0.,0,0],[.01,0,0],[0,.01,0]])
        new = old.copy()
        new[1,0] = .012
        load = new.copy()
        load[1,0] = .020
        poses = np.stack([new,load,new])
        fixed = stretch(poses,faces,old)
        own = stretch(poses,faces,new)
        self.assertEqual((fixed['peak'],fixed['frame'],fixed['edge'],fixed['faces']),(2.,1,[0,1],[0]))
        self.assertAlmostEqual(own['peak'],5/3)
        self.assertEqual((fixed['over_1_8'],own['over_1_8']),(1,0))
        for bad in (0.,np.nan):
            poses[1,1,0] = bad
            with self.assertRaisesRegex(ValueError,'tee edge'):
                stretch(poses,faces,old)

    def test_shirt_support_preserves_rigid_motion_and_sewn_rows(self):
        bind = np.array([[.10,1.419,.081],[.11,1.418,.081],[.11,1.418,.090]])
        tri = np.array([[0,1,2]])
        op = np.tile(np.eye(4),(1,3,1,1))
        rot = np.array([[0.,-1,0],[1,0,0],[0,0,1]])
        op[:,:,:3,:3] = rot
        frames = (bind@rot.T+[.5,.3,.2])[None]
        args = (bind,tri,np.eye(3),2)
        np.testing.assert_allclose(support_shirt(*args,frames,bind,op),0,atol=1e-14)
        frames[0,0,1] += .001
        change = support_shirt(*args,frames,bind,op)
        self.assertLess(change[0,0,1],0)
        self.assertTrue(np.array_equal(change[0,2],np.zeros(3)))
        with self.assertRaisesRegex(ValueError,'Collapsed'):
            support_shirt(*args,frames,bind[[0,0,2]],op)

    def test_posterior_seam_shares_load_without_changing_standing_or_trim(self):
        bind = np.array([[.197,1.33,-.050],[.202,1.33,-.050],[.197,1.34,-.050]])
        faces = np.array([[0,1,2]])
        original = np.stack([bind,bind])
        q = original.copy()
        q[0,1,0] += .001
        q[1,1,0] += .0045
        before = q.copy()
        share_tension(bind,faces,np.eye(3),2,original,q)
        self.assertTrue(np.array_equal(q[0],before[0]))
        self.assertTrue(np.array_equal(q[:,2],before[:,2]))
        self.assertLess(np.linalg.norm(q[1,0]-q[1,1]),.009)
        self.assertGreater(q[1,0,0],before[1,0,0])
        self.assertLess(q[1,1,0],before[1,1,0])

    def test_only_concave_underarm_crest_bridges_with_bounded_outward_motion(self):
        faces = np.array([[0,1,2],[1,0,3]])
        bind = np.array([[0.,0,0],[.005,0,0],[0,.004,0],[0,.002,.003]])+[.199,1.302,0]
        other = bind.copy()
        other[3,2] *= -1
        q = np.stack([bind,other])
        bridge_fold(bind,faces,4,q)
        self.assertTrue(np.array_equal(q[1],other))
        self.assertTrue(np.array_equal(q[0,2:],bind[2:]))
        self.assertGreater(q[0,0,2],0)
        self.assertLessEqual(np.linalg.norm(q[0]-bind,axis=1).max(),.000760001)
        left,right,_ = hinges(faces)
        self.assertLess(bend(q[0],faces,left,right)[0],bend(bind,faces,left,right)[0])
        with self.assertRaisesRegex(ValueError,'Invalid shirt face'):
            bridge_fold(bind,faces,4,np.zeros_like(q))

    def test_unlit_ink_cannot_be_replaced_by_shaded_or_missing_samples(self):
        colors = np.array([[36,37,39], [232,84,24], [236,204,168]], dtype=np.uint8)
        masks = {name:np.arange(3)==k for k,name in enumerate(('fabric','orange','cream'))}
        result = print_check.check_albedo(colors-1,colors,masks)
        self.assertEqual(result['orange']['mean_abs_error'],1)
        for index,name in enumerate(masks):
            lit = colors.copy()
            lit[index] -= 19
            with self.assertRaisesRegex(ValueError,name):
                print_check.check_albedo(lit,colors,masks)
            with self.assertRaisesRegex(ValueError,'No interior'):
                print_check.check_albedo(colors,colors,{**masks,name:np.zeros(3,bool)})

    def test_rear_camera_reverses_world_x_but_keeps_vertical_and_rejects_points_behind(self):
        points = np.array([[-.1,1,0],[.1,1,0],[0,1.1,0]])
        for side in (-1,1):
            shot = dict(camera=[0,1,side],target=[0,1,0])
            left,right,top = print_check.project(points,shot,320)
            self.assertGreater(side*(right[0]-left[0]),0)
            self.assertLess(top[1],left[1])
            with self.assertRaisesRegex(ValueError,'camera plane'):
                print_check.project(points+[0,0,side],shot,320)

    def test_proof_rejects_unknown_archive_before_opening_files(self):
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(b'unreviewed', None)
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(b'unreviewed', None, fit=True)
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(b'unreviewed', None, fit='v14')
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(b'unreviewed', None, fit='v15')
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(b'unreviewed', None, fit='v16')
        with self.assertRaisesRegex(ValueError,'Unknown apparel'):
            proof.evidence(b'unreviewed', None, fit='unknown')

    def test_review_checks_every_member_even_with_valid_outer_digest(self):
        # Model a packaging mistake with a known outer hash, not just a
        # damaged transport. Both inventories and all payloads must agree.
        payload = {'checks/geometry.json':b'{}','stills/front.png':b'png','video/Front.mp4':b'video'}
        inventory = {k:dict(bytes=len(b),sha256=digest(b)) for k,b in payload.items()}
        manifest = json.dumps(dict(members=inventory)).encode()

        def verify(files, record=manifest):
            stream = BytesIO()
            with ZipFile(stream,'w') as archive:
                for name, data in sorted(files.items()):
                    archive.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
                archive.writestr('manifest.json', record)
            raw = stream.getvalue()
            with patch.object(proof,'ZIP_SHA',digest(raw)), patch.object(proof,'CHECKS',('geometry.json',)), \
                    patch.dict(proof.MANIFESTS,{'apparel-v11':digest(manifest)}):
                return proof.evidence(raw,None)

        self.assertEqual(verify(payload),{'geometry.json':b'{}','manifest.json':manifest})
        for name in payload:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError,'Changed apparel evidence'):
                verify({**payload,name:b'x'+payload[name][1:]})
        with self.assertRaisesRegex(ValueError,'inventory'):
            verify({**payload,'extra.png':b'other'})
        with self.assertRaisesRegex(ValueError,'inventory'):
            verify({'checks/geometry.json':b'{}'})
        with self.assertRaisesRegex(ValueError,'manifest'):
            verify(payload,manifest+b' ')

    @unittest.skipUnless((proof.LANE/'apparel-v16-proof/manifest.json').exists() and
                         (proof.SLIDE_ARCHIVE.parent/'review').exists(),'Requires loose local take')
    def test_replay_without_source_zip_refuses_changed_takes_and_overwrite(self):
        with TemporaryDirectory() as temp, patch.object(proof,'SLIDE_ARCHIVE',
                proof.SLIDE_ARCHIVE.with_name('missing-original.zip')):
            take = Path(temp)
            destination = take/'review.zip'
            self.assertFalse(proof.SLIDE_ARCHIVE.exists())
            self.assertEqual(proof.replay(destination,fit='v16'),proof.SLIDE_SHA)
            self.assertEqual(digest(destination.read_bytes()),proof.SLIDE_SHA)
            with self.assertRaises(FileExistsError):
                proof.replay(destination,fit='v16')
            self.assertEqual(digest(destination.read_bytes()),proof.SLIDE_SHA)
            other = take/'changed.zip'
            (take/'review').mkdir()
            with self.assertRaises(FileNotFoundError):
                proof.replay(other,fit='v16',media=take)
            self.assertFalse(other.exists())
            first = 'clothed-back-print-0-320.png'
            raw = (proof.SLIDE_ARCHIVE.parent/'review'/first).read_bytes()
            (take/'review'/first).write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            with self.assertRaisesRegex(ValueError,first):
                proof.replay(other,fit='v16',media=take)
            self.assertFalse(other.exists())
            with patch.object(proof,'SLIDE_SHA','0'*64), self.assertRaisesRegex(ValueError,'pinned archive'):
                proof.replay(other,fit='v16')
            self.assertFalse(other.exists())

    def test_bend_uses_interior_faces_even_when_each_corner_points_outward(self):
        faces = np.array([[0,1,2],[1,0,3]])
        a,b,edge = hinges(faces)
        self.assertEqual(len(edge),1)
        for degrees in (0,45,90,169):
            angle = np.deg2rad(degrees)
            points = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,-np.cos(angle),np.sin(angle)]])
            self.assertAlmostEqual(bend(points,faces,a,b)[0],degrees)
        with self.assertRaisesRegex(ValueError,'winding'):
            hinges(np.array([[0,1,2],[0,1,3]]))
        with self.assertRaisesRegex(ValueError,'Collapsed'):
            bend(points*0,faces,a,b)

    def test_side_profile_reports_a_signed_step_and_requires_full_coverage(self):
        # At a depth equal to the focal length in mm, a millimetre along
        # the image plane maps to one pixel. Hide the low edge behind it.
        focal = 160/np.tan(np.deg2rad(17.5))
        screen = np.array([[50.,80.],[85.,80.],[90.,88.],[115.,88.],[50.,90.],[115.,90.]])
        points = np.column_stack((np.full(6,1020.-focal),690.-screen[:,1],80.-screen[:,0]))
        edges = np.array([[0,1],[1,2],[2,3],[4,5]])
        self.assertAlmostEqual(outline_step(points,edges,320),8.)
        points[:,1] = screen[:,0]
        self.assertAlmostEqual(outline_step(points,edges,320),-1.)
        with self.assertRaisesRegex(ValueError,'silhouette'):
            outline_step(points,edges[:1],320)
        points[1,0] = 1020.
        with self.assertRaisesRegex(ValueError,'camera depth'):
            outline_step(points,edges,320)

    @unittest.skipUnless(proof.SLIDE_ARCHIVE.exists() and SLIDING.exists(),'Requires local v16 proof')
    def test_sliding_cuff_proof_compares_all_three_earlier_cuts(self):
        self.check_parent(SLIDING,(21118,11597))
        raw = proof.SLIDE_ARCHIVE.read_bytes()
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(raw,RELIEVED,fit='v15')
        data = proof.evidence(raw,SLIDING,fit='v16')
        manifest = data.pop('manifest.json')
        self.assertEqual(set(data),set(proof.SLIDE_CHECKS))
        stage = Path(proof.__file__).parent
        self.assertIn(digest(manifest),(stage/'athlete_evidence.js').read_text(encoding='utf8'))
        self.assertIn(digest((SLIDING/'provenance.json').read_bytes()),
                      (stage/'athlete_preview.js').read_text(encoding='utf8'))
        model = digest((SLIDING/outfit.MODEL).read_bytes())
        self.assertEqual(json.loads(manifest)['model'],model)
        for raw in data.values():
            record = json.loads(raw)
            self.assertEqual(record.get('glb_sha256',record.get('model')),model)
        panel = json.loads(data['profile.json'])
        profile = panel['profile']
        self.assertEqual((panel['control'],panel['cuffs']['control'],profile['control']),
                         (CONTROL_SHA,SETTLED_SHA,RELIEVED_SHA))
        self.assertEqual((panel['unchanged_controls'],panel['unchanged_inner_rows']),(291,1344))
        self.assertEqual(panel['current']['below_half'],310)
        self.assertEqual(len(profile['recovered']),26)
        self.assertEqual(profile['new_below_half'],[])
        self.assertEqual(profile['rear_max_mm'],[0]*97)
        self.assertGreater(profile['front_max_mm'][48],0)
        self.assertEqual(set(profile['step_px']),{'960','320'})
        for prior,current in profile['step_px'].values():
            self.assertGreater(prior,0)
            self.assertLessEqual(current,0)

    @unittest.skipUnless(proof.CUFF_ARCHIVE.exists() and RELIEVED.exists(),'Requires local v15 proof')
    def test_cuff_study_preserves_controls_and_reports_v14_losses(self):
        self.check_parent(RELIEVED,(21118,11597))
        files = proof.evidence(proof.CUFF_ARCHIVE.read_bytes(),RELIEVED,fit='v15')
        manifest = files.pop('manifest.json')
        review = json.loads(manifest)
        self.assertEqual(set(files),set(proof.CUFF_CHECKS))
        stage = Path(proof.__file__).parent
        self.assertIn(digest(manifest),(stage/'athlete_evidence.js').read_text(encoding='utf8'))
        self.assertIn(digest((RELIEVED/'provenance.json').read_bytes()),
                      (stage/'athlete_preview.js').read_text(encoding='utf8'))
        model = digest((RELIEVED/outfit.MODEL).read_bytes())
        self.assertEqual(review['model'],model)
        for name,raw in files.items():
            r = json.loads(raw)
            self.assertEqual(r.get('glb_sha256',r.get('model')),model)
            self.assertEqual(digest(raw),review['members']['checks/'+name]['sha256'])
        measured = json.loads(files['paired.json'])
        self.assertEqual(measured['new_below_half'],0)
        self.assertEqual(measured['control'],CONTROL_SHA)
        cuffs = measured['cuffs']
        self.assertEqual(cuffs['control'],SETTLED_SHA)
        self.assertEqual(cuffs['previous']['below_half'],371)
        self.assertEqual(cuffs['current']['below_half'],336)
        self.assertEqual(len(cuffs['new_vs_previous']),6)
        self.assertEqual(cuffs['recovered_vs_previous'],41)
        witnesses = cuffs['prior_regressions']
        self.assertEqual(len(witnesses),11)
        self.assertTrue(all(r['minimum'][1]<.5<=r['minimum'][2] for r in witnesses))
        self.assertTrue({(5830,5831),(2508,2509)}.issubset({tuple(r['faces']) for r in witnesses}))
        self.assertEqual(len([k for k in review['members'] if k.startswith('stills/v15-')
                              and ('-tee-' in k or '-shorts-' in k)]),72)

    @unittest.skipUnless(proof.PANEL_ARCHIVE.exists() and SETTLED.exists(),'Requires local v14 proof')
    def test_v14_proof_binds_panel_and_normals_to_the_measured_model(self):
        raw = proof.PANEL_ARCHIVE.read_bytes()
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(raw,NEUTRAL,fit='v13')
        files = proof.evidence(raw,SETTLED,fit='v14')
        manifest = files.pop('manifest.json')
        model = digest((SETTLED/outfit.MODEL).read_bytes())
        self.assertEqual(json.loads(manifest)['model'],model)
        reader = Path(proof.__file__).with_name('athlete_evidence.js').read_text(encoding='utf8')
        self.assertIn(digest(manifest),reader)
        self.assertEqual(set(files),set(proof.PANEL_CHECKS))
        for name,content in files.items():
            self.assertIn(name,reader)
            report = json.loads(content)
            self.assertEqual(report.get('glb_sha256',report.get('model')),model)
        panel = json.loads(files['panel.json'])
        self.assertEqual(panel['control'],CONTROL_SHA)
        if (NEUTRAL/outfit.MODEL).exists():
            self.assertEqual(digest((NEUTRAL/outfit.MODEL).read_bytes()),CONTROL_SHA)
        self.assertEqual(panel['unchanged_controls'],291)
        self.assertLess(panel['current']['peak'],panel['prior']['peak'])
        self.assertEqual(panel['new_over_1_8'],0)
        self.assertLess(panel['current']['witness_length_mm'][38],panel['prior']['witness_length_mm'][38])
        self.assertEqual(panel['unchanged_inner_rows'],1344)
        samples = json.loads(files['corners.json'])['samples']
        self.assertEqual([s['t'] for s in samples],[s['seconds'] for s in json.loads(files['native.json'])['samples']])
        self.assertTrue(all(s[key]['min_dot']>0 for s in samples for key in ('Training tee','Gym shorts')))

    @unittest.skipUnless(proof.FIT_ARCHIVE.exists() and NEUTRAL.exists(),'Requires local v13 proof')
    def test_fit_study_has_separate_pins_for_loaded_and_animated_surfaces(self):
        raw = proof.FIT_ARCHIVE.read_bytes()
        with self.assertRaisesRegex(ValueError,'pinned private'):
            proof.evidence(raw,CURRENT)
        files = proof.evidence(raw,NEUTRAL,fit=True)
        manifest = files.pop('manifest.json')
        review = json.loads(manifest)
        model = digest((NEUTRAL/outfit.MODEL).read_bytes())
        self.assertEqual(review['model'],model)
        self.assertEqual(set(files),set(proof.FIT_CHECKS))
        reader = Path(proof.__file__).with_name('athlete_evidence.js').read_text(encoding='utf8')
        self.assertIn(digest(manifest),reader)
        for name,content in files.items():
            self.assertIn(name,reader)
            report = json.loads(content)
            self.assertEqual(report.get('glb_sha256',report.get('model')),model)
        self.assertTrue(all(r['nonadjacent_bvh']==0 for r in
                            json.loads(files['bind-v13.json'])['results'].values()))
        self.assertFalse(any(json.loads(files['native.json'])['max_pairs'].values()))

    @unittest.skipUnless(proof.ARCHIVE.exists() and CURRENT.exists(),'Requires the owner-local v11 review')
    def test_studio_proof_is_only_pinned_measurements(self):
        files = proof.evidence(proof.ARCHIVE.read_bytes(),CURRENT)
        manifest = files.pop('manifest.json')
        review = json.loads(manifest)
        reader = Path(proof.__file__).with_name('athlete_evidence.js').read_text(encoding='utf8')
        self.assertIn(digest(manifest),reader)
        self.assertEqual(review['model'],digest((CURRENT/outfit.MODEL).read_bytes()))
        self.assertEqual((review['appearance'],review['human_review'],review['public_ready']),
                         ('PARTIAL','pending',False))
        self.assertEqual(set(files),{name[7:] for name in review['members'] if name.startswith('checks/')})
        for name,raw in files.items():
            self.assertIn(name,reader)
            self.assertTrue(name.endswith('.json'))
            report = json.loads(raw)
            self.assertEqual(report.get('glb_sha256',report.get('model')),review['model'])
            self.assertEqual(digest(raw),review['members']['checks/'+name]['sha256'])

    def test_install_preserves_incomplete_existing_proof(self):
        with TemporaryDirectory() as temp, patch.object(proof,'LANE',Path(temp).resolve()), \
                patch.object(proof,'ARCHIVE') as archive, patch.object(proof,'evidence') as read:
            archive.read_bytes.return_value = b'private'
            read.return_value = {'geometry.json':b'measured','manifest.json':b'proof'}
            self.assertEqual(proof.install(),digest(b'proof'))
            folder = proof.LANE/'apparel-v11-proof'
            (folder/'geometry.json').write_bytes(b'stale')
            with self.assertRaisesRegex(ValueError,'Preserve'):
                proof.install()
            self.assertEqual((folder/'geometry.json').read_bytes(),b'stale')

    def test_matched_frames_require_complete_clock_and_unchanged_wrist(self):
        rows = [dict(frame=i,seconds=i/24,model='outfit',before=dict(model='wrist',hash='body'),
                     files=[dict(hash='body'),{},{}]) for i in range(97)]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            def read(samples):
                (folder/'journey.json').write_text(json.dumps(dict(status='PASS',errors=[],surfaces=samples)))
                return frame_check.frames(folder,'outfit','wrist')
            self.assertEqual(read(rows)[4]['frame'],96)
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                read(rows[:-1])
            for field,wrong in [('seconds',.042),('model','other'),('before',dict(model='wrist',hash='moved'))]:
                with self.subTest(field=field),self.assertRaisesRegex(ValueError,'Unmatched'):
                    read([rows[0],{**rows[1],field:wrong},*rows[2:]])

    def test_frame_comparison_rejects_swaps_corruption_and_nonfinite_positions(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            raw = np.eye(3,dtype='<f4')
            file = dict(file='surface-0-0.f32',vertices=3,hash=digest(raw.tobytes()))
            row = dict(frame=0,files=[file])
            def compare():
                return frame_check.compare(folder,row,[raw+.001],[raw])
            path = folder/file['file']
            path.write_bytes(raw.tobytes())
            self.assertGreater(compare()['blender_m'][0],1e-5)
            self.assertEqual(compare()['decoded_m'],[0.])
            with self.assertRaisesRegex(ValueError,'Unexpected'):
                frame_check.compare(folder,{**row,'frame':1},[raw],[raw])
            raw[1,1] = np.nan
            path.write_bytes(raw.tobytes())
            with self.assertRaisesRegex(ValueError,'Changed'):
                compare()
            file['hash'] = digest(raw.tobytes())
            with self.assertRaisesRegex(ValueError,'Non-finite'):
                compare()

    def test_texel_centres_on_a_diagonal_have_one_owner(self):
        # A half-open rule is required for all four centres on this seam.
        tri = np.array([[[0,0],[0,4],[4,4]],[[4,4],[4,0],[0,0]]],float)
        owners = texel_faces(tri, (2,2), (4,4), margin=0)
        self.assertEqual(sorted(np.bincount(owners.ravel())),[6,10])
        for invalid in (tri[:1],tri[[0,1,1]],tri[:,::-1]):
            with self.assertRaisesRegex(ValueError,'Missing or duplicated'):
                texel_faces(invalid, (2,2), (4,4), margin=0)

    def test_normals_follow_the_skinned_surface_at_the_key(self):
        # Shear and scale differ per corner. The translation at vertex 1
        # sets the plane z=x, independent of the local normal calculation.
        points = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        faces = np.array([[0,1,2]])
        operators = np.tile(np.eye(4),(3,1,1))
        operators[0,1,2] = .45
        operators[1,0,2] = -.3
        operators[1,2,3] = 1
        operators[2,0,0] = .6
        linear = operators[:,:3,:3]
        posed = np.einsum('nij,nj->ni',linear,points) + operators[:,:3,3]
        np.testing.assert_array_equal(posed,[[0,0,0],[1,0,1],[0,1,0]])
        local = outfit.local_normals(posed,faces,linear)
        expected = np.tile([-1,0,1],(3,1))/np.sqrt(2)

        def skinned(vectors):
            result = np.einsum('nij,nj->ni',linear,vectors)
            return result/np.linalg.norm(result,axis=1)[:,None]

        np.testing.assert_allclose(skinned(local),expected)
        np.testing.assert_allclose(np.linalg.norm(local,axis=1),1.)
        # Both stale bind normals and storing posed normals directly must
        # fail the same comparison at *each* corner after forward skinning.
        bind, _ = outfit.angular_normals(points,faces)
        for wrong in (bind,expected):
            self.assertTrue(np.all(np.linalg.norm(skinned(wrong)-expected,axis=1) > .1))

    def test_normal_transport_rejects_invalid_and_inward_fans(self):
        linear = np.tile(np.eye(3),(4,1,1))
        faces = np.array([[0,1,2],[1,0,3]])
        # Almost folded back on itself. At the origin the larger angle
        # of the first face would put the second corner normal inside.
        points = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[1.,.2,.01]])
        with self.assertRaisesRegex(ValueError,'Inward garment shading'):
            outfit.local_normals(points,faces,linear)
        points[3] = points[0]
        with self.assertRaisesRegex(ValueError,'Invalid garment normal'):
            outfit.local_normals(points,faces,linear)

    def test_proper_crossings_exclude_edge_vertex_and_coplanar_touches(self):
        plane = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        cutter = np.array([[.25,.25,-1.],[.25,.25,1.],[2.,2.,1.]])
        samples = np.stack([cutter, cutter+[.25,.25,0], cutter+[0,0,1], plane])
        hit, = piercings(samples,np.broadcast_to(plane,samples.shape))
        self.assertEqual(hit[:3],(0,0,.5))
        np.testing.assert_array_equal(hit[3],[.25,.25,0])
        np.testing.assert_array_equal(hit[4],[.5,.25,.25])
        with self.assertRaisesRegex(ValueError,'Invalid target triangle'):
            list(piercings(samples,np.zeros_like(samples)))

    def test_crossing_components_follow_both_surfaces_across_welds(self):
        a,b = (1,2,3,0,15),(0,5,6,1,23)
        # The same edge against another face, or on another mesh, does
        # not join the intersection curve. Empty contacts are tangencies.
        keys = [[a],[b],[a,b],[(1,2,3,0,16)],[(2,2,3,0,15)],[]]
        self.assertEqual(list(components(keys)),[[0,1,2],[3],[4]])

    def test_clipped_shared_edge_retains_both_uvs_and_interpolates_skin(self):
        # Two triangles share a diagonal but sit in different UV islands.
        pos = np.array([[0,0,0],[1,0,0],[1,1,0],[0,0,0],[1,1,0],[0,1,0]],float)
        uv = pos[:,:2]*.4
        uv[3:,0] += .6
        data = dict(tri=np.arange(6).reshape(2,3), joints=[0,1], attributes=dict(
            POSITION=pos, TEXCOORD_0=uv, JOINTS_0=np.tile([0,1,0,0],(6,1)),
            WEIGHTS_0=np.column_stack((1-pos[:,0],pos[:,0],np.zeros((6,2))))))
        p, tri, w, _, corners = cut(data,lambda x,y,z: x-.5)
        k, = np.flatnonzero((p==[.5,.5,0]).all(axis=1))
        np.testing.assert_allclose(w[k],[.5,.5])
        np.testing.assert_allclose(np.unique(corners[tri==k],axis=0),[[.2,.2],[.8,.2]])

    def test_trim_requires_a_complete_loop_and_follows_each_shape(self):
        p = np.eye(3)
        args = ([p, p+2], np.array([[0,1,2]]), np.eye(3), np.eye(3), np.zeros(3))
        delta = np.full((3,3),.005)
        with self.assertRaisesRegex(ValueError,'closed trim'):
            turn_edge(*args,np.arange(2),[delta],None)
        shapes, faces, joints, weights, _, _ = turn_edge(*args,np.arange(3),[delta],None)
        np.testing.assert_allclose(shapes[1][3:],p+2+delta)
        np.testing.assert_array_equal(joints[:3],joints[3:])
        np.testing.assert_array_equal(weights[:3],weights[3:])
        directed = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
        self.assertEqual(len(set(map(tuple,directed))),21)
        self.assertEqual(sum(min(e)>=3 for e in directed),3)

    def test_no_foreign_logo_or_missing_art_fallback(self):
        with TemporaryDirectory() as folder, patch.object(outfit,'ART',Path(folder)):
            (Path(folder)/'chest.png').write_bytes(b'unverified')
            with self.assertRaisesRegex(ValueError,'owner artwork'):
                outfit.atlas()

    def test_refuses_traversal_and_other_lanes(self):
        for name in ('apparel-../v1', 'v1', 'apparel-fit/a', 'wrist-distal-cycle011'):
            with self.assertRaisesRegex(ValueError,'fresh'):
                outfit.build(name)

    def test_gusset_respects_gap_and_finished_panel_shares_short_edge_load(self):
        bind = np.array([[0.,.84,.03], [.003,.84,.03], [.001,.85,.03], [.18,.84,.03]])
        faces = np.array([[0,1,2],[1,3,2]])
        neighbors = np.array([[0.,.5,.5,0.],[1/3,0.,1/3,1/3],
                              [1/3,1/3,0.,1/3],[0.,.5,.5,0.]])
        posed = bind.copy()
        posed[1,0] += .010
        early = relax_seam(bind,faces,neighbors,bind,posed,'gusset')
        np.testing.assert_array_equal(early[:,0],0.)
        change = relax_seam(bind,faces,neighbors,bind,posed,'shorts')
        self.assertGreater(change[0,0],0.)
        self.assertLess(change[1,0],0.)
        np.testing.assert_array_equal(change[3],0.)
        with self.assertRaisesRegex(ValueError,'Collapsed'):
            relax_seam(bind,faces,neighbors,np.zeros_like(bind),posed,'shorts')

    def test_previous_turned_hem_revision_is_reserved_even_if_absent(self):
        with TemporaryDirectory() as temp, patch.object(outfit.gray,'LANE',Path(temp).resolve()):
            for n in range(1,14):
                with self.assertRaisesRegex(ValueError,'Preserve'):
                    outfit.build('apparel-v'+str(n))

    def test_panel_support_tracks_the_nearest_pose_and_triangle_interior(self):
        # The closest body point is inside a face, far from all corners.
        body = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        faces = np.tile(np.arange(3),(16,1))
        cloth = np.array([[.3,.3,.010],[.5,.2,.012]])
        frames = np.stack([cloth,cloth])
        surfaces = [body,body+[0,0,.009]]
        np.testing.assert_allclose(panel_clearance(frames,surfaces,faces),[.001,.003])
        with self.assertRaises(ValueError):
            panel_clearance(frames,surfaces[:1],faces)

    def test_panel_tension_respects_support_preserves_standing_and_rejects_collapse(self):
        bind = np.array([[0.,.84,.03],[0.,.84,.037],[0.,.847,.03],[.18,.84,.04]])
        faces = np.array([[0,1,2],[2,1,3]])
        peak = bind.copy()
        peak[1,2] += .008
        frames = np.stack([bind,peak,bind])
        def response(gap):
            return balance_panel(bind,faces,np.eye(4),frames,np.full(4,gap))
        loose, close = response(.025), response(.001)
        np.testing.assert_array_equal(loose[[0,2]],0.)
        np.testing.assert_array_equal(loose[:,3],0.)
        self.assertGreater(loose[1,0,2],0)
        self.assertLess(loose[1,1,2],0)
        self.assertGreater(np.linalg.norm(loose),np.linalg.norm(close))
        frames[1,1] = frames[1,0]
        with self.assertRaisesRegex(ValueError,'posed panel'):
            response(.02)
        frames[0,1] = frames[0,0]
        with self.assertRaisesRegex(ValueError,'standing panel'):
            response(.02)

    def test_cuff_follows_orientation_and_keeps_opposite_lip_free(self):
        bind = np.array([[.1,.69,.08],[.1,.81,.07],[.1,.663,.09],[.1,.663,-.04]])
        matrix = np.eye(4)[[2,2,2,3]]
        tuck = np.array([[0.,0.,-.020],[0.,0.,.020]])
        up = np.repeat(np.eye(3)[[1,2,1],None,:],2,axis=1)
        field = settle_cuffs(bind,matrix,2,[2,3],tuck,up)
        np.testing.assert_array_equal(field[[0,2]],0.)
        np.testing.assert_array_equal(field[:,[1,3]],0.)
        # A loaded 20 mm front tuck uses 46% of its width for both
        # settlement and longitudinal slip, in addition to the 6 mm rise.
        np.testing.assert_allclose(field[1,2],[0,.46*(.006-.020),-.0092],atol=1e-12,rtol=0)
        np.testing.assert_array_equal(field[1,0],field[1,2])
        # The same load at the inner seam or rear retains the original rise.
        for x, z in ((.025,.09),(.10,-.04)):
            bind[2] = [x,.663,z]
            held = settle_cuffs(bind,matrix,2,[2,3],tuck,up)
            np.testing.assert_allclose(held[1,2],[0,.00276,-.0092],atol=1e-12,rtol=0)
        with self.assertRaisesRegex(ValueError,'width'):
            settle_cuffs(bind,matrix,2,[2,3],tuck*0,up)

    def test_cuff_response_respects_rotated_grain_pins_and_support(self):
        # The panel rotated by a quarter turn. Its compressed direction
        # now lies out of the original plane and the sewn lip must stay put.
        bind = np.array([[.1,.663,.08],[.12,.663,.08],[.1,.703,.08],[.12,.703,.08]])
        faces = np.array([[0,1,2],[1,3,2]])
        rotated = bind[:,[0,2,1]].copy()
        rotated[:,1] *= -1
        posed = rotated.copy()
        posed[2:,2] -= .030
        frames = np.stack((bind,rotated,posed))
        def response(gap):
            return distribute_cuff_strain(bind,faces,frames,frames,np.full(len(bind),gap),np.eye(len(bind)))
        change = response(.015)
        np.testing.assert_array_equal(change[0],0)
        np.testing.assert_array_equal(change[:,:2],0)
        np.testing.assert_allclose(change[1],0,atol=1e-12)
        np.testing.assert_allclose(change[2,:,1],0,atol=1e-12)
        self.assertTrue((change[2,2:,2]>0).all())
        self.assertLess(np.linalg.norm(response(.001)),np.linalg.norm(change))
        after = panel_strain(frames+change,faces)
        self.assertGreater(after['minimum_stretch'][2],.25)
        frames[0,2] = frames[0,0]
        with self.assertRaisesRegex(ValueError,'standing cuff'):
            response(.015)

    def test_tangent_frame_shares_a_bend_only_on_the_loaded_front(self):
        # Two perpendicular triangles meet at the hinge. All four points
        # have the same neighbourhood so its tangent bisects the two planes.
        points = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
        faces = np.array([[0,1,2],[1,0,3]])
        axes = np.broadcast_to(np.eye(3)[:2],(1,2,2,3))
        lengths = np.array([[[1.,1.],[1.,.4]]])
        def response(panel, support=points):
            return cuff_axes(np.stack([support,support]), faces, np.full((4,4),.25),
                             faces[:1],axes,lengths,np.full(4,panel))
        result = response(1.)
        np.testing.assert_allclose(result[0,0],axes[0,0],atol=1e-12)
        np.testing.assert_allclose(response(0.),axes,atol=1e-12)
        np.testing.assert_allclose(result[0,1] @ result[0,1].T,np.eye(2),atol=1e-12)
        self.assertGreater(result[0,1,1,1],.65)
        self.assertLess(result[0,1,1,2],-.65)
        with self.assertRaisesRegex(ValueError,'tangent field'):
            response(1.,points*0)
        vertical = points[:,[2,1,0]].copy()
        vertical[3] = [0.,-1.,0.]
        with self.assertRaisesRegex(ValueError,'tangent plane'):
            response(1.,vertical)

    def test_principal_stretch_finds_bias_compression_missed_by_edge_lengths(self):
        points = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        tilted = points @ np.array([[.6,-.4,0.],[-.4,.6,0.],[0.,0.,1.]])
        faces = np.array([[0,1,2]])
        edges = np.array([[0,1],[1,2],[0,2]])
        frames = np.array([points,tilted,points])
        self.assertEqual(strain(frames,edges,faces,edges[0])[0]['below_half'],0)
        report = panel_strain(frames,faces)
        self.assertEqual(report['faces_below_half'],1)
        np.testing.assert_allclose(report['minimum_stretch'],[1,.2,1])
        np.testing.assert_allclose(report['minimum_area_ratio'],[1,.2,1])
        np.testing.assert_allclose(report['maximum_stretch'],1.)
        frames[1,2] = frames[1,0]
        with self.assertRaisesRegex(ValueError,'Invalid cuff'):
            panel_strain(frames,faces)

    def test_strain_counts_distinct_edges_even_if_the_peak_repeats(self):
        base = np.array([[0.,0.,0.],[1.,0.,0.],[0.,2.,0.]])
        peak = base.copy()
        peak[1,0] = 2
        points = np.stack([base,peak,peak,base])
        edges = np.array([[0,1],[1,2],[0,2]])
        faces = np.array([[0,1,2]])
        report, ratios = strain(points,edges,faces,[0,1])
        self.assertEqual(report['over_1_8'],1)
        self.assertEqual(report['peak_frame'],1)
        np.testing.assert_array_equal(ratios[:,0],[1,2,2,1])
        points[2,1] = points[2,0]
        with self.assertRaisesRegex(ValueError,'Invalid edge'):
            strain(points,edges,faces,[0,1])

    def test_allowance_uses_peak_across_keys_and_preserves_remote_vertices(self):
        faces = np.array([[0,1,2],[1,3,2]])
        for shirt,origin in [(True,[.197,1.325,-.050]),(False,[0.,.84,.01])]:
            rest = origin + np.array([[0.,0.,0.],[0.,.005,0.],[0.,0.,.005],[.22,.005,.005]])
            peak = rest.copy()
            peak[1,1] += .007
            keys = np.array([rest,peak,rest])
            original = keys.copy()
            shift = seam_allowance(rest,faces,keys,shirt)
            np.testing.assert_array_equal(keys,original)
            np.testing.assert_array_equal(shift[3],0.)
            self.assertGreater(shift[1,1]-shift[0,1],0.)
            np.testing.assert_array_equal(seam_allowance(rest,faces,keys[[0,2]],shirt),0.)
            keys[1,1] = rest[0]
            with self.assertRaisesRegex(ValueError,'Invalid edge'):
                seam_allowance(rest,faces,keys,shirt)

    def test_facing_diagonal_shortens_without_moving_seams_or_flipping_uvs(self):
        p = np.array([[0.,0.,0.],[3.,0.,0.],[5.,1.,0.],[2.,1.,0.]])
        f = np.array([[0,1,2],[0,2,3]])
        uv = np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
        corners = uv[f]
        shorten_diagonals(p,f,corners,1,1)
        np.testing.assert_array_equal(f,[[0,1,3],[1,2,3]])
        np.testing.assert_array_equal(corners,uv[f])
        self.assertTrue((np.linalg.det(corners[:,1:]-corners[:,:1])>0).all())
        with self.assertRaisesRegex(ValueError,'facing triangles'):
            shorten_diagonals(p,f,corners,1,1)

    @unittest.skipUnless((OUT/outfit.MODEL).exists(),'Requires the owner-local apparel export')
    def test_preserve_complete_parent_and_add_only_cloth_tracks(self):
        self.assertEqual(digest((OUT/outfit.MODEL).read_bytes()),
                         'd0c70e45703649954195cbbd124a20a69f7c371a8e90c6d612effad5bbcfa669')
        self.check_parent(OUT, (13930,6557))

    def check_parent(self, folder, triangles):
        parent, original = load(outfit.SOURCE)
        doc, binary = load(folder/outfit.MODEL)
        self.assertEqual(binary[:len(original)],original)
        for key in ('nodes','meshes','materials','accessors','bufferViews','textures','images'):
            self.assertEqual(doc[key][:len(parent[key])],parent[key])
        self.assertEqual(doc['skins'],parent['skins'])
        layers = [166,167,168] if folder in (EYES,CURRENT,CREASES,NEUTRAL,SETTLED,RELIEVED,SLIDING) else [166,167]
        self.assertEqual(doc['scenes'][0]['nodes'],parent['scenes'][0]['nodes']+layers)
        clip, = doc['animations']
        for key in ('channels','samplers'):
            old = parent['animations'][0][key]
            self.assertEqual(clip[key][:len(old)], old)
            self.assertEqual(len(clip[key]),len(old)+2)
        for i,node in enumerate((166,167),1):
            self.assertEqual(doc['nodes'][node]['skin'],0)
            self.assertEqual(doc['nodes'][node]['mesh'],i)
            channel = clip['channels'][488+i]
            self.assertEqual(channel['target'],dict(node=node,path='weights'))
            sampler = clip['samplers'][channel['sampler']]
            times = accessor(doc,binary,sampler['input']).ravel()
            self.assertTrue(np.all(np.diff(times)>0))
            self.assertEqual((times[0],times[-1]),(0,4))
            primitive, = doc['meshes'][i]['primitives']
            values = accessor(doc,binary,sampler['output']).reshape(len(times),len(primitive['targets']))
            np.testing.assert_array_equal(values,values[::-1])
            self.assertTrue(np.any(values))
            attrs = {k:accessor(doc,binary,v) for k,v in primitive['attributes'].items()}
            self.assertLess(attrs['JOINTS_0'].max(),163)
            self.assertTrue((attrs['JOINTS_0'][attrs['WEIGHTS_0']==0]==0).all())
            np.testing.assert_allclose(attrs['WEIGHTS_0'].sum(axis=1),1,atol=2e-7)
            tri = accessor(doc,binary,primitive['indices']).reshape(-1,3)
            self.assertEqual(len(tri),triangles[i-1])
            self.assertLess(tri.max(),len(attrs['POSITION']))
        with self.assertRaisesRegex(ValueError,'Preserve'):
            outfit.build(folder.name)

    @unittest.skipUnless((PRIOR/outfit.MODEL).exists(),'Requires the owner-local v3 export')
    def test_preserve_previous_crew_neck_export(self):
        self.assertEqual(digest((PRIOR/outfit.MODEL).read_bytes()),
                         'f3bf8e24574c9ceccea4b3d7bfd73f73ece3550752bac32e36cd3a3d0f194f6e')
        self.check_parent(PRIOR, (14990,8237))

    @unittest.skipUnless((PRINTS/outfit.MODEL).exists(),'Requires the owner-local v4 export')
    def test_preserve_first_print_panel_export(self):
        self.assertEqual(digest((PRINTS/outfit.MODEL).read_bytes()),
                         '220786bdf5b0ef9b05fc62baf59728d9d19d858323b1dffa107d73ee98c980e4')
        self.check_parent(PRINTS, (14990,8237))

    @unittest.skipUnless((TURNED/outfit.MODEL).exists(),'Requires the owner-local v5 export')
    def test_preserve_first_turned_hem_export(self):
        self.assertEqual(digest((TURNED/outfit.MODEL).read_bytes()),
                         'f9b4e3292e695cc141527678d34c7d8f7666dbb6de64a7b3fd2421eeab36bfcf')
        self.check_parent(TURNED, (16398,8237))

    @unittest.skipUnless((PANEL/outfit.MODEL).exists(),'Requires the owner-local v6 export')
    def test_preserve_first_waist_adjustment(self):
        self.assertEqual(digest((PANEL/outfit.MODEL).read_bytes()),
                         'f0b88f174b18262a02d062a96d626cdf075901f3e9489e77f3bbe44130591f3a')
        self.check_parent(PANEL, (16398,9245))

    @unittest.skipUnless((LINED/outfit.MODEL).exists(),'Requires the owner-local v7 export')
    def test_preserve_first_lined_export(self):
        self.assertEqual(digest((LINED/outfit.MODEL).read_bytes()),
                         '25b764d62b5e092edc6ae1e53b993cb68c528cc3dd7b40269da01a4cf5738f5d')
        self.check_parent(LINED, (19518,11597))

    @unittest.skipUnless((EYES/outfit.MODEL).exists(),'Requires the owner-local v9 export')
    def test_preserve_prior_dressed_export(self):
        self.assertEqual(digest((EYES/outfit.MODEL).read_bytes()),
                         '513853ab9bbc27ccc815256af68b955e915d4ba1e804e5a6745629ea8848a56d')
        self.check_parent(EYES, (19518,11597))

    @unittest.skipUnless(all((p/outfit.MODEL).exists() for p in (CREASES,NEUTRAL)),
                         'Requires the owner-local v12 and v13 exports')
    def test_distinct_reference_cut_preserves_animated_corners_and_skin(self):
        self.check_parent(NEUTRAL,(21118,11597))
        old,before = load(CREASES/outfit.MODEL)
        doc,blob = load(NEUTRAL/outfit.MODEL)
        for i in (1,2):
            with self.subTest(mesh=i):
                mesh = doc['meshes'][i]
                self.assertNotIn('weights',doc['nodes'][165+i])
                self.assertEqual(mesh['weights'],[0.]*len(mesh['primitives'][0]['targets']))
                a, = old['meshes'][i]['primitives']
                b, = mesh['primitives']
                # Normal fans can split differently. Correspondence is by
                # indexed triangle corner, never by the raw vertex number.
                left = accessor(old,before,a['indices']).ravel()
                right = accessor(doc,blob,b['indices']).ravel()
                for key in ('JOINTS_0','WEIGHTS_0','TEXCOORD_0','COLOR_0'):
                    np.testing.assert_array_equal(accessor(old,before,a['attributes'][key])[left],
                                                  accessor(doc,blob,b['attributes'][key])[right])
                base = accessor(old,before,a['attributes']['POSITION']).astype(float)
                bind = accessor(doc,blob,b['attributes']['POSITION']).astype(float)
                self.assertGreater(np.linalg.norm(bind[right]-base[left],axis=1).max(),.005)
                for first,second in zip(a['targets'],b['targets'],strict=True):
                    reference = base + accessor(old,before,first['POSITION'])
                    posed = bind + accessor(doc,blob,second['POSITION'])
                    np.testing.assert_allclose(posed[right], reference[left], rtol=0, atol=2e-7)
                for data,raw in ((old,before),(doc,blob)):
                    animation, = data['animations']
                    sampler = animation['samplers'][animation['channels'][488+i]['sampler']]
                    keys = [accessor(data,raw,sampler[k]) for k in ('input','output')]
                    if data is old:
                        original = keys
                    else:
                        for x,y in zip(keys,original,strict=True):
                            np.testing.assert_array_equal(x,y)

    @unittest.skipUnless((NEUTRAL/outfit.MODEL).exists() and outfit.ART.exists(),
                         'Requires private artwork and the owner-local v13 export')
    def test_print_check_uses_actual_first_morph_key(self):
        doc,blob = load(NEUTRAL/outfit.MODEL)
        png = outfit.atlas()
        verify_prints(doc,blob,png)
        animation, = doc['animations']
        sampler = animation['samplers'][animation['channels'][489]['sampler']]
        output = doc['accessors'][sampler['output']]
        view = doc['bufferViews'][output['bufferView']]
        offset = view.get('byteOffset',0) + output.get('byteOffset',0)
        damaged = bytearray(blob)
        damaged[offset:offset+4] = bytes(4)
        with self.assertRaisesRegex(ValueError,'Wrong standing print'):
            verify_prints(doc,damaged,png)

    @unittest.skipUnless(all((p/outfit.MODEL).exists() for p in (NEUTRAL,SETTLED)),
                         'Requires private v13 and v14 apparel')
    def test_settled_shorts_keep_tee_keys_bind_cut_and_inner_return(self):
        self.check_parent(SETTLED,(21118,11597))
        old, original = load(NEUTRAL/outfit.MODEL)
        doc, blob = load(SETTLED/outfit.MODEL)
        self.assertEqual(image_bytes(doc,blob,3),image_bytes(old,original,3))
        self.assertEqual(image_bytes(doc,blob,4),image_bytes(old,original,4))
        for i in (1,2):
            a, = old['meshes'][i]['primitives']
            b, = doc['meshes'][i]['primitives']
            left = accessor(old,original,a['indices']).reshape(-1,3)
            right = accessor(doc,blob,b['indices']).reshape(-1,3)
            self.assertEqual(doc['meshes'][i]['weights'],[0.]*len(b['targets']))
            self.assertEqual(set(a['attributes']),set(b['attributes']))
            for key in a['attributes']:
                if i==2 and key=='NORMAL':
                    continue  # New all-pose smoothing fans on the shorts.
                np.testing.assert_array_equal(accessor(old,original,a['attributes'][key])[left],
                                              accessor(doc,blob,b['attributes'][key])[right])
            for k,(u,v) in enumerate(zip(a['targets'],b['targets'],strict=True)):
                for key in ('POSITION','NORMAL'):
                    before = accessor(old,original,u[key])[left]
                    after = accessor(doc,blob,v[key])[right]
                    if i==1 or (key=='POSITION' and k==0):
                        np.testing.assert_array_equal(before,after)
                    elif key=='POSITION':
                        # Compare decoded float32 positions. Subtracting the
                        # lip motion from the relative offsets before sewing
                        # can leave rounding residue in a near-zero delta.
                        inner = 6557+7*2*168
                        bind = accessor(doc,blob,b['attributes']['POSITION'])[right[inner:]]
                        np.testing.assert_array_equal(bind+before[inner:],bind+after[inner:])
                        if k==len(b['targets'])-1:
                            self.assertGreater(np.linalg.norm(after-before,axis=2).max(),.010)

    @unittest.skipUnless((CURRENT/outfit.MODEL).exists(),'Requires the owner-local v11 export')
    def test_studio_export_and_turns_preserve_welded_skin_and_uv_seams(self):
        self.check_parent(CURRENT, (21118,11597))
        manifest = CURRENT/'provenance.json'
        record = json.loads(manifest.read_bytes())
        preview = (Path(outfit.__file__).parent/'athlete_preview.js').read_text(encoding='utf8')
        model = CURRENT/outfit.MODEL
        self.assertEqual(record['model']['sha256'],digest(model.read_bytes()))
        self.assertIn(f"folder:'{CURRENT.name}/'",preview)
        self.assertIn(digest(manifest.read_bytes()),preview)
        self.assertIn(record['model']['sha256'],preview)
        self.assertFalse(record['public_ready'])
        self.assertEqual(record['human_review'],'pending')
        self.assertEqual(record['art_quality'],'PARTIAL')
        self.assertIn(outfit.RIGHTS,(CURRENT/'ATTRIBUTION.md').read_text(encoding='utf8'))
        doc,binary = load(model)
        for i,expected_rim in [(1,516),(2,375)]:
            primitive, = doc['meshes'][i]['primitives']
            attrs = {k:accessor(doc,binary,v) for k,v in primitive['attributes'].items()}
            uv = attrs['TEXCOORD_0']
            self.assertTrue(((uv>=0)&(uv<=1)).all())
            tri = accessor(doc,binary,primitive['indices']).reshape(-1,3)
            self.assertEqual(len(primitive['targets']),7 if i==1 else 13)
            if i==1:
                # Each 80-edge sleeve has three turned rows plus five fitted rows.
                for lo,hi in [(.52,.60),(.64,.72)]:
                    sleeves = ((uv[:,0]<.22)&(uv[:,1]>=lo)&(uv[:,1]<=hi))[tri].all(axis=1)
                    self.assertEqual(sleeves.sum(),8*80*2)
                # Four bands of 176 quads. The material seam must be clear
                # of both the neckline binding and the two printed panels.
                strip = ((uv[:,0]<.22)&(uv[:,1]>.86))[tri].all(axis=1)
                self.assertEqual(strip.sum(),4*176*2)
                self.assertLess(attrs['POSITION'][tri[strip],1].max(),1.03)
            else:
                # Eight turned rows plus seven lining rows on each 84-edge opening.
                strip = (uv[:,1]>=.75)[tri].all(axis=1)
                self.assertEqual(strip.sum(),15*168*2)
            _,first,labels = np.unique(attrs['POSITION'],axis=0,return_index=True,return_inverse=True)
            # UV splits must stay sewn even between morph keys.
            for values in [attrs['WEIGHTS_0'],attrs['JOINTS_0'],attrs['NORMAL']] + [
                    accessor(doc,binary,k) for target in primitive['targets'] for k in target.values()]:
                np.testing.assert_array_equal(values,values[first[labels.ravel()]])
            weld = labels.ravel()[tri]
            edges = np.vstack([weld[:,[j,(j+1)%3]] for j in range(3)])
            self.assertEqual(len(np.unique(edges,axis=0)),len(edges))
            _,counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
            self.assertEqual(sum(counts==1),expected_rim)
            self.assertEqual(record['garments'][i-1]['rim_vertices'],expected_rim)
            pbr = doc['materials'][primitive['material']]['pbrMetallicRoughness']
            png = image_bytes(doc,binary,pbr['baseColorTexture']['index'])
            self.assertTrue(np.all(np.linalg.det(uv[tri[:,1:]]-uv[tri[:,:1]])<0))
            if i==2:
                self.assertEqual(digest(png),record['shorts_fabric_sha256'])
                self.assertEqual(png,outfit.shorts_fabric())
            elif outfit.ART.exists():
                self.assertEqual(png,outfit.atlas())

    @unittest.skipUnless((CURRENT/outfit.MODEL).exists(),'Requires the owner-local v11 export')
    def test_owner_art_and_notices_are_identified_separately_from_mpfb(self):
        doc,_ = load(CURRENT/outfit.MODEL)
        record = json.loads((CURRENT/'provenance.json').read_bytes())
        self.assertEqual(record['rights'],outfit.RIGHTS)
        for line in (doc['asset']['copyright'], doc['images'][3]['name'],
                     (CURRENT/'ATTRIBUTION.md').read_text(encoding='utf8')):
            self.assertIn('all rights reserved by the owner',line)
            self.assertIn('excluded from the CC0 and MIT grants',line)
        self.assertEqual({Path(a['path']).stem:a['sha256'] for a in record['artwork']},
                         {name:sha for name,(sha,_) in outfit.ARTWORK.items()})
        self.assertEqual({n['path'] for n in record['notices']},
                         {'ATTRIBUTION.md','licenses/MPFB-LICENSE.md','licenses/MPFB-ASSETS-CC0.md',
                          'licenses/MPFB-CODE-GPL3.md','licenses/OPENGYM-MIT.txt','licenses/THREE-LICENSE.txt'})
        for n in record['notices']:
            data = (CURRENT/n['path']).read_bytes()
            self.assertEqual(digest(data),n['sha256'])
            self.assertTrue(data.startswith((outfit.gray.PARENT.parent/n['path']).read_bytes()))
        self.assertFalse(any(CURRENT.rglob('*.png')))

    @unittest.skipUnless((CURRENT/outfit.MODEL).exists() and outfit.ART.exists(),'Requires private art and v11')
    def test_embedded_prints_match_the_supplied_alpha_and_standing_projection(self):
        doc,blob = load(CURRENT/outfit.MODEL)
        result = verify_prints(doc,blob,outfit.atlas())
        record = json.loads((CURRENT/'provenance.json').read_bytes())
        self.assertEqual(record['print_readback'],result)
        self.assertEqual(record['atlas_sha256'],'91c8d51c299343513c863e8bbf5b631f91cfcff75ad5926d123fa0998c0a821b')
        rgb = np.asarray(Image.open(BytesIO(image_bytes(doc,blob,3))))
        decoded = Image.open(BytesIO(image_bytes(doc,blob,3))).convert('RGBA')
        reader = (outfit.ROOT/'studio/athlete_shirt.js').read_text(encoding='utf8')
        self.assertIn(digest(decoded.tobytes()), reader)
        for name,x,y,w,h,count,center in [('chest',564,311,128,80,1501,[.09,1.339]),
                                           ('back',1344,248,384,374,76564,[0.,1.269])]:
            src = Image.open(outfit.ART/(name+'.png')).convert('RGBA')
            rgba = np.asarray(src.resize((w,h),Image.Resampling.LANCZOS),int)
            alpha = rgba[:,:,3:]
            ref = (rgba[:,:,:3]*alpha + (255-alpha)*[36,37,39] + 127)//255
            np.testing.assert_array_equal(rgb[y:y+h,x:x+w],ref)
            panel = result['panels'][name]
            self.assertEqual(panel['changed_texels'],count)
            self.assertEqual(list(panel['standing_center_m']),center)
            self.assertLess(panel['max_xy_error_m'],1e-6)
        doc['materials'][1]['pbrMetallicRoughness']['baseColorFactor'] = [1,.7,1,1]
        with self.assertRaisesRegex(ValueError,'albedo'):
            verify_prints(doc,blob,outfit.atlas())

    @unittest.skipUnless((OUT/outfit.MODEL).exists(),'Requires the owner-local apparel export')
    def test_embedded_fabric_and_rights(self):
        doc,binary = load(OUT/outfit.MODEL)
        metadata = json.loads((OUT/'provenance.json').read_bytes())
        for path in metadata['notices']:
            self.assertEqual(digest((OUT/path['path']).read_bytes()),path['sha256'])
        self.assertIn(outfit.RIGHTS,doc['asset']['copyright'])
        self.assertIn(outfit.RIGHTS,(OUT/'ATTRIBUTION.md').read_text(encoding='utf8'))
        self.assertIs(metadata['public_ready'],False)
        self.assertEqual(metadata['art_quality'],'PARTIAL')
        tee, = doc['meshes'][1]['primitives']
        uv = accessor(doc,binary,tee['attributes']['TEXCOORD_0'])
        self.assertTrue(((uv>=0) & (uv<=1)).all())
        pos = accessor(doc,binary,tee['attributes']['POSITION'])
        front = uv[:,0]<.5
        for mask,offset,sign in ((front,.25,1),(~front,.75,-1)):
            np.testing.assert_allclose(uv[mask,0],offset+sign*pos[mask,0]/1.6,atol=1e-7)
        np.testing.assert_allclose(uv[:,1],(1.6-pos[:,1])/.8,atol=2e-7)
        tex = doc['materials'][tee['material']]['pbrMetallicRoughness']['baseColorTexture']['index']
        self.assertEqual(digest(image_bytes(doc,binary,tex)),metadata['atlas_sha256'])
        self.assertEqual(metadata['atlas_sha256'],'0e4501961db5bd5aac660b263be47794321a8483cb5ae3d54a8b150faa2da85f')
        if outfit.ART.exists():
            self.assertEqual(image_bytes(doc,binary,tex),outfit.atlas((28,29,31)))
