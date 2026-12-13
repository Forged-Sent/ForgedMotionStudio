"""Blender readback of the actual unmasked body, garment surfaces and print panels."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import athlete_frame_check
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import accessor, load


def vertices(obj, deps):
    evaluated = obj.evaluated_get(deps)
    points = np.empty((len(evaluated.data.vertices),3),np.float32)
    evaluated.data.vertices.foreach_get('co',points.ravel())
    m = np.asarray(evaluated.matrix_world)
    return (points @ m[:3,:3].T + m[:3,3])[:,[0,2,1]] * [1.,1.,-1.]


def surface(doc, binary, index):
    # Preserve all node indices for the existing single-skin decoder.
    nodes = [n if n.get('mesh',index) == index else {} for n in doc['nodes']]
    part = body({**doc,'nodes':nodes},binary)
    primitive, = doc['meshes'][index]['primitives']
    rest = part['attributes']['POSITION']
    _, labels = np.unique(rest,axis=0,return_inverse=True)
    part['weld'] = labels.ravel()[part['tri']]
    if 'targets' in primitive:
        deltas = np.array([accessor(doc,binary,t['POSITION']) for t in primitive['targets']])
        animation, = doc['animations']
        channel, = [c for c in animation['channels'] if c['target']['path']=='weights'
                    and doc['nodes'][c['target']['node']]['mesh']==index]
        sampler = animation['samplers'][channel['sampler']]
        times = accessor(doc,binary,sampler['input']).ravel()
        weights = accessor(doc,binary,sampler['output']).reshape(len(times),len(deltas))
        if sampler['interpolation']!='LINEAR' or not np.array_equal(weights[0],weights[-1]):
            raise ValueError('Unexpected garment clock')
        part['morph'] = (times,weights,deltas)
    return part


def expected(part, world, t):
    if 'morph' in part:
        times, weights, deltas = part['morph']
        values = np.array([np.interp(t,times,column) for column in weights.T])
        rest = part['attributes']['POSITION']
        moved = rest + np.einsum('i,ijk->jk',values,deltas)
        part = {**part,'attributes':{**part['attributes'],'POSITION':moved}}
    return posed_vertices(part,world)


def rims(part, shirt):
    weld = part['weld']
    edges = np.vstack([weld[:,[i,(i+1)%3]] for i in range(3)])
    unique, count = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    rest = part['attributes']['POSITION']
    _, first = np.unique(rest,axis=0,return_index=True)
    ids = first[np.unique(unique[count==1])]
    x,y,_ = rest[ids].T
    if shirt:
        return {'collar':ids[y>1.39], 'sleeves':ids[(y<=1.39)&(y>1.14)], 'hem':ids[y<=1.14]}
    return {'waist':ids[y>.85], 'leg_hems':ids[y<.85]}


def print_probes(part):
    # Interpolate positions at known texels, independent of the exporter.
    triangles = part['tri']
    uv = part['attributes']['TEXCOORD_0'][triangles]*[2048,1024]
    basis = np.transpose(uv[:,1:]-uv[:,:1],(0,2,1))
    valid = np.where(abs(np.linalg.det(basis))>1e-9)[0]
    def probe(x,y):
        weights = np.linalg.solve(basis[valid],([x,y]-uv[valid,0])[:,:,None])[:,:,0]
        bary = np.column_stack((1-weights.sum(axis=1),weights))
        hits = np.flatnonzero(bary.min(axis=1)>=-1e-7)
        if len(hits)!=1:
            raise ValueError('Ambiguous or missing shirt print projection')
        k = hits[0]
        return triangles[valid[k]],bary[k]
    panels = {}
    for name,x,y,d,w,h in [('chest',628,351,30,64,40),('back',1536,435,125,192,187)]:
        marks = [probe(x-d,y),probe(x+d,y),probe(x,y-d),probe(x,y+d)]
        # Conservative superset, including every triangle whose UV bounds
        # touch even a transparent part of the original print rectangle.
        hits = ((uv.min(1) <= [x+w,y+h]) & (uv.max(1) >= [x-w,y-h])).all(axis=1)
        panels[name] = marks, triangles[hits], np.linalg.inv(basis[hits].transpose(0,2,1))
    return panels


def orientation(probes, points):
    record = {}
    for name, (samples, faces, inverse) in probes.items():
        left,right,top,bottom = [weights @ points[face] for face,weights in samples]
        sign = 1 if name=='chest' else -1
        outward = np.cross(right-left,top-bottom)
        if (sign*(right[0]-left[0])<=0 or top[1]<=bottom[1] or sign*outward[2]<=0
                or name=='chest' and left[0]<=0):
            raise ValueError('Reversed artwork or wrong chest side')
        corners = points[faces]
        edges = corners[:,1:]-corners[:,:1]
        normal = np.cross(edges[:,0],edges[:,1])
        directions = inverse @ edges
        minima = dict(outward_z=float(np.min(sign*normal[:,2]/np.linalg.norm(normal,axis=1))),
                      right_mm_per_texel=float(1000*np.min(sign*directions[:,0,0])),
                      up_mm_per_texel=float(-1000*np.max(directions[:,1,1])))
        if name == 'chest':
            minima['left_of_midline_mm'] = float(1000*corners[:,:,0].min())
        record[name] = dict(triangles=len(faces), minima=minima,
                            center_m=((left+right)*.5).tolist(),dx_m=float(right[0]-left[0]),
                            dy_m=float(top[1]-bottom[1]),normal_z=float(outward[2]/np.linalg.norm(outward)))
    return record


def coverage_probes(part):
    """Fixed front and back torso and hip triangles in the original bind mesh."""
    x,y,z = part['attributes']['POSITION'][part['tri']].mean(axis=1).T
    areas = {'torso':(abs(x)<.125)&(y>1.085)&(y<1.37),
             'hip':(abs(x)<.13)&(y>.81)&(y<.99)}
    return {name:part['tri'][region & ((z>.085)|(z<-.035))] for name,region in areas.items()}


def coverage(points, probes, trees):
    result = {}
    for name, faces in probes.items():
        triangles = points[faces]
        normal = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
        normal /= np.linalg.norm(normal,axis=1)[:,None]
        misses = sum(all(tree.ray_cast(p,n,.12)[2] is None for tree in trees)
                     for p,n in zip(triangles.mean(axis=1),normal))
        result[name] = dict(probes=len(faces),misses=misses)
    return result


def depth_witnesses(trees):
    """Replay the two original 960 px exposures with the Studio perspective."""
    hits = []
    for angle, x, y, face in [(0,476,655,48631), (45,502,626,48525)]:
        a = math.radians(angle)
        eye = np.array([3.15*math.sin(a),1.,.06+3.15*math.cos(a)])
        forward = [0.,.87,.06] - eye
        forward /= np.linalg.norm(forward)
        right = np.array([math.cos(a),0.,-math.sin(a)])
        up = np.cross(right,forward)
        ray = forward + math.tan(math.radians(17.5))*(
            ((2*x+1)/960-1)*right + (1-(2*y+1)/960)*up)
        body_hit, _, shorts = [tree.ray_cast(eye,ray) for tree in trees[:3]]
        if body_hit[2]!=face:
            raise ValueError('Unmasked body or depth witness camera changed')
        hits.append(dict(angle=angle, pixel=[x,y], body_face=face, shorts_face=shorts[2],
                         body_m=body_hit[3], shorts_m=shorts[3],
                         covered=shorts[2] is not None and shorts[3]<body_hit[3]))
    return hits


# Frozen 960 px rays from the unlined hems, shoulder, sleeves and collar.
# The forward sleeve gaps are visible during travel but gone at depth.
TILTED = {
    1.625: [(22.5,-14,570,468,63191,1), (337.5,-14,389,468,10858,1)],
    2.: [(15,-12,494,642,84092,2), (30,-12,502,625,31744,2),
         (0,-12,607,499,63097,1), (60,45,549,400,9779,1), (120,30,550,393,8314,1)],
}


# All 12 interior torso hits seen through the original eye openings in
# the 38 degree sweep of apparel-v7. Keep them distinct from garment gaps.
TRAVEL = [(7.5,38,499,384,62148,3), (352.5,38,459,384,9821,3), (352.5,38,460,384,9821,3)]
SOCKETS = {
    1.875: TRAVEL, 2.125: TRAVEL,
    2.: [(7.5,38,498,387,62149,3), (7.5,38,499,387,62149,3), (7.5,38,500,386,62148,3),
         (352.5,38,459,387,9839,3), (352.5,38,460,387,9820,3), (352.5,38,458,386,9821,3)],
}


def tilted_witnesses(trees, seconds, targets=TILTED):
    """Confirm the original body triangle and a nearer specified surface."""
    hits = []
    for angle, elevation, x, y, face, layer in targets[seconds]:
        a,e = math.radians(angle),math.radians(elevation)
        forward = -np.array([math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e)])
        eye = [0.,.87,.06] - 3.15*forward
        right = np.array([math.cos(a),0.,-math.sin(a)])
        up = np.cross(right,forward)
        ray = forward + math.tan(math.radians(17.5))*(
            ((2*x+1)/960-1)*right + (1-(2*y+1)/960)*up)
        body_hit, cloth = [trees[k].ray_cast(eye,ray) for k in (0,layer)]
        if body_hit[2] != face:
            raise ValueError(f'Changed tilted witness {face} at {angle}, {elevation}')
        label = 'insert' if layer==3 else 'cloth'
        hits.append(dict(seconds=float(seconds),angle=angle,elevation=elevation,pixel=[x,y],body_face=face,
                         layer=layer,body_m=body_hit[3],covered=cloth[2] is not None and cloth[3]<body_hit[3],
                         **{label+'_face':cloth[2],label+'_m':cloth[3]}))
    return hits


def above_knee(part, ids, points, world):
    """Minimum axial distance of each finished cuff above its knee joint."""
    def joint(name):
        return np.asarray(world[part['joints'][part['names'].index(name)]])[:3,3]

    margins = {}
    for sign, side in ((1,'L'),(-1,'R')):
        knee = joint('lowerleg01.'+side)
        thigh = joint('upperleg01.'+side) - knee
        leg = ids[sign*part['attributes']['POSITION'][ids,0]>0]
        margins[side] = float(1000*((points[leg]-knee) @ (thigh/np.linalg.norm(thigh))).min())
    return margins


def hem_band(part, ids):
    """Follow the return from its free rim through four sewn rows, across UV splits."""
    _, first, labels = np.unique(part['attributes']['POSITION'],axis=0,
                                 return_index=True,return_inverse=True)
    weld = part['weld']
    rows = labels.ravel()[ids]
    for _ in range(4):
        touched = np.isin(weld,rows).any(axis=1)
        rows = np.unique(weld[touched])
    return first[rows],first[weld[touched]]


def measure(model, intervals, browser=None):
    doc, binary = load(model)
    model_sha = hashlib.sha256(model.read_bytes()).hexdigest()
    names = ['Human','Training tee','Gym shorts']
    insets = len(doc['meshes'])==4
    if insets:
        names.append('Graphite eyes')
    if len(doc['meshes'])!=len(names):
        raise ValueError('Unaccounted mesh in apparel export')
    frames = {}
    if browser is not None:
        wrist = Path(__file__).resolve().parents[1]/'outputs/realistic-athlete/wrist-distal-cycle011/wrist-supported.glb'
        frames = athlete_frame_check.frames(browser,model_sha,hashlib.sha256(wrist.read_bytes()).hexdigest(),len(names))
    clip = Clip(doc,binary)
    parts = [surface(doc,binary,i) for i in range(len(names))]
    marks = print_probes(parts[1])
    probes = coverage_probes(parts[0])
    edges = [None,rims(parts[1],True),rims(parts[2],False)]
    hem = edges[1]['hem']
    band, band_faces = hem_band(parts[1],hem)
    waist = edges[2]['waist']
    # The lining now turns back up the leg. Its free edge alone would
    # overstate the clearance of the lowest visible point of the cuff.
    cuffs = np.flatnonzero(parts[2]['attributes']['POSITION'][:,1]<.75)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(model.resolve()),bone_heuristic='BLENDER',
                              merge_vertices=False,disable_bone_shape=True)
    rig, = [o for o in scene.objects if o.type=='ARMATURE']
    meshes = [scene.objects[name] for name in names]
    if len(rig.pose.bones)!=163 or any(o.find_armature()!=rig for o in meshes):
        raise ValueError('Garments must share the existing skeleton')
    for mesh,part in zip(meshes,parts):
        indices = np.empty((len(mesh.data.polygons),3),np.int32)
        mesh.data.polygons.foreach_get('vertices',indices.ravel())
        if not np.array_equal(indices,part['tri']):
            raise ValueError('Native triangle order changed')
    rows, baseline, tilted, sockets = [], {}, [], []
    tests = [(1,0,'tee_body'),(2,0,'shorts_body'),(1,2,'tee_shorts'),
             (1,1,'tee_self'),(2,2,'shorts_self')]
    if insets:
        tests.extend([(3,0,'eyes_body'),(3,3,'eyes_self'),(3,1,'eyes_tee'),(3,2,'eyes_shorts')])
    extra = list(SOCKETS) if insets else []
    for t in np.union1d(np.linspace(0.,4.,intervals+1),[*TILTED,*extra,*frames]):
        frame = t*scene.render.fps
        scene.frame_set(math.floor(frame),subframe=frame-math.floor(frame))
        deps = bpy.context.evaluated_depsgraph_get()
        points = [vertices(obj,deps) for obj in meshes]
        world = clip.world(t)
        decoded = [expected(part,world,t) for part in parts]
        errors = [float(np.linalg.norm(p-q,axis=1).max()) for p,q in zip(points,decoded)]
        cross = athlete_frame_check.compare(browser,frames[t],points,decoded) if t in frames else None
        trees = [BVHTree.FromPolygons(p,part['tri'],all_triangles=True) for p,part in zip(points,parts)]
        if t==2.:
            depth = depth_witnesses(trees)
        if t in TILTED:
            tilted.extend(tilted_witnesses(trees,t))
        if insets and t in SOCKETS:
            sockets.extend(tilted_witnesses(trees,t,SOCKETS))
        pairs, witnesses, gaps, drift = {}, {}, {}, {}
        for i,j,key in tests:
            hits = trees[i].overlap(trees[j])
            if i==j:
                weld = parts[i]['weld']
                hits = [(a,b) for a,b in hits if a<b and set(weld[a]).isdisjoint(weld[b])]
            pairs[key] = len(hits)
            witnesses[key] = hits[:5]
        for i in range(1,len(parts)):
            distances = np.array([trees[0].find_nearest(p)[3] for p in points[i]])
            gaps[meshes[i].name] = np.percentile(distances*1000,[0,5,50,95,100]).tolist()
            for name,ids in (edges[i].items() if i<3 else []):
                initial = baseline.setdefault(name,distances[ids])
                drift[name] = float(1000*abs(distances[ids]-initial).max())
        hem_gaps = [trees[2].find_nearest(p)[3]*1000 for p in points[1][hem]]
        band_points = np.vstack((points[1][band],points[1][band_faces].mean(axis=1)))
        band_gaps = [trees[2].find_nearest(p)[3]*1000 for p in band_points]
        if not rows:
            # Pair each shirt rim vertex with its nearest waistband station
            # in the standing horizontal plane. Keep these identities fixed.
            delta = points[1][hem,None]-points[2][waist]
            stations = waist[np.argmin(delta[:,:,0]**2+delta[:,:,2]**2,axis=1)]
        overlap = (points[2][stations,1]-points[1][hem,1])*1000
        rows.append(dict(seconds=float(t),surface_error_m=errors,pairs=pairs,witnesses=witnesses,
                         chromium=cross,waist_overlap_mm=np.percentile(overlap,[0,50,100]).tolist(),
                         hem_band_to_shorts_mm=np.percentile(band_gaps,[0,50,100]).tolist(),
                         hem_to_shorts_mm=np.percentile(hem_gaps,[0,50,100]).tolist(),
                         above_knee_mm=above_knee(parts[2],cuffs,points[2],world),
                         outward_rays_120mm=coverage(points[0],probes,trees[1:3]),
                         vertex_gap_mm=gaps,rim_gap_change_mm=drift,prints=orientation(marks,points[1])))
        if len(rows)==1:
            standing = points
    maximum = max(max(row['surface_error_m']) for row in rows)
    closure = [float(np.linalg.norm(a-z,axis=1).max()) for a,z in zip(standing,points)]
    worst = {k:max(row['pairs'][k] for row in rows) for k in pairs}
    upright = all(min(p['minima'].values())>0 for row in rows for p in row['prints'].values())
    knee_margin = min(min(row['above_knee_mm'].values()) for row in rows)
    overlap_min = min(row['waist_overlap_mm'][0] for row in rows)
    comparisons = [r['chromium'] for r in rows if r['chromium'] is not None]
    browser_max = max((max(*r['blender_m'],*r['decoded_m']) for r in comparisons),default=None)
    return dict(blender=bpy.app.version_string, glb_sha256=model_sha,
                surface_order=[o.name for o in meshes], max_error_m=maximum, loop_error_m=closure,
                chromium_frames=len(comparisons),chromium_max_error_m=browser_max,
                native='PASS' if max(maximum,*closure,browser_max or 0)<1e-5 else 'FAIL', max_pairs=worst,
                depth_witnesses=depth, tilted_witnesses=tilted, socket_witnesses=sockets, min_above_knee_mm=knee_margin,
                min_waist_overlap_mm=overlap_min,hem_band_samples=len(band_points),
                panel_orientation='PASS' if upright else 'PARTIAL',
                fit='PARTIAL' if not upright or any(worst.values()) or min(knee_margin,overlap_min)<=0 or not all(r['covered'] for r in depth+tilted+sockets)
                    else f'No sampled BVH overlap and all {len(depth+tilted+sockets)} depth witnesses covered',
                scope='Unmasked evaluated triangle pairs. Self counts exclude shared bind vertices. '
                      'No continuous, containment or coplanar guarantee. Unsigned vertex-to-body distances '
                      'in mm at min, p05, median, p95 and max. Rim drift measures clearance change only. '
                      'Hem band samples vertices and triangle centres. Waist overlap is vertical at fixed standing pairs.',
                samples=rows, human_review='pending',public_ready=False)


if __name__=='__main__':
    model, report, intervals, *extra = sys.argv[sys.argv.index('--')+1:]
    if len(extra)>1:
        raise ValueError('Expected model, report, intervals and optionally a Studio --loop folder')
    if int(intervals)<4:
        raise ValueError('Include at least five poses')
    result = measure(Path(model),int(intervals),Path(extra[0]) if extra else None)
    with Path(report).open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    print({k:v for k,v in result.items() if k!='samples'})
    if result['native']!='PASS':
        raise ValueError('Blender parity failed')
    if result['fit']=='PARTIAL':
        sys.exit(2)
