"""Private matched comparison and reproducible standing hand diagnostics."""
import argparse
import html
import json
import os
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'pipeline'),str(ROOT/'reference-library/tools')]
from heatsy_gltf import load,accessor
from qa_glb import Clip
from head_support_validate import influence_masks,deformation,sha
from head_support_build import destination
from lookup import packet_for


def standing(path):
    g,b=load(path);clip=Clip(g,b);world=clip.world(0)
    node=next(n for n in g['nodes'] if 'skin' in n)
    prim=g['meshes'][node['mesh']]['primitives'][0];attrs=prim['attributes'];skin=g['skins'][node['skin']]
    x=accessor(g,b,attrs['POSITION']);j=accessor(g,b,attrs['JOINTS_0']).astype(int);w=accessor(g,b,attrs['WEIGHTS_0'])
    tri=accessor(g,b,prim['indices']).reshape(-1,3).astype(int)
    names=[g['nodes'][i]['name'] for i in skin['joints']]
    ibm=accessor(g,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    ops=np.array([world[i] for i in skin['joints']])@ibm
    posed=sum(w[:,k,None]*np.einsum('nij,nj->ni',ops[j[:,k]],np.c_[x,np.ones(len(x))])[:,:3] for k in range(4))
    masks=influence_masks(names,j,w)
    result=dict(glb_sha256=sha(path),deformation={s:{region:deformation(x,posed,tri,masks[s][region])
        for region in ('hand','digit1','thumb_web')} for s in ('L','R')})
    raw=dict(names=names,positions=x,normals=accessor(g,b,attrs['NORMAL']),indices=tri,weights=w,joints=j,inverse_bind=ibm)
    return result,raw


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True)
    args=parser.parse_args();destination(args.run) # validate run label
    lane=ROOT/'outputs/equipment-library/head-support';capture=lane/'review'/args.run
    record=json.loads((capture/'report.json').read_text())
    if record['status']!='PASS':raise ValueError('Browser comparison did not pass')
    final=lane/'final';digest=sha(final/'goblet.glb')
    if record['glb_sha256']!=digest:raise ValueError('Stale comparison GLB')
    for name,expected in record['file_sha256'].items():
        if sha(ROOT/name)!=expected:raise ValueError('Stale comparison input '+name)
    for item in record['screenshots']:
        if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('Stale screenshot')
    results={};raw={}
    for name,path in [('shaft',ROOT/'outputs/equipment-library/goblet.glb'),('head',final/'goblet.glb')]:
        results[name],raw[name]=standing(path)
    for key in raw['head']:
        if key=='names':
            if raw['head'][key]!=raw['shaft'][key]:raise ValueError('Joint names changed')
        else:np.testing.assert_array_equal(raw['head'][key],raw['shaft'][key])
    results['geometry_skin_bind_unchanged']=True
    (final/'deformation-comparison.json').write_text(json.dumps(results,indent=2))
    out=ROOT/'work/reference-media/packets/goblet-head-support';out.mkdir(parents=True,exist_ok=True)
    relative=lambda p:Path(os.path.relpath(p,out)).as_posix()
    pictures={Path(x['path']).name:x for x in record['screenshots']}
    rows=[]
    for pixels in (960,320):
        for view in ('front','side','three','grip','front-close','thumb-side'):
            for grip in ('shaft','head-support'):
                name=f'{grip}-{view}-{pixels}.png';shot=pictures[name]
                rows.append('<figure><img src="'+relative(ROOT/shot['path'])+'"><figcaption>'+html.escape(name)+'</figcaption></figure>')
    packet=packet_for('dumbbell-goblet-head-support')
    photo=next(r for r in packet['references'] if r['id']=='ref.eb00db6a14bb')
    image=photo['cache']['original']
    reference=('<img src="'+relative(ROOT/image['path'])+'" style="max-width:500px">') if image['status']=='available' else '<p>Reference image unavailable locally.</p>'
    body='<h1>Goblet grip investigation — PARTIAL</h1><p><strong>STATIC PROTOTYPE: contact checks failed. No new repetition or MP4. Unapproved exercise instruction.</strong></p>'
    body+='<p>Each pair shows the preserved shaft grip on the left and the new upper-head target on the right. Screenshots use matched lighting and cameras at standing, at 320 and 960 pixels. No new descent, bottom or return exists.</p>'
    body+='<h2>Reference correspondence</h2><div class="grid"><figure>'+reference+'<figcaption>Source: front grip setup</figcaption></figure><figure><img src="'+relative(ROOT/pictures['head-support-front-close-960.png']['path'])+'"><figcaption>Generated front grip setup — different head shape/size and framing</figcaption></figure></div><p>Fit Women’s Weekly, ref.eb00db6a14bb: front grip setup, upper-head support. Approximate view/phase correspondence only; photographed large hex head differs from the unchanged small round head. Hidden thumbs and exact angles are unknown. <a href="'+html.escape(photo['source_url'])+'">Original source</a>. Internal cached evidence only; no redistribution grant.</p>'
    body+='<h2>Observations</h2><p>Neutral transported thumb transforms reduce the stretched web. Fingers still float and thumb/hand intersections remain. Better web deformation does not establish a usable hold.</p><h2>Matched renders</h2><div class="grid">'+''.join(rows)+'</div>'
    body+='<h2>Decision and proposed next work</h2><p>Stop before animation. A coupled palm/digit contact fit and forearm twist distribution is needed. No character remodeling, hand replacement or skin correction is justified by this pose-only evidence yet. Obtain underside/reverse views before treating hidden thumb contact as established.</p>'
    body+='<p><a href="'+relative(final/'contact-validation.json')+'">Actual exported contacts</a> · <a href="'+relative(final/'deformation-comparison.json')+'">Comparable standing deformation</a> · <a href="'+relative(capture/'report.json')+'">Browser hashes and tests</a></p>'
    (out/'comparison.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Static goblet investigation</title><style>body{background:#121b26;color:#edf3f8;font:16px/1.5 system-ui;max-width:1400px;margin:32px auto;padding:20px}a{color:#9ddcff}strong{color:#ffbd80}.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}figure{margin:0}img{max-width:100%;height:auto}figcaption{padding:8px}</style>'+body+'</html>',encoding='utf-8')
    print(out/'comparison.html')


if __name__=='__main__':main()
