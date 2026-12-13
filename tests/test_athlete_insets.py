"""Read back every inherited buffer and channel, independent of the insert generator."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
import athlete_insets as inset
from athlete_graphite import LANE, PARENT, digest
from heatsy_gltf import accessor, load, save


@unittest.skipUnless((LANE/'graphite-v1/graphite.glb').exists(), 'Requires the local graphite control')
class InsertTests(unittest.TestCase):
    def check_export(self, name, source, revision, expected):
        model = LANE/revision/name
        parent, original = load(LANE/source/name)
        doc, data = load(model)
        self.assertEqual(digest(model.read_bytes()),expected)
        record = json.loads(model.with_name('provenance.json').read_bytes())
        self.assertEqual(record['model']['sha256'],expected)
        self.assertEqual(record['parent_binary_bytes'],len(original))
        self.assertEqual(record['parent_binary_sha256'],digest(original))
        self.assertTrue(data.startswith(original))
        self.assertTrue(data.startswith(load(PARENT)[1]))
        source_record = json.loads((LANE/source/'provenance.json').read_bytes())
        self.assertEqual(record['parent']['sha256'],source_record['model']['sha256'])
        self.assertEqual(record['human_review'],'pending')
        self.assertFalse(record['public_ready'])
        self.assertEqual(len(record['notices']),6)
        for ref in record['notices']:
            raw = (model.parent/ref['path']).read_bytes()
            self.assertTrue(raw.startswith((LANE/source/ref['path']).read_bytes()))
            self.assertEqual(digest(raw),ref['sha256'])
        self.assertEqual(doc['nodes'][-1],dict(name='Graphite eyes',mesh=len(parent['meshes']),skin=0))
        self.assertEqual(len(doc['skins'][0]['joints']),163)
        self.assertEqual(doc['animations'],parent['animations'])
        primitive, = doc['meshes'][-1]['primitives']
        attrs = {k:accessor(doc,data,v) for k,v in primitive['attributes'].items()}
        self.assertEqual(doc['nodes'][doc['skins'][0]['joints'][103]]['name'],'head')
        np.testing.assert_array_equal(attrs['JOINTS_0'],np.tile([103,0,0,0],(2352,1)))
        np.testing.assert_array_equal(attrs['WEIGHTS_0'],np.tile([1,0,0,0],(2352,1)))
        rgb = attrs['COLOR_0']
        self.assertTrue(np.all((rgb>=0)&(rgb<=1)))
        self.assertFalse(np.ptp(rgb,axis=1).any())
        normals = attrs['NORMAL']
        np.testing.assert_allclose(np.linalg.norm(normals,axis=1),1,atol=2e-7)
        f = accessor(doc,data,primitive['indices']).reshape(-1,3)
        self.assertEqual(f.shape,(4552,3))
        a,b,c = attrs['POSITION'][f].transpose(1,0,2)
        self.assertTrue(np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>0))
        self.assertGreater(attrs['POSITION'][:,1].min(),1.60)
        # Removing just one appended layer must restore the *entire* original document.
        for key in ('nodes','meshes','materials'):
            doc[key].pop()
        for key in ('bufferViews','accessors'):
            del doc[key][-6:]
        self.assertEqual(doc['scenes'][doc['scene']]['nodes'].pop(),len(parent['nodes']))
        doc['buffers'] = parent['buffers']
        self.assertEqual(doc,parent)
        return data[len(original):]

    @unittest.skipUnless((LANE/'graphite-v3/graphite.glb').exists(),'Requires the local insert export')
    def test_neutral_presentation_preserves_source_and_rig(self):
        self.check_export('graphite.glb','graphite-v1','graphite-v3',
                          'd8adfbb7fb20b83e89972f16fd7c912e46495fed9c62b8d617992476bde42acc')

    @unittest.skipUnless((LANE/'apparel-v9/apparel.glb').exists(),'Requires local garments')
    def test_identical_insert_bytes_on_dressed_and_debug_exports(self):
        dressed = self.check_export('apparel.glb','apparel-v7','apparel-v9',
                                    '513853ab9bbc27ccc815256af68b955e915d4ba1e804e5a6745629ea8848a56d')
        self.assertEqual(dressed,load(LANE/'graphite-v3/graphite.glb')[1][len(load(LANE/'graphite-v1/graphite.glb')[1]):])

    def test_rebuild_preserves_existing_output_and_rejects_rehashed_edits(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            record = inset.build('graphite-v3',lane=folder)
            self.assertEqual(record,inset.build('graphite-v3',lane=folder,verify=True))
            with self.assertRaisesRegex(ValueError,'Preserve'):
                inset.build('graphite-v3',lane=folder)
            model = folder/'graphite-v3/graphite.glb'
            original = model.read_bytes()
            for change in ('parent','inset','clock','metadata'):
                with self.subTest(change=change):
                    model.write_bytes(original)
                    d,b = load(model)
                    raw = bytearray(b)
                    if change=='clock':
                        d['animations'][0]['channels'].reverse()
                    elif change=='metadata':
                        d['asset'] = d.pop('asset')
                    else:
                        raw[0 if change=='parent' else record['parent_binary_bytes']] ^= 1
                    save(model,d,raw)
                    record['model']['sha256'] = digest(model.read_bytes())
                    model.with_name('provenance.json').write_text(json.dumps(record))
                    with self.assertRaisesRegex(ValueError,'Changed'):
                        inset.build('graphite-v3',lane=folder,verify=True)

    def test_refuses_replaced_source_before_creating_directory(self):
        with TemporaryDirectory() as tmp, patch.object(inset.gray,'LANE',Path(tmp).resolve()):
            parent = inset.gray.LANE/'graphite-v1'
            parent.mkdir()
            (parent/'graphite.glb').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'pinned'):
                inset.build('graphite-v3',lane=inset.gray.LANE)
            self.assertFalse((inset.gray.LANE/'graphite-v3').exists())
