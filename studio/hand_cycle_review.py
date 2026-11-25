"""Generate a local, image/video-only review of a measured hand cycle."""
import argparse
import html
import json
import os
from pathlib import Path
from hand_capabilities import ROOT,output_path,digest


def review(run,capture_label=None):
    folder=output_path(run);capture=folder/'capture'
    if capture_label:output_path(capture_label);capture/=capture_label
    manifest=json.loads((folder/'manifest.json').read_text())
    validation=json.loads((folder/'validation.json').read_text())
    visual=json.loads((folder/'visual-review.json').read_text())
    report=json.loads((capture/'report.json').read_text())
    mh=digest(folder/'manifest.json');vh=digest(folder/'validation.json')
    if report['status']!='PASS' or validation['manifest_sha256']!=mh or visual['manifest_sha256']!=mh or visual['validation_sha256']!=vh:
        raise ValueError('Missing/current successful capture and bound reviews required')
    for name,expected in report['file_sha256'].items():
        if digest(ROOT/name)!=expected:raise ValueError('Changed capture input: '+name)
    def link(name,expected):
        path=(ROOT/name).resolve()
        if not path.is_relative_to(folder.resolve()) or digest(path)!=expected:raise ValueError('Changed or escaped evidence')
        return html.escape(Path(os.path.relpath(path,folder)).as_posix())
    sections=[]
    for row in manifest['cases']:
        id_=row['id'];v=next(r for r in validation['cases'] if r['id']==id_);assessment=visual['cases'][id_]
        videos=[x for x in report['videos'] if x['id']==id_];record=next(x for x in report['cases'] if x['id']==id_)
        media=[]
        for video in videos:
            path=link(video['path'],video['sha256'])
            media.append(f'<figure><video width="320" height="320" controls loop muted playsinline preload="metadata" src="{path}"></video><figcaption>{html.escape(video["view"])} · 6-second loop · 320 px</figcaption></figure>')
        phases=[]
        for sample in record['samples']:
            for view in ('palm','side','three'):
                pair=[next(x for x in sample['views'] if x['view']==view and x['pixels']==size) for size in (320,960)]
                small,large=[link(x['path'],x['sha256']) for x in pair]
                phases.append(f'<figure><a href="{large}"><img width="320" height="320" loading="lazy" src="{small}" alt="{html.escape(id_)} at {sample["time"]} seconds, {view}"></a><figcaption>{sample["time"]} s · {view} · click for 960 px</figcaption></figure>')
        glb=link(str((folder/row['glb']).relative_to(ROOT)),row['sha256'])
        sections.append(f'<section><h2>{html.escape(row["name"])}</h2><p>Technical: {"PASS" if v["technical_pass"] else "FAIL"} · Visual: {html.escape(assessment["visual"])} · Human: PENDING</p><p>{html.escape(assessment["notes"])}</p><p><a href="{glb}">Animated GLB</a></p><div>{"".join(media)}</div><details><summary>Matched open, closing, closed, opening and returned frames</summary><div>{"".join(phases)}</div></details></section>')
    content='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>MPFB hand cycle review</title>
<style>body{background:#0c1118;color:#edf1f6;font:16px/1.6 system-ui;margin:28px}main{max-width:1150px;margin:auto}a{color:#ffbf7d}section{border-top:1px solid #344253;padding:18px 0}section div{display:flex;gap:16px;flex-wrap:wrap}figure{margin:0}figcaption{font-size:13px}video,img{max-width:100%;height:auto}summary{cursor:pointer;padding:14px 0}</style><main>
<h1>Experimental hand opening and closing</h1><p>Bare-hand rig study. No equipment interaction, exercise instruction or approved anatomy. The validated thumb stays fixed; bilateral work remains blocked.</p>'''
    content+=f'<p>{html.escape(visual["summary"])}</p><p><a href="../../../studio/hand-capabilities.html?run={run}">Open interactive viewer: play, pause, scrub and rotate</a> · <a href="validation.json">Measured validation</a> · <a href="visual-review.json">Visual observations</a></p>'
    content+=''.join(sections)+'</main></html>'
    path=folder/'review.html'
    with path.open('x',encoding='utf-8') as stream:stream.write(content)
    return path


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True);parser.add_argument('--capture-label')
    args=parser.parse_args();print(review(args.run,args.capture_label))
