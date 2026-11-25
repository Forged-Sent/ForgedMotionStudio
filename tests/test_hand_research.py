import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_research_build import checked_pose,ALLOWED,build,contact_acceptance
from hand_capabilities_validate import sha

class ResearchBoundaryTests(unittest.TestCase):
    def test_near_palm_does_not_approve_floating_fingers(self):
        r={k:{'shaft':{'gap_m':.002}} for k in ('palm','thumb','digit2','digit3','digit4','digit5')}
        self.assertTrue(contact_acceptance(r))
        for bad in (.059,.005,float('nan'),-1):
            r['digit2']['shaft']['gap_m']=bad
            self.assertFalse(contact_acceptance(r))
        del r['digit2'];self.assertFalse(contact_acceptance(r))
    def test_solver_cannot_change_thumb_or_omit_finger(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'source';p.write_bytes(b'fixture')
            record={'source_sha256':sha(p),'rotations':{n:[0,0,0,1] for n in ALLOWED}}
            self.assertEqual(set(checked_pose(record,p)),ALLOWED)
            record['rotations']['finger1-1.L']=[0,0,0,1]
            with self.assertRaises(ValueError):checked_pose(record,p)
    def test_stale_source_and_invalid_quaternion_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'source';p.write_bytes(b'fixture')
            r={'source_sha256':sha(p),'rotations':{n:[0,0,0,1] for n in ALLOWED}}
            for q in ([0,0,0,0],[0,0,0,2],[0,0,float('nan'),1],[0,0,1]):
                r['rotations'][next(iter(ALLOWED))]=q
                with self.assertRaises(ValueError):checked_pose(r,p)
            r['source_sha256']='0'*64
            with self.assertRaises(ValueError):checked_pose(r,p)
    def test_research_paths_cannot_escape(self):
        for a,b in [('../bad','handhold-test'),('handhold-test','../bad'),('handhold-test','handhold-../../bad')]:
            with self.assertRaises(ValueError):build(a,b)

if __name__=='__main__':unittest.main()
