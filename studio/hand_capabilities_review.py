"""Present recorded engineering review beside verified captures; never infer approval."""
import argparse
import html
import json
import os
from pathlib import Path

from hand_capabilities import ROOT,output_path,digest


def create_review(run,capture_label=None,contact_views=False):
    folder=output_path(run)
    manifest=json.loads((folder/'manifest.json').read_text())
    validation=json.loads((folder/'validation.json').read_text())
    review=json.loads((folder/'visual-review.json').read_text())
    capture_path=folder/'capture'
    if capture_label:
        output_path(capture_label) # same strict slug contract
        capture_path/=capture_label
    capture=json.loads((capture_path/'report.json').read_text())
    if capture['status']!='PASS':raise ValueError('Capture failed')
    if contact_views and capture.get('profile')!='contact-views/1':raise ValueError('Contact capture profile required')
    if validation['manifest_sha256']!=digest(folder/'manifest.json') or review['manifest_sha256']!=digest(folder/'manifest.json') or review['validation_sha256']!=digest(folder/'validation.json'):
        raise ValueError('Stale validation/review')
    for name,expected in capture['file_sha256'].items():
        if digest(ROOT/name)!=expected:raise ValueError('Changed capture input: '+name)
    pictures={Path(s['path']).name:s for s in capture['screenshots']}
    for shot in pictures.values():
        if digest(ROOT/shot['path'])!=shot['sha256']:raise ValueError('Changed capture')
    sections=[]
    for case in manifest['cases']:
        id_=case['id'];v=next(c for c in validation['cases'] if c['id']==id_);r=review['cases'][id_]
        images=[]
        views=('front','side','three','palm','fingers','wrist') if contact_views else ('palm','three','side','context')
        for diagnostic in (False,True) if contact_views else (False,):
            for view in views:
                suffix='-diagnostic' if diagnostic else ''
                small=pictures[f'{id_}-{view}{suffix}-320.png'];large=pictures[f'{id_}-{view}{suffix}-960.png']
                relative=lambda p:Path(os.path.relpath(ROOT/p,folder)).as_posix()
                label=view+(' · nearest complete-equipment witnesses' if diagnostic else '')
                images.append(f'<figure><a href="{html.escape(relative(large["path"]))}"><img width="320" height="320" src="{html.escape(relative(small["path"]))}" alt="{html.escape(id_+" "+label)}"></a><figcaption>{html.escape(label)}: 320 px; click for 960 px</figcaption></figure>')
        sections.append(f'<section><h2>{html.escape(case["name"])}</h2><p>Technical: {"PASS" if v["technical_pass"] else "FAIL"} · Engineering visual: {html.escape(r["visual"])} · Human: PENDING</p><p>{html.escape(r["notes"])}</p><div>{"".join(images)}</div></section>')
    content='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>MPFB isolated hand review</title>
<style>body{background:#0c1118;color:#e8edf5;font:16px/1.6 system-ui;margin:32px}main{max-width:1400px;margin:auto}a{color:#ffbf7d}section{border-top:1px solid #344253;padding:18px 0}section div{display:flex;flex-wrap:wrap;gap:12px}figure{margin:0}figcaption{font-size:12px}img{display:block;max-width:100%;height:auto}p{max-width:1000px}</style><main>
<h1>MPFB isolated hand review — PARTIAL</h1><p>Experimental static diagnostics. No approved anatomy, exercise instruction or physical load-bearing claim. Bilateral optimization remains BLOCKED.</p>
<p>Recorded engineering assessments appear below. Deliberately failing controls remain visible. No equipment enlargement, hand mesh replacement or skin-weight edit was used.</p>'''
    if review.get('summary'):content+='<p>'+html.escape(review['summary'])+'</p>'
    if contact_views:content+='<p>Matched contact views use one fixed camera reference across candidates. Colored lines join measured closest points on the hand and the complete implement, including its heads; these are not necessarily shaft-contact targets. Cyan and pink segments show hand and equipment normals at a display length of 10 mm. The legend reports the nearest complete-equipment gaps. Separate shaft-specific gaps and contact limits remain in the technical validation; a short nearest-point line does not establish a secure grip.</p>'
    capture_link=(capture_path/'report.json').relative_to(folder).as_posix()
    content+=f'<p><a href="../../../studio/hand-capabilities.html?run={run}">Open rotatable GLBs (local HTTP server required)</a> · <a href="validation.json">Technical evidence</a> · <a href="visual-review.json">Recorded visual review</a> · <a href="{capture_link}">Browser checks</a></p>'
    if review.get('comparisons'):
        comparison=[]
        for item in review['comparisons']:
            paths=[]
            for key,hash_key in (('image','sha256'),('large','large_sha256')):
                path=(ROOT/item[key]).resolve()
                if not path.is_relative_to((ROOT/'outputs').resolve()) or digest(path)!=item[hash_key]:raise ValueError('Invalid comparison image')
                paths.append(html.escape(Path(os.path.relpath(path,folder)).as_posix()))
            comparison.append(f'<figure><a href="{paths[1]}"><img width="320" height="320" src="{paths[0]}" alt="{html.escape(item["title"])}"></a><figcaption>{html.escape(item["title"])}</figcaption></figure>')
        content+='<section><h2>Matched equipment comparison</h2><div>'+''.join(comparison)+'</div></section>'
    content+=''.join(sections)+'</main></html>'
    destination=folder/'review.html'
    with destination.open('x',encoding='utf-8') as stream:stream.write(content)
    return destination


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True);parser.add_argument('--capture-label');parser.add_argument('--contact-views',action='store_true')
    args=parser.parse_args();print(create_review(args.run,args.capture_label,args.contact_views))
