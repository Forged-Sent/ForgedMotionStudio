"""Trace strict A-pose crossings in the lined squat outfit. Run with background Blender.

The animation audit starts at t=0. This audit uses the loaded node transforms
and default morph weights before playing any action. No body mask or culling.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hand_capabilities_validate import Clip, posed_vertices
from heatsy_gltf import load


PAIRS = [(1,0,'tee_body'), (2,0,'shorts_body'), (1,1,'tee_self'),
         (2,2,'shorts_self'), (1,2,'tee_shorts'), (3,0,'eyes_body'),
         (3,3,'eyes_self'), (3,1,'eyes_tee'), (3,2,'eyes_shorts')]


def piercings(source, target):
    """Yield pair index, edge start, edge fraction, point and opposite barycentrics."""
    def dot(x,y):
        return np.einsum('ij,ij->i',x,y)

    a,b,c = target.transpose(1,0,2)
    normal = np.cross(b-a,c-a)
    area2 = dot(normal,normal)
    if not np.all(np.isfinite(area2) & (area2>0)):
        raise ValueError('Invalid target triangle')
    signed = np.einsum('ijk,ik->ij', source-a[:,None], normal)
    for i in range(3):
        j = (i+1)%3
        u,v = signed[:,i],signed[:,j]
        t = np.divide(u,u-v,out=np.zeros_like(u,dtype=float),where=u*v<0)
        point = source[:,i] + t[:,None]*(source[:,j]-source[:,i])
        bary = np.stack([dot(np.cross(x-point,y-point),normal)
                         for x,y in ((b,c),(c,a),(a,b))],axis=1)/area2[:,None]
        for k in np.flatnonzero((t>1e-9)&(t<1-1e-9)&(bary.min(axis=1)>1e-9)):
            yield int(k), i, float(t[k]), point[k], bary[k]


def components(endpoints):
    """Join intersection segments only through a common pierced edge and opposite face."""
    neighbors = defaultdict(set)
    for k,keys in enumerate(endpoints):
        for key in keys:
            neighbors[key].add(k)
    todo = {k for k,keys in enumerate(endpoints) if keys}
    while todo:
        stack = [min(todo)]
        group = []
        while stack:
            k = stack.pop()
            if k not in todo:
                continue
            group.append(k)
            todo.remove(k)
            for key in endpoints[k]:
                stack.extend(neighbors[key] & todo)
        yield sorted(group)


def section(mesh, face, center):
    # The v11–13 sewn strips follow turn_edge order. The first cut is the
    # anatomical outer panel, then two triangles per rim edge per strip.
    x,y,z = center
    if mesh == 1:
        if face < 13910:
            if abs(x) > .16 and 1.22 < y < 1.38:
                return 'underarm'
            if z > .06 and y > 1.32:
                return 'upper chest'
            return 'tee shell'
        if face < 16470:
            return 'sleeve roll' if face < 13910+3*320 else 'sleeve facing'
        if face < 19710:
            return 'collar roll' if face < 16470+3*360 else 'collar facing'
        return 'tee hem'
    if mesh == 2:
        if face < 6557:
            return 'gusset' if abs(x)<.075 and .745<y<.951 else 'shorts shell'
        return 'cuff roll' if face < 6557+8*336 else 'leg facing'
    return 'body' if mesh == 0 else 'eye insert'


def default_positions(doc, parts, world):
    positions = []
    for i,part in enumerate(parts):
        node, = [n for n in doc['nodes'] if n.get('mesh')==i]
        if node.get('skin') != 0:
            raise ValueError('Expected shared MPFB skin')
        if 'morph' in part:
            deltas = part['morph'][2]
            weights = node.get('weights',doc['meshes'][i].get('weights',np.zeros(len(deltas))))
            attrs = part['attributes']
            base = attrs['POSITION'] + np.einsum('i,ijk->jk',weights,deltas)
            part = {**part,'attributes':{**attrs,'POSITION':base}}
        positions.append(posed_vertices(part,world))
    return positions


def read_browser(folder, sha, decoded):
    receipt = json.loads((folder/'journey.json').read_bytes())
    if receipt['status'] != 'PASS' or receipt['errors']:
        raise ValueError('Invalid browser evidence')
    asset, = [r for r in receipt['assets'] if r['sha']==sha]
    frame = asset['frames'][0]
    if frame['t'] is not None:
        raise ValueError('Expected unanimated readback')
    points = []
    for file,reference in zip(frame['files'],decoded,strict=True):
        if Path(file['file']).name != file['file']:
            raise ValueError('Expected local browser buffer')
        raw = (folder/file['file']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != file['sha']:
            raise ValueError('Changed browser buffer')
        points.append(np.frombuffer(raw,'<f4').reshape(reference.shape).astype(float))
    return points


def crossing_map(parts, points, standing, trees, left, right):
    hits = trees[left].overlap(trees[right])
    adjacent = 0
    if left == right:
        weld = parts[left]['weld']
        unique = sorted({tuple(sorted((a,b))) for a,b in hits if a!=b})
        hits = [(a,b) for a,b in unique if set(weld[a]).isdisjoint(weld[b])]
        adjacent = len(unique)-len(hits)
    hits = sorted(hits)
    meshes = [left,right]
    contacts = [[] for _ in hits]
    endpoints = [[] for _ in hits]
    detail = {}
    for side,mesh in enumerate(meshes):
        other = meshes[1-side]
        ids = [p[side] for p in hits]
        targets = [p[1-side] for p in hits]
        part = parts[mesh]
        src = part['tri'][ids]
        dst = parts[other]['tri'][targets]
        a = points[mesh][src]
        b = points[other][dst]
        for k,i,t,p,bary in piercings(a,b):
            edge = [i,(i+1)%3]
            u,v = sorted(map(int,part['weld'][ids[k],edge]))
            endpoints[k].append((mesh,u,v,other,targets[k]))
            one = np.array([1-t,t]) @ standing[mesh][src[k,edge]]
            two = bary @ standing[other][dst[k]]
            contacts[k].append(dict(edge_side=side,edge_start=i,fraction=t,xyz_m=p.tolist(),
                                    opposite_barycentric=bary.tolist(),
                                    standing_separation_mm=float(1000*np.linalg.norm(one-two))))
        attrs = part['attributes']
        for face in sorted(set(ids)):
            rows = part['tri'][face]
            key = f'{mesh}/{face}'
            detail[key] = dict(region=section(mesh,face,points[mesh][rows].mean(0)),
                vertices=rows.tolist(), welded=part['weld'][face].tolist(),
                skin=[{part['names'][j]:float(w) for j,w in zip(attrs['JOINTS_0'][r],attrs['WEIGHTS_0'][r])
                       if w>0} for r in rows])
    groups = []
    counts = Counter()
    exposure = Counter()
    for group in components(endpoints):
        records = []
        regions = Counter()
        for k in group:
            a,b = hits[k]
            pair = [detail[f'{mesh}/{face}']['region'] for mesh,face in zip(meshes,hits[k])]
            label = ' / '.join(pair)
            counts[label] += 1
            regions[label] += 1
            # A line-of-sight witness, never a filter on the collision set.
            middle = np.mean([c['xyz_m'] for c in contacts[k]],axis=0)
            blockers = {}
            for view,sign in [('front',1),('rear',-1)]:
                eye = np.array([0.,1.,3.25*sign])
                ray = middle-eye
                nearest = []
                for m,tree in enumerate(trees):
                    _,_,face,distance = tree.ray_cast(eye,ray)
                    if face is not None:
                        nearest.append((distance,m,face))
                if not nearest:
                    raise ValueError('No surface on crossing ray')
                distance,m,face = min(nearest)
                clearance = float(np.linalg.norm(ray)-distance)
                blockers[view] = dict(mesh=m,face=face,nearer_mm=1000*clearance)
                if clearance > 1e-5:
                    exposure[view] += 1
            records.append(dict(faces=[a,b],crossings=contacts[k],nearest=blockers))
        xyz = np.array([c['xyz_m'] for k in group for c in contacts[k]])
        groups.append(dict(count=len(records),regions=dict(regions),
                           min_m=xyz.min(0).tolist(),max_m=xyz.max(0).tolist(),pairs=records))
    return dict(meshes=meshes,excluded_adjacent=adjacent,nonadjacent_bvh=len(hits),
                non_strict=[hits[k] for k,c in enumerate(contacts) if not c],
                proper=sum(counts.values()),regions=dict(counts),obscured_midpoints=dict(exposure),
                components=groups,face_detail=detail)


def measure(model, browser=None):
    import bpy
    from mathutils.bvhtree import BVHTree
    from athlete_apparel_native import surface, expected

    sha = hashlib.sha256(model.read_bytes()).hexdigest()
    doc,blob = load(model)
    parts = [surface(doc,blob,i) for i in range(4)]
    if (len(doc['meshes'])!=4 or [len(p['tri']) for p in parts[1:3]]!=[21118,11597]
            or any('matrix' in node for node in doc['nodes'])):
        raise ValueError('Expected the lined TRS squat cut')
    bind = Clip({**doc,'animations':[]},blob).world(0)
    first = Clip(doc,blob).world(0)
    decoded = default_positions(doc,parts,bind)
    points = decoded if browser is None else read_browser(browser,sha,decoded)
    errors = [float(np.linalg.norm(a-b,axis=1).max()) for a,b in zip(points,decoded)]
    if not all(e < 1e-5 for e in errors):
        raise ValueError('Neutral readback parity failed')
    standing = [expected(part,first,0.) for part in parts]
    trees = [BVHTree.FromPolygons(p,part['tri'],all_triangles=True) for p,part in zip(points,parts)]
    results = {k:crossing_map(parts,points,standing,trees,i,j) for i,j,k in PAIRS}
    nodes = []
    for i,part in enumerate(parts):
        index, = [j for j,n in enumerate(doc['nodes']) if n.get('mesh')==i]
        nodes.append(dict(mesh=i,node=index,name=doc['nodes'][index]['name'],skin=0,
                          triangles=len(part['tri']),raw_position_max_m=float(np.linalg.norm(
                          points[i]-part['attributes']['POSITION'],axis=1).max())))
    skin = parts[0]
    joints = [dict(slot=k,name=skin['names'][k],node=j,
                   bind_operator=(bind[j] @ skin['ibm'][k]).tolist(),
                   first_operator=(first[j] @ skin['ibm'][k]).tolist())
              for k,j in enumerate(skin['joints'])]
    return dict(model=sha,blender=bpy.app.version_string,meshes=nodes,joints=joints,
                source='Chromium' if browser else 'decoded glTF', max_error_m=errors if browser else None,
                scope='Zero-based primitive triangles. Shared welded corners excluded for self only. '
                      'Strict edge/face piercings in either direction. Components share a pierced weld edge '
                      'and receiving face. Obscured means a nearer surface by >10 micrometres on a ray '
                      'to the segment midpoint, not a pixel test. No containment or coplanar guarantee.',
                results=results, human_review='pending',public_ready=False)


if __name__=='__main__':
    model,report,*extra = sys.argv[sys.argv.index('--')+1:]
    if len(extra)>1:
        raise ValueError('Expected model, report and optional browser readback folder')
    result = measure(Path(model),Path(extra[0]) if extra else None)
    with Path(report).open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    for name,row in result['results'].items():
        print(name,row['proper'],len(row['components']),row['regions'],row['obscured_midpoints'])
    if any(row['nonadjacent_bvh'] for row in result['results'].values()):
        sys.exit(2)
