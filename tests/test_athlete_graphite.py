"""The export may change one PBR binding. Everything else belongs to the control."""
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import athlete_graphite as gray
from heatsy_gltf import load, save


@unittest.skipUnless(gray.PARENT.exists(), 'Requires the local wrist-distal-cycle011 evidence')
class GraphiteTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / 'derivative'
        self.model = self.out / gray.MODEL

    def test_full_bin_and_metadata_and_neutral_texels(self):
        record = gray.build(self.out)
        self.assertEqual(record, gray.build(self.out, verify=True))
        self.assertEqual(record['model']['sha256'], 'f32405d1fdfcfea2a80015f0e34ba4b38667914a4bd1e1953edc792116cdd52d')
        parent, source = load(gray.PARENT)
        doc, binary = load(self.model)
        self.assertEqual(binary[:len(source)], source)
        self.assertEqual((len(source), len(doc['skins'][0]['joints']),
                          len(doc['animations'][0]['channels'])), (8414336, 163, 489))
        material, = doc['materials']
        pbr = material['pbrMetallicRoughness']
        self.assertEqual(pbr['baseColorTexture']['index'], 2)
        self.assertEqual(pbr['metallicRoughnessTexture']['index'], 1)
        def pixels(i):
            return np.array(Image.open(BytesIO(gray.image_bytes(doc, binary, i))))
        tint, roughness, graphite = map(pixels, range(3))
        self.assertTrue(np.any(tint[:,:,0] != tint[:,:,1]))
        self.assertEqual(graphite.shape, (1024, 1024, 3))
        self.assertFalse(np.any(np.ptp(graphite, axis=2)))
        self.assertGreater(np.ptp(graphite[:,:,0]), 40)
        self.assertGreater(np.ptp(roughness[:,:,1]), 45)
        self.assertFalse(roughness[:,:,2].any())
        for key in ('textures', 'images', 'bufferViews'):
            doc[key].pop()
        doc['buffers'] = parent['buffers']
        material['name'] = parent['materials'][0]['name']
        pbr['baseColorTexture']['index'] = 0
        self.assertEqual(doc, parent)
        self.assertEqual(record['human_review'], 'pending')
        self.assertIs(record['public_ready'], False)
        self.assertEqual(len(record['notices']), 6)

    def test_refuses_existing_revision_and_stale_receipt(self):
        gray.build(self.out)
        with self.assertRaises(FileExistsError):
            gray.build(self.out)
        manifest = self.out / 'provenance.json'
        data = json.loads(manifest.read_bytes())
        data['public_ready'] = True
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'provenance'):
            gray.build(self.out, verify=True)

    def test_rehashed_binary_joint_and_texture_corruption(self):
        record = gray.build(self.out)
        for change in ('weight', 'joint', 'albedo'):
            with self.subTest(change=change):
                doc, binary = gray.graphite()
                if change == 'weight':
                    view = doc['accessors'][438]['bufferView']
                    binary[doc['bufferViews'][view]['byteOffset']] ^= 1
                elif change == 'joint':
                    doc['skins'][0]['joints'].reverse()
                else:
                    doc['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index'] = 0
                save(self.model, doc, binary)
                record['model']['sha256'] = gray.digest(self.model.read_bytes())
                (self.out / 'provenance.json').write_text(json.dumps(record))
                with self.assertRaisesRegex(ValueError, 'material-only'):
                    gray.build(self.out, verify=True)

    def test_changed_input_and_missing_license(self):
        fake = self.out.parent / gray.PARENT.name
        fake.with_name('review.json').write_bytes(gray.PARENT.with_name('review.json').read_bytes())
        fake.write_bytes(gray.PARENT.read_bytes()[:-1])
        with patch.object(gray, 'PARENT', fake), self.assertRaisesRegex(ValueError, 'pinned'):
            gray.build(self.out)
        self.assertFalse(self.out.exists())
        gray.build(self.out)
        (self.out / 'licenses/MPFB-ASSETS-CC0.md').write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'notice'):
            gray.build(self.out, verify=True)
