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
from athlete_graphite import LANE, digest, image_bytes
from heatsy_gltf import accessor, load


OUT = LANE / 'apparel-v1'


class ApparelTests(unittest.TestCase):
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
        parent, original = load(outfit.SOURCE)
        doc, binary = load(OUT/outfit.MODEL)
        self.assertEqual(digest((OUT/outfit.MODEL).read_bytes()),
                         'd0c70e45703649954195cbbd124a20a69f7c371a8e90c6d612effad5bbcfa669')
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
            self.assertEqual(len(tri),13930 if i==1 else 6557)
            self.assertLess(tri.max(),len(attrs['POSITION']))
        with self.assertRaisesRegex(ValueError,'Preserve'):
            outfit.build('apparel-v1')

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
            self.assertEqual(image_bytes(doc,binary,tex),outfit.atlas())
