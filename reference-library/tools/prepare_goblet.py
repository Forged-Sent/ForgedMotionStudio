"""Create private, non-destructive evidence packets and labeled comparisons.

Reads existing reference metadata, verified local media and saved demo captures.
Never downloads, builds animation, modifies source inspection flags or publishes.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import textwrap

from lookup import ROOT, packet_for, grip_packet_for, render_markdown


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require_current_capture(recorded, current_glb):
    if not current_glb or recorded.get('status')!='PASS' or recorded.get('glb_sha256')!=current_glb:
        raise ValueError('Saved demo capture is missing, failed or stale; compare only a PASS capture bound to the current GLB')


def output_path(root, out=None):
    allowed=Path(root).resolve().parent/'work/reference-media/packets'
    selected=Path(out).resolve() if out else allowed/'goblet'
    if not selected.is_relative_to(allowed.resolve()):
        raise ValueError('Development packets must stay in ignored work/reference-media/packets')
    return selected


def local_source(ref, repo):
    """Prefer photographic originals; animated media uses its labeled preview."""
    original=ref['cache']['original'];preview=ref['cache']['preview']
    if original['status']=='available' and Path(original['path']).suffix.lower() in ('.jpg','.jpeg','.png','.webp'):
        return repo/original['path']
    if preview['status']=='available':
        return repo/preview['path']
    return None


def sheet(path, title, panels):
    from PIL import Image,ImageDraw,ImageFont
    width,cell_w,cell_h=1000,500,420
    canvas=Image.new('RGB',(width,78+cell_h*((len(panels)+1)//2)), '#111b25')
    draw=ImageDraw.Draw(canvas);font=ImageFont.load_default(size=16)
    draw.text((18,12),title,fill='white',font=font)
    draw.text((18,38),'INTERNAL REFERENCE | UNREVIEWED | No camera/phase registration or pose measurements',fill='#ffc477',font=font)
    for i,(image_path,label) in enumerate(panels):
        x=(i%2)*cell_w;y=78+(i//2)*cell_h
        draw.rectangle((x+8,y,x+cell_w-8,y+cell_h-8),outline='#577083')
        if image_path:
            with Image.open(image_path) as im:
                im=im.convert('RGB');im.thumbnail((cell_w-28,270))
                canvas.paste(im,(x+(cell_w-im.width)//2,y+8+(270-im.height)//2))
        else:
            draw.text((x+25,y+110),'NO AVAILABLE MATCHED SOURCE IMAGE',fill='#ffc477',font=font)
        lines=[]
        for part in label.split('\n'):lines.extend(textwrap.wrap(part,54) or [''])
        draw.multiline_text((x+16,y+288),'\n'.join(lines[:6]),fill='white',font=font,spacing=3)
    canvas.save(path)


def validate_plan(plan, packets):
    def require(condition, message):
        if not condition:raise ValueError(message)
    require(len(plan['packets'])==len(packets)==3, 'Exactly three packets required')
    require({entry['id'] for entry in plan['packets']}=={'dumbbell-goblet-head-support','vertical-dumbbell-shaft','kettlebell-goblet-squat'}, 'Unexpected packet identity')
    for entry,packet in zip(plan['packets'],packets):
        refs={r['id']:r for r in packet['references']}
        require(entry['selector'] in ('variation','grip'), 'Unknown selector')
        identity=packet['variation'] if entry['selector']=='variation' else packet['grip']
        require(identity and identity['id']==entry['id'], 'Selected packet identity mismatch')
        require(all(rid in refs for rid in entry['preferred_references']), 'Reference belongs to another packet')
        for row in entry['comparisons']:
            require(row['reference_id'] is None or row['reference_id'] in refs, 'Comparison reference belongs to another packet')
            require(Path(row['demo_image']).name==row['demo_image'] and row['demo_image'].endswith('.png'), 'Invalid demo image path')
            require(bool(row['correspondence']), 'Camera/phase mismatch must be explicit')
        if entry['selector']=='grip':
            require(packet['variation'] is None and entry['id']=='vertical-dumbbell-shaft', 'Shaft is grip-only research')
            require(not entry['preferred_references'] and all(row['reference_id'] is None for row in entry['comparisons']), 'Shaft has no matched visual evidence')


def build(root=ROOT, out=None):
    root=Path(root).resolve();repo=root.parent;out=output_path(root,out)
    plan_path=root/'packets/goblet-development.json';plan=json.loads(plan_path.read_text())
    packets=[(packet_for if e['selector']=='variation' else grip_packet_for)(e['id'],root=root) for e in plan['packets']]
    validate_plan(plan,packets)
    demo=(repo/plan['demo']).resolve()
    if demo!=repo/'outputs/equipment-library':raise ValueError('Only the preserved equipment-library demo is compared')
    # No input file is written. All snapshots and derivatives stay in the cache.
    inputs={}
    def remember(path):
        path=Path(path);inputs[path.relative_to(repo).as_posix()]=digest(path) if path.is_file() else None
    for path in sorted((root/'data').glob('*.json')):remember(path)
    for path in (plan_path,Path(__file__),root/'tools/lookup.py',demo/'goblet.glb',demo/'variation.json',demo/'preview.json',demo/'milestone.json'):remember(path)
    status=json.loads((demo/'milestone.json').read_text()) if (demo/'milestone.json').is_file() else {}
    current_glb=digest(demo/'goblet.glb') if (demo/'goblet.glb').is_file() else None
    recorded=json.loads((demo/'preview.json').read_text()) if (demo/'preview.json').is_file() else {}
    require_current_capture(recorded,current_glb)
    demo_note=dict(glb_sha256=current_glb,reported_status=status,
                   capture_report_matches_glb=bool(current_glb and recorded.get('glb_sha256')==current_glb),
                   limit='Existing screenshots read only. Capture report binds the GLB but does not independently authenticate historical PNG pixels; current PNG hashes are recorded here.')
    out.mkdir(parents=True,exist_ok=True);sections=[];outputs=[]
    for entry,packet in zip(plan['packets'],packets):
        refs={r['id']:r for r in packet['references']}
        for ref in refs.values():
            for record in ref['cache'].values():
                if isinstance(record,dict) and record.get('path') and record['status'] not in ('unsafe_path',):
                    path=(repo/record['path']).resolve()
                    if path.is_relative_to((repo/'work/reference-media').resolve()):remember(path)
        preferred=[];seen=set()
        for rid in entry['preferred_references']:
            ref=refs[rid];source=local_source(ref,repo)
            if source and digest(source) in seen:continue
            if source:seen.add(digest(source))
            preferred.append((source,f"{rid} | {ref['organization']}\n{ref['view']} | {ref['phase']}\nRecorded inspected: {ref['visual_inspected']}; no human approval"))
        if not preferred:preferred=[(None,'Shaft grip: no catalogued exercise variation and no visual source. Staff anecdote only; source link remains in packet.')]
        photo_path=out/(entry['id']+'-references.png');sheet(photo_path,entry['title'],preferred);outputs.append(photo_path)
        panels=[];comparisons=[]
        for row in entry['comparisons']:
            model=demo/row['demo_image'];remember(model)
            ref=refs.get(row['reference_id']);source=local_source(ref,repo) if ref else None
            label=f"MODEL | {row['demo_view']} | {row['demo_phase']}\nSynthetic shaft fixture; not approved instruction."
            panels.append((model if model.is_file() else None,label))
            source_label=(f"{ref['id']} | {ref['organization']}\n{ref['view']} | {ref['phase']}\n" if ref else '')+row['correspondence']
            panels.append((source,source_label))
            comparisons.append({**row,'demo_path':model.relative_to(repo).as_posix(),'demo_sha256':inputs[model.relative_to(repo).as_posix()],
                                'source_path':source.relative_to(repo).as_posix() if source else None,'source_sha256':digest(source) if source else None,
                                'source_url':ref['source_url'] if ref else None})
        compare_path=out/(entry['id']+'-comparison.png');sheet(compare_path,entry['title'],panels);outputs.append(compare_path)
        packet['development_comparison']=dict(title=entry['title'],observed_on=plan['observed_on'],
            visual_observations=entry['observations'],proposed_adjustments_not_executed=entry['proposed_adjustments'],
            comparisons=comparisons,demo=demo_note,approval='unreviewed',
            limitations='Observations are internal visual notes, not edits to catalog inspection attestations. No inferred hidden thumb/finger contact or measured angles.')
        json_path=out/(entry['id']+'.json');json_path.write_text(json.dumps(packet,indent=2,ensure_ascii=False),encoding='utf-8');outputs.append(json_path)
        md=render_markdown(packet,root=root)
        md+='\n\n## Development comparison (not an animation change)\n\n'
        md+='\n'.join('- '+s for s in entry['observations'])
        md+='\n\n### Proposed adjustments — not executed\n\n'+'\n'.join('- '+s for s in entry['proposed_adjustments'])
        md+='\n\n### Camera and phase correspondence\n\n'+'\n'.join('- '+r['correspondence'] for r in entry['comparisons'])
        md+=f'\n\n[Selected reference sheet]({photo_path.name}) · [Labeled comparison]({compare_path.name}) · [Full JSON with hashes]({json_path.name})\n'
        md+='\nInternal cached-media workflow only. Do not publish these derivatives or embed them in app assets.\n'
        md_path=out/(entry['id']+'.md');md_path.write_text(md,encoding='utf-8');outputs.append(md_path)
        sections.append(f'<section><h2>{html.escape(entry["title"])}</h2><p><a href="{md_path.name}">Compact packet</a> · <a href="{json_path.name}">JSON + hashes</a></p><h3>Visual observations</h3><ul>'+''.join('<li>'+html.escape(s)+'</li>' for s in entry['observations'])+f'</ul><img src="{photo_path.name}" alt="Selected source references"><h3>Comparison — cameras, grips and phases may differ</h3><img src="{compare_path.name}" alt="Labeled mismatch comparison"><h3>Proposed adjustments — not executed</h3><ul>'+''.join('<li>'+html.escape(s)+'</li>' for s in entry['proposed_adjustments'])+'</ul></section>')
    index=out/'comparison.html'
    index.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Internal goblet reference comparison</title><style>body{max-width:1100px;margin:32px auto;background:#111b25;color:#eff4f8;font:16px/1.5 system-ui;padding:20px}a{color:#8cd7ff}img{max-width:100%;height:auto}section{border-top:1px solid #537083;margin-top:32px;padding-top:16px}strong{color:#ffc477}</style><h1>Goblet visual development packet</h1><p><strong>INTERNAL ONLY · PARTIAL RESEARCH · HUMAN UNREVIEWED</strong></p><p>Existing synthetic shaft fixture; no animation modified. Source rights retained. Camera/phase labels are qualitative; images are not registered or measurable pose targets.</p>'+''.join(sections)+'</html>',encoding='utf-8');outputs.append(index)
    result=dict(status='PASS',evidence_status='PARTIAL',inputs=inputs,
                outputs={p.relative_to(repo).as_posix():digest(p) for p in outputs},
                packets=[str(out/(e['id']+'.md')) for e in plan['packets']],demo=demo_note,
                generated_source_media=False,downloaded=0,animation_modified=False)
    (out/'manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


def check(root=ROOT,out=None):
    root=Path(root).resolve();repo=root.parent;out=output_path(root,out)
    manifest=json.loads((out/'manifest.json').read_text());stale=[]
    for path,expected in {**manifest['inputs'],**manifest['outputs']}.items():
        resolved=(repo/path).resolve()
        if not resolved.is_relative_to(repo):raise ValueError('Manifest path escapes repository')
        actual=digest(resolved) if resolved.is_file() else None
        if actual!=expected:stale.append(path)
    if stale:raise ValueError('Stale packet; regenerate: '+', '.join(stale))
    return dict(status='PASS',scope='Recorded inputs and generated packets unchanged',packets=manifest['packets'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    result=check() if args.check else build()
    print(json.dumps({k:result[k] for k in ('status','packets')},indent=2))
