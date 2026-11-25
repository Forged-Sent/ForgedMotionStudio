"""Adapt the separate LibHand native bake to the existing capability viewer."""
import json
import argparse
import re
from pathlib import Path
import shutil
from hand_capabilities_validate import sha


def main(run):
    if not re.fullmatch(r'deform-reference[a-z0-9-]*',run):raise ValueError('Invalid reference run')
    root=Path(__file__).resolve().parents[1];source=root/'outputs/hand-deformation/libhand-01';out=root/'outputs/hand-capabilities'/run;out.mkdir(exist_ok=False)
    manifest=json.loads((source/'manifest.json').read_text());rows=[]
    for case in manifest['cases']:
        path=source/case['glb']
        if sha(path)!=case['sha256']:raise ValueError('Changed reference export')
        shutil.copy2(path,out/path.name)
        rows.append(dict(id=case['id'],name='LibHand '+case['id'],glb=path.name,sha256=case['sha256'],focus=[0,0,0],contextFocus=[0,0,0],contextDistance=.6,
            handFrame=dict(longitudinal=[-1,0,0],normal=[0,1,0],across=[0,0,-1]),animation=dict(duration=6.,fps=30,key_count=181,loop=True),
            notes='Independent LibHand source-rest → engineering bend → source-rest. Full native weights baked to morphs. No original authored fist or thumb opposition. Native deformation/crossing screens FAIL. Camera labels are source-axis conventions, not measured anatomical planes.'))
    result=dict(schema='hand-capabilities/1',cases=rows,side='L',cameraDistance=.48,bilateral_allowed=False,human_approval='PENDING',reference_manifest_sha256=sha(source/'manifest.json'))
    (out/'manifest.json').write_text(json.dumps(result,indent=2));shutil.copy2(source/'ATTRIBUTION.md',out/'ATTRIBUTION.md');shutil.copy2(source/'LICENSE-CC-BY-3.0.txt',out/'LICENSE-CC-BY-3.0.txt')
    validation=dict(schema='hand-capabilities-validation/1',manifest_sha256=sha(out/'manifest.json'),status='PARTIAL',cases=[dict(id=r['id'],glb_sha256=r['sha256'],technical_pass=False,scope='Native source deformation/crossing failure; morph-bake correspondence is a separate PASS') for r in rows])
    (out/'validation.json').write_text(json.dumps(validation,indent=2))
    page='''<!doctype html><meta charset="utf-8"><title>LibHand reference comparison</title><style>body{background:#101722;color:#eee;font:16px system-ui}iframe{width:48%;height:1050px}a{color:#ffbf7d}</style><h1>LibHand independent reference — rejected engineering bends</h1><p>Left: native LBS bake. Right: native Preserve Volume bake. Source-rest is already mildly bent. Thumb fixed. These are not the original authored LibHand fist. Both fail native deformation/crossing checks. Human approval pending.</p><select id="motion"><option value="middle-pip">Middle PIP</option><option value="combined-fingers">Combined fingers</option></select><button id="play">Play / pause both</button><input id="time" type="range" min="0" max="6" step=".03333333333" value="0"><div id="frames"></div><p><a href="../../../studio/hand-deformation.html">MPFB laboratory</a> · <a href="ATTRIBUTION.md">Attribution</a></p><script>let playing=false;const frames=document.querySelector('#frames');function load(){playing=false;frames.replaceChildren();for(const method of ['lbs','preserve-volume']){const f=document.createElement('iframe');f.src='../../../studio/hand-capabilities.html?run=deform-reference&case='+document.querySelector('#motion').value+'-'+method;frames.append(f);}}document.querySelector('#motion').onchange=load;document.querySelector('#play').onclick=()=>{playing=!playing;for(const f of frames.children)f.contentWindow.handCapabilities?.play(playing);};document.querySelector('#time').oninput=e=>{playing=false;for(const f of frames.children){f.contentWindow.handCapabilities?.play(false);f.contentWindow.handCapabilities?.seek(Number(e.target.value));}};load();</script>'''
    page=page.replace('run=deform-reference&case=',f'run={run}&case=')
    page=page.replace('frames.append(f);', '''f.onload=()=>{const d=f.contentDocument;d.querySelector('h1').textContent='LibHand reference';d.querySelector('footer').textContent='Independent LibHand model · CC BY 3.0 · experimental native-skinning bake · not anatomically approved.';};frames.append(f);''')
    (out/'review.html').write_text(page,encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',default='deform-reference');main(p.parse_args().run)
