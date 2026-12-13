"""Local asset checks for the actual skinned, owner-branded squat derivative."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
import athlete_apparel as outfit
from athlete_garments import cut, turn_edge
from athlete_graphite import LANE, digest, image_bytes
from heatsy_gltf import accessor, load


OUT = LANE / 'apparel-v1'
CURRENT = LANE / 'apparel-v3'


class ApparelTests(unittest.TestCase):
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
        self.assertEqual(doc['scenes'][0]['nodes'],parent['scenes'][0]['nodes']+[166,167])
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

    @unittest.skipUnless((CURRENT/outfit.MODEL).exists(),'Requires the owner-local v3 export')
    def test_studio_export_and_turns_preserve_welded_skin_and_uv_seams(self):
        self.check_parent(CURRENT, (14990,8237))
        manifest = CURRENT/'provenance.json'
        record = json.loads(manifest.read_bytes())
        preview = (Path(outfit.__file__).parent/'athlete_preview.js').read_text(encoding='utf8')
        model = CURRENT/outfit.MODEL
        self.assertEqual(record['model']['sha256'],digest(model.read_bytes()))
        self.assertIn("folder:'apparel-v3/'",preview)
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
            if i==2:
                self.assertTrue(np.all(np.linalg.det(uv[tri[:,1:]]-uv[tri[:,:1]])<0))
                self.assertEqual(digest(png),record['shorts_fabric_sha256'])
                self.assertEqual(png,outfit.shorts_fabric())
            elif outfit.ART.exists():
                self.assertEqual(png,outfit.atlas())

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
