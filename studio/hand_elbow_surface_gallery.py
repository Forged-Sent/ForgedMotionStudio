"""Offline matched full-surface elbow review; never generates or promotes poses."""
import argparse
from html import escape
import json
import numpy as np
from PIL import Image, ImageDraw
from hand_capabilities import ROOT, digest, output_path
from hand_contact_alignment import case_data
from hand_elbow_calibration_gallery import CAMERA, PATCHES, SIZES, VIEWS, child, capture_file, contact_panel
from hand_elbow_review import project

ORDER=('control','combined','placement','weights','nearest','joint')
COLORS={'potential':'#748fa5','original_crease':'#ff7190','original_torso':'#ffbe63','supplemental':'#bf96ff',
        'raw_entered':'#ffe45c','margin_entered':'#ff3030'}


def read(path):return json.loads(path.read_bytes())


def verify(folder):
    manifest_path=folder/'manifest.json';manifest=read(manifest_path);mh=digest(manifest_path)
    rows=manifest['cases'];entries={r['id']:r for r in rows}
    if len(entries)!=len(rows) or not set(ORDER[:4])<=set(entries) or set(entries)-set(ORDER):
        raise ValueError('Unexpected full-surface case set')
    browser_path=folder/'capture/browser.json';browser=read(browser_path)
    arm_path=folder/'capture/arm-views.json';arm=read(arm_path)
    if browser['status']!='PASS' or browser['manifest_sha256']!=mh or arm['status']!='PASS' or arm['manifest_sha256']!=mh or arm['source_browser_sha256']!=digest(browser_path):
        raise ValueError('Capture evidence is failed or stale')
    consumers={r['id']:r for r in browser['cases']}
    if len(consumers)!=len(browser['cases']) or set(consumers)!=set(entries):raise ValueError('Consumer case mismatch')
    sample_path=folder/'parity-samples.json'
    if browser['samples_sha256']!=digest(sample_path) or browser['tolerance_m']!=1e-5:
        raise ValueError('Unbound parity samples or altered tolerance')
    paths=[manifest_path,browser_path,arm_path,sample_path,folder/'collision-field.json'];measurements={}
    for ident,row in entries.items():
        path=child(folder,row['glb']);measured_path=folder/(ident+'-measurement.json');measured=read(measured_path)
        if digest(path)!=row['sha256'] or measured['glb_sha256']!=row['sha256'] or consumers[ident]['glb_sha256']!=row['sha256'] or not consumers[ident]['passed']:
            raise ValueError('Unbound case: '+ident)
        samples=consumers[ident]['samples']
        if len(samples)!=1 or samples[0]['time']!=0 or any(not s['passed'] or not all(0<=s[k]<1e-5 for k in ('surface_m','equipment_m','joint_m')) for s in samples):
            raise ValueError('Failed consumer parity: '+ident)
        measurements[ident]=measured;paths.extend((path,measured_path))
    field=read(folder/'collision-field.json');column_path=child(folder,field['columns_file'])
    if digest(column_path)!=field['columns_sha256'] or field['source_sha256']!=entries['combined']['sha256']:
        raise ValueError('Unbound collision field')
    with np.load(column_path,allow_pickle=False) as archive:columns={k:archive[k] for k in archive.files}
    pairs=columns['pairs'];gaps=columns['gap_m']
    if pairs.ndim!=2 or pairs.shape[1]!=2 or len(pairs)!=field['candidate_pairs'] or gaps.shape!=(len(pairs),) or not np.isfinite(gaps).all():
        raise ValueError('Invalid neighborhood columns')
    paths.append(column_path);captures={}
    for shot in arm['screenshots']:
        key=shot['id'],shot['view'],shot['pixels']
        if key[0] not in entries or key[1] not in VIEWS or key[2] not in SIZES or shot['time']!=0:continue
        if key in captures:raise ValueError('Duplicate screenshot')
        path=capture_file(folder,shot)
        if digest(path)!=shot['sha256']:raise ValueError('Changed screenshot')
        with Image.open(path) as image:
            if image.size!=(key[2],key[2]):raise ValueError('Wrong screenshot dimensions')
            image.verify()
        captures[key]=shot;paths.append(path)
    for view in VIEWS:
        reference=captures['control',view,960]['state']
        for ident in entries:
            for size in SIZES:
                state=captures[ident,view,size]['state']
                if any(state[k]!=reference[k] for k in CAMERA):raise ValueError('Unmatched camera')
    return entries,measurements,field,columns,captures,{str(p.relative_to(ROOT)):digest(p) for p in paths}


def pairs_array(values,face_count):
    a=np.asarray(values)
    if a.size==0:return np.empty((0,2),dtype=int)
    if a.ndim!=2 or a.shape[1]!=2 or not np.issubdtype(a.dtype,np.integer) or a.min()<0 or a.max()>=face_count:
        raise ValueError('Invalid triangle pair identity')
    return a.astype(int)


def panel(folder,shot,case,row,field,potential,field_map=False):
    with Image.open(capture_file(folder,shot)) as image:base=image.convert('RGBA')
    if shot['view']=='fingers' and not field_map:
        return contact_panel(base,shot,case,row)
    overlay=Image.new('RGBA',base.size);draw=ImageDraw.Draw(overlay);tri=case['data']['tri'];points=case['posed']
    width=max(1,shot['pixels']//400)
    def face_edges(pairs,color):
        ids=np.unique(pairs_array(pairs,len(tri)))
        for face in ids:
            xy=list(map(tuple,project(points[tri[face]],shot['state'],shot['pixels'])))
            draw.line(xy+[xy[0]],fill=color,width=width)
    if field_map:
        for a,b in potential:
            centers=np.array([points[tri[a]].mean(axis=0),points[tri[b]].mean(axis=0)])
            xy=list(map(tuple,project(centers,shot['state'],shot['pixels'])))
            draw.line(xy,fill=COLORS['potential'],width=1)
        for key in ('original_crease','original_torso','supplemental'):face_edges(field[key],COLORS[key])
    else:
        expanded=row['expanded']
        face_edges(expanded['raw'],'#9eafbb')
        face_edges(expanded['margin'],'#d778a3')
        face_edges(expanded['raw_entered'],COLORS['raw_entered'])
        face_edges(expanded['margin_entered'],COLORS['margin_entered'])
        witnesses=row['boundary_witnesses']
        for key,color in (('compressed','#ffb640'),('stretched','#65d6ff')):
            for edge in witnesses[key]:
                xy=list(map(tuple,project(points[np.asarray(edge,dtype=int)],shot['state'],shot['pixels'])))
                draw.line(xy,fill=color,width=width+1)
        for face in witnesses['collapsed']:
            xy=list(map(tuple,project(points[np.asarray(face,dtype=int)],shot['state'],shot['pixels'])))
            draw.polygon(xy,outline='#ffffff')
    return Image.alpha_composite(base,overlay).convert('RGB')


def render(run):
    folder=output_path(run);entries,rows,field,columns,captures,inputs=verify(folder)
    names=[n for n in ORDER if n in entries];generated=[]
    for ident in names:
        for view in VIEWS:
            for size in SIZES:generated.append(f'surface-{ident}-{view}-{size}.png')
    generated += [f'field-{view}-{size}.png' for view in ('side','palm','three','context') for size in SIZES]
    generated += [f'compare-{view}-{size}.png' for view in ('side','palm','fingers','context') for size in SIZES]
    if any(child(folder,n).exists() for n in [*generated,'surface-review.html','surface-render.json']):raise FileExistsError('Use fresh gallery outputs')
    separated=columns['pairs'][columns['gap_m']>1e-9]
    potential=separated[np.unique(np.linspace(0,len(separated)-1,min(128,len(separated)),dtype=int))] if len(separated) else separated
    cases={ident:case_data(child(folder,entries[ident]['glb'])) for ident in names}
    frozen=cases['combined'];tri=frozen['data']['tri']
    pairs_array(columns['pairs'],len(tri))
    np.testing.assert_array_equal(columns['corners'],tri[columns['face_ids']])
    np.testing.assert_allclose(columns['held_m'],frozen['posed'][columns['vertex_ids']],atol=1e-10,rtol=0)
    for key in ('original_crease','original_torso','supplemental'):pairs_array(field[key],len(tri))
    for ident,case in cases.items():
        np.testing.assert_array_equal(case['data']['tri'],tri)
        if not np.isfinite(case['posed']).all():raise ValueError('Nonfinite posed geometry')
        for key in ('raw','margin','raw_entered','margin_entered'):pairs_array(rows[ident]['expanded'][key],len(tri))
        for key,width in (('compressed',2),('stretched',2),('collapsed',3)):
            a=np.asarray(rows[ident]['boundary_witnesses'][key])
            if a.size and (a.ndim!=2 or a.shape[1]!=width or not np.issubdtype(a.dtype,np.integer) or a.min()<0 or a.max()>=len(case['posed'])):
                raise ValueError('Invalid boundary witness')
        for region in PATCHES:
            faces=np.asarray(rows[ident]['geometry']['grip']['contacts'][region]['patch_faces'])
            if faces.ndim!=1 or not faces.size or not np.issubdtype(faces.dtype,np.integer) or faces.min()<0 or faces.max()>=len(tri):
                raise ValueError('Invalid contact patch')
    def save(name,image):
        with child(folder,name).open('xb') as handle:image.save(handle,format='PNG')
    for ident in names:
        for view in VIEWS:
            for size in SIZES:save(f'surface-{ident}-{view}-{size}.png',panel(folder,captures[ident,view,size],cases[ident],rows[ident],field,potential))
    for view in ('side','palm','three','context'):
        for size in SIZES:save(f'field-{view}-{size}.png',panel(folder,captures['combined',view,size],cases['combined'],rows['combined'],field,potential,True))
    for view in ('side','palm','fingers','context'):
        for size in SIZES:
            image=Image.new('RGB',(len(names)*size,size))
            for i,ident in enumerate(names):
                with Image.open(folder/f'surface-{ident}-{view}-{size}.png') as part:image.paste(part,(i*size,0))
            save(f'compare-{view}-{size}.png',image)
    def figure(small,large,label):return f'<figure><a href="{escape(large)}"><img loading="lazy" src="{escape(small)}"></a><figcaption>{escape(label)}</figcaption></figure>'
    sections=[]
    for view,title in VIEWS.items():
        cells=[]
        for ident in names:
            raw=[capture_file(folder,captures[ident,view,size]).relative_to(folder).as_posix() for size in SIZES]
            cells.extend((figure(*raw,'Raw · '+ident),figure(f'surface-{ident}-{view}-320.png',f'surface-{ident}-{view}-960.png','Overlay · '+ident)))
        sections.append(f'<h2>{escape(title)}</h2><div class="grid">'+''.join(cells)+'</div>')
    counts=''.join(f'<tr><td>{escape(n)}</td><td>{len(rows[n]["expanded"]["raw"])}</td><td>{len(rows[n]["expanded"]["margin"])}</td><td>{len(rows[n]["expanded"]["raw_entered"])}</td><td>{len(rows[n]["expanded"]["margin_entered"])}</td></tr>' for n in names)
    maps=''.join(figure(f'field-{v}-320.png',f'field-{v}-960.png','Frozen combined field · '+v) for v in ('side','palm','three','context'))
    comparisons=''.join(figure(f'compare-{v}-320.png',f'compare-{v}-960.png','Matched overlays · '+v) for v in ('side','palm','fingers','context'))
    legends=' · '.join(f'<span style="color:{c}">{escape(k.replace("_"," "))}</span>' for k,c in COLORS.items())
    patch_legend=' · '.join(f'<span style="color:{c}">{n}</span>' for n,c in PATCHES.items())
    html=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Full-surface elbow comparison</title>
<style>body{{background:#121b26;color:#eef4ff;font:16px/1.5 system-ui;max-width:1280px;margin:24px auto;padding:16px}}a{{color:#acd7ff}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}figure{{margin:0}}img{{width:100%;display:block}}td,th{{padding:5px 12px;text-align:left}}</style>
<h1>Held elbow: original, frozen reference and new candidates</h1><p>Columns in comparison PNGs: {escape(' → '.join(names))}. Static engineering review only. No movement, anatomical or human approval.</p>
<p>Raw views remain unannotated. Overlays ignore occlusion. Gray/pink show current raw/margin-qualified pairs; yellow/red mark newly entered pairs. Orange/cyan mark compressed/stretched boundary edges; white marks collapsed triangles.</p>
<p>Historic field legend: {legends}. Gray-blue links show {len(potential)} deterministic representative separated pairs out of {len(separated)}; they are potential neighbors, not collisions. Historical colors are drawn on the frozen combined geometry.</p>
<div class="grid">{maps}</div><p>Six contact patch colors: {patch_legend}. Outlines indicate measured patches, not force or occlusion-aware visibility.</p><h2>Matched comparisons</h2>{comparisons}
<table><tr><th>Case</th><th>Raw</th><th>Margin</th><th>New raw</th><th>New margin</th></tr>{counts}</table>
<p><a href="collision-field.json">Field definition</a> · <a href="capture/browser.json">Browser parity</a> · <a href="capture/arm-views.json">Matched captures</a></p>{''.join(sections)}</html>'''
    if any(digest(ROOT/p)!=value for p,value in inputs.items()):raise ValueError('Input evidence changed during rendering')
    with (folder/'surface-review.html').open('x',encoding='utf-8') as handle:handle.write(html)
    outputs={name:digest(folder/name) for name in [*generated,'surface-review.html']}
    with (folder/'surface-render.json').open('x') as handle:json.dump(dict(schema='elbow-surface-gallery/1',inputs=inputs,outputs=outputs,case_order=names,potential_pairs_shown=len(potential),potential_pairs_total=len(separated),human_approved=False),handle,indent=2)
    return folder/'surface-review.html'

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',default='elbow-full-surface')
    print(render(parser.parse_args().run))
