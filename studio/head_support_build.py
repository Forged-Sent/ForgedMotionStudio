"""Reproduce one bounded static grip, preserving existing evidence and assets."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
LANE=ROOT/'outputs/equipment-library/head-support'


def destination(name):
    if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,70}',name):raise ValueError('Use a simple new run name')
    return LANE/name


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',choices=('tilted','knuckle-rim','underside-front','underside-rim'),default='tilted')
    parser.add_argument('--name',default='final',help='New output directory; existing evidence is never overwritten')
    args=parser.parse_args();out=destination(args.name);out.mkdir(parents=True,exist_ok=False)
    env={**os.environ,'FMS_EQUIPMENT_OUTPUT':out.relative_to(ROOT).as_posix(),
         'FMS_GRIP_PRESET':'dumbbell-goblet-head-support','FMS_STATIC_GRIP':'1',
         'FMS_HEAD_SUPPORT_STRATEGY':args.candidate}
    timings={}
    def run(command,name,allowed=(0,)):
        start=time.perf_counter()
        with (out/(name+'.log')).open('w',encoding='utf-8') as stream:
            result=subprocess.run([str(s) for s in command],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
        timings[name]={'seconds':time.perf_counter()-start,'exit_code':result.returncode}
        (out/'timings.json').write_text(json.dumps(timings,indent=2))
        if result.returncode not in allowed:raise RuntimeError(name+' failed; inspect its log')
    blender=[ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe','-b','--factory-startup','--python-exit-code','1','-P']
    run(blender+['studio/goblet_build.py'],'build')
    run([sys.executable,'studio/head_support_validate.py',out/'goblet.glb','--report',out/'contact-validation.json'],'contact',(0,2))
    run(['node','studio/validate_gltf.mjs',out/'goblet.glb'],'gltf')
    run(blender+['studio/head_support_render.py','--',out/'goblet.glb',out/'render'],'render')
    contact=json.loads((out/'contact-validation.json').read_text())
    variation=json.loads((out/'variation.json').read_text())
    variation.update(technical='STATIC PASS' if contact['technical_pass'] else 'PARTIAL — contact checks failed',
                     visual='PARTIAL — static investigation; not accepted',movement='NOT VERIFIED — no new repetition',humanApproval='unapproved')
    (out/'variation.json').write_text(json.dumps(variation,indent=2))
    result=dict(status='PARTIAL',static_contact_pass=contact['technical_pass'],animated=False,
                visual='PARTIAL',movement='NOT VERIFIED',human_approval='unapproved',
                candidate=args.candidate,glb_sha256=contact['glb_sha256'],
                stop_reason='No tested pose satisfied static contact and visual requirements. No animation or video generated.')
    (out/'milestone.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2));return 2


if __name__=='__main__':sys.exit(main())
