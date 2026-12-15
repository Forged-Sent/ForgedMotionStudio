"""Compare two skinned shorts cuts at the same 97 Studio playback instants."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from athlete_frame_check import frames
from athlete_graphite import LANE, PARENT_SHA
from heatsy_gltf import accessor, load


CONTROL = LANE/'apparel-v13/apparel.glb'
CONTROL_SHA = 'a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7'
SETTLED = LANE/'apparel-v14/apparel.glb'
SETTLED_SHA = '4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6'
RELIEVED = LANE/'apparel-v15/apparel.glb'
RELIEVED_SHA = 'e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd'


def readback(model, folder):
    """Weld after verifying every indexed row, including the split normal fans."""
    digest = sha256(model.read_bytes()).hexdigest()
    doc, blob = load(model)
    part, = doc['meshes'][2]['primitives']
    attrs = {k:accessor(doc,blob,v) for k,v in part['attributes'].items()}
    tri = accessor(doc,blob,part['indices']).reshape(-1,3)
    _, first, indices = np.unique(attrs['POSITION'],axis=0,return_index=True,return_inverse=True)
    indices = indices.ravel()
    rows = frames(folder,digest,PARENT_SHA,4)
    points, controls = [], []
    for row in rows.values():
        hashes = []
        for i, entry in enumerate(row['files']):
            name = f"surface-{row['frame']}-{i}.f32"
            data = (folder/name).read_bytes()
            if (name!=entry['file'] or len(data)!=12*entry['vertices']
                    or sha256(data).hexdigest()!=entry['hash']):
                raise ValueError('Changed Studio readback')
            if i != 2:
                hashes.append(entry['hash'])
                continue
            xyz = np.frombuffer(data,'<f4').reshape(-1,3)
            if not np.isfinite(xyz).all() or not np.array_equal(xyz,xyz[first][indices]):
                raise ValueError('Non-finite or separated shorts seam')
            points.append(xyz[first].astype(float)*1000)
        controls.append(hashes)
    corners = {k:attrs[k][tri] for k in ('POSITION','TEXCOORD_0','JOINTS_0','WEIGHTS_0','COLOR_0')}
    return digest, indices[tri], corners, np.array(points), controls


def strain(points, edges, faces, witness):
    lengths = np.linalg.norm(points[:,edges[:,0]]-points[:,edges[:,1]],axis=2)
    if not np.all(np.isfinite(lengths) & (lengths>0)):
        raise ValueError('Invalid edge length')
    ratios = lengths/lengths[0]
    t, k = np.unravel_index(ratios.argmax(),ratios.shape)
    ids = np.flatnonzero(np.isin(faces,edges[k]).sum(axis=1)==2)
    ring = np.isin(edges,witness).any(axis=1)
    index, = np.flatnonzero((edges==witness).all(axis=1))
    report = dict(peak=float(ratios[t,k]),peak_frame=int(t),peak_faces=ids.tolist(),
                  peak_weld=edges[k].tolist(),peak_length_mm=float(lengths[t,k]),
                  minimum=float(ratios.min()),over_1_8=int((ratios.max(axis=0)>1.8).sum()),
                  over_1_9=int((ratios.max(axis=0)>1.9).sum()),
                  below_half=int((ratios.min(axis=0)<.5).sum()),
                  witness_length_mm=lengths[:,index].tolist(),
                  witness_ring_median=np.median(ratios[:,ring],axis=1).tolist())
    return report, ratios


def panel_strain(points, faces):
    """Measure stretch in any material direction, including between mesh edges."""
    a,b,c = points[:,faces].transpose(2,0,1,3)
    basis = np.stack((b-a,c-a),axis=-1)
    area = np.linalg.norm(np.cross(b-a,c-a),axis=-1)
    if not np.all(np.isfinite(area) & (area>0)):
        raise ValueError('Invalid cuff triangle')
    rest = np.linalg.qr(basis[0])[1]
    lengths = np.linalg.svd(basis @ np.linalg.inv(rest),compute_uv=False)
    return dict(minimum_stretch=lengths[:,:,1].min(axis=1).tolist(),
                maximum_stretch=lengths[:,:,0].max(axis=1).tolist(),
                minimum_area_ratio=(area/area[0]).min(axis=1).tolist(),
                faces_below_half=int((lengths[:,:,1].min(axis=0)<.5).sum()))


def cuff_comparison(faces, edges, ratios, poses):
    """Compare v14 and the candidate against the same v13 edge identities."""
    original, previous, current = [r.min(axis=0) for r in ratios]
    def changes(mask):
        rows = []
        for k in np.flatnonzero(mask):
            ids = np.flatnonzero(np.isin(faces,edges[k]).sum(axis=1)==2)
            rows.append(dict(faces=ids.tolist(),weld=edges[k].tolist(),
                             minimum=[float(r[:,k].min()) for r in ratios],
                             below_half=[int(np.count_nonzero(r[:,k]<.5)) for r in ratios]))
        return rows

    # Fix the selection once on the outer panel at standing, in mm.
    shell = faces[:6557]
    centers = poses[0][0,shell].mean(axis=1)
    front = shell[(centers[:,1]<815)&(centers[:,2]>10)]
    seam = faces[6557:].reshape(15,2,168,3)[0,0,:,:2]
    def metrics(points, minimum):
        perimeter = {}
        for sign, side in ((1,'left'),(-1,'right')):
            leg = seam[sign*points[0,seam[:,0],0]>0]
            if len(leg)!=84 or set(leg[:,0])!=set(leg[:,1]):
                raise ValueError('Invalid outer cuff')
            a,b = leg.T
            perimeter[side] = np.linalg.norm(points[:,a]-points[:,b],axis=2).sum(axis=1).tolist()
        return dict(panel=panel_strain(points,front),perimeter_mm=perimeter,
                    minimum_edge=float(minimum.min()),below_half=int((minimum<.5).sum()))

    return dict(control=SETTLED_SHA,front_faces=len(front),
                previous=metrics(poses[1],previous),current=metrics(poses[2],current),
                prior_regressions=changes((original>=.5)&(previous<.5)),
                new_vs_previous=changes((previous>=.5)&(current<.5)),
                recovered_vs_previous=int(((previous<.5)&(current>=.5)).sum()),
                scope='Change rows in order v13, v14, candidate. Face stretches use the standing '
                      'outer panel below 815 mm and forward of 10 mm. Perimeter follows the sewn lip.')


def outline_step(points, edges, width):
    """Signed vertical change on the upper outline in the depth side camera."""
    # Reproduce the original front-thigh witness window in athlete_fit_views.
    # Search ALL projected triangle edges, independent of material or shadows.
    offset = points - [1020.,530.,-80.]  # mm
    if not np.isfinite(offset).all() or np.any(offset[:,0]>=0):
        raise ValueError('Invalid side camera depth')
    focal = .5*width/np.tan(np.deg2rad(17.5))
    uv = .5*width + focal*offset[:,[2,1]]/offset[:,0,None]
    a,b = uv[edges].transpose(1,0,2)
    left,right = np.minimum(a[:,0],b[:,0]),np.maximum(a[:,0],b[:,0])
    top = []
    for i in range(round(.18*width), round(.35*width)):
        col = i+.5
        hits = (left<=col)&(col<right)
        if not hits.any():
            raise ValueError('Incomplete depth silhouette')
        d = b[hits]-a[hits]
        top.append(float(np.min(a[hits,1]+d[:,1]*(col-a[hits,0])/d[:,0])))
    return max(y-x for i,x in enumerate(top) for y in top[i+1:i+1+int(.04*width)])


def profile_comparison(faces, edges, before, after, previous, current):
    """Track both sewn openings through travel and compare against v15."""
    lip = faces[6557:].reshape(15,2,168,3)[0,0,:,1]
    front, rear = lip[before[0,lip,2]>75], lip[before[0,lip,2]<0]
    delta = np.linalg.norm(after-before,axis=2)
    if not len(front) or not len(rear) or not np.isfinite(delta).all() or np.any(delta[:,rear]):
        raise ValueError('Invalid or changed rear cuff reference')
    prior, now = previous.min(axis=0), current.min(axis=0)
    def transitions(mask):
        return [dict(weld=edges[k].tolist(),
                     faces=np.flatnonzero(np.isin(faces,edges[k]).sum(axis=1)==2).tolist(),
                     minimum=[float(prior[k]),float(now[k])],
                     frames_below_half=[np.flatnonzero(r[:,k]<.5).tolist() for r in (previous,current)])
                for k in np.flatnonzero(mask)]
    return dict(control=RELIEVED_SHA,front_vertices=len(front),rear_vertices=len(rear),
                front_max_mm=delta[:,front].max(axis=1).tolist(),
                rear_max_mm=delta[:,rear].max(axis=1).tolist(),
                prior_below_half=int((prior<.5).sum()),recovered=transitions((prior<.5)&(now>=.5)),
                new_below_half=transitions((prior>=.5)&(now<.5)),
                step_px={str(w):[outline_step(p[48],edges,w) for p in (before,after)] for w in (960,320)},
                scope='V15 then candidate. Cuff stitches selected by standing z > 75 or < 0 mm. '
                      'Largest signed drop toward hip at 2 s over at most 4% width in columns '
                      '18–35% of the shorts side camera. A nonpositive maximum means no dip in that window.')


def compare(control_folder, model, folder, settled_folder=None, relieved_folder=None):
    old, faces, reference, before, original = readback(CONTROL,control_folder)
    sha, current, attrs, after, retained = readback(model,folder)
    if (old!=CONTROL_SHA or len(faces)!=11597 or not np.array_equal(faces,current)
            or any(not np.array_equal(v,attrs[k]) for k,v in reference.items())
            or not np.array_equal(before[0],after[0]) or original!=retained):
        raise ValueError('Expected the same neutral cut, standing pose, skin, UVs, body, tee and eyes')
    edges = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    edges = np.unique(np.sort(edges,axis=1),axis=0)
    witness = np.intersect1d(faces[5208],faces[5211])
    previous, left = strain(before,edges,faces,witness)
    revised, right = strain(after,edges,faces,witness)
    # Both thighs have 84 stitches, 8 turned rows and 7 body-supported
    # rows. Follow the same stitch from the outer lip to the end of the
    # roll using the first triangle of each quad, independent of UV splits.
    strips = faces[6557:].reshape(15,2,168,3)
    if not np.array_equal(strips[:-1,0,:,2],strips[1:,0,:,1]):
        raise ValueError('Changed sewn cuff correspondence')
    lip, inner = strips[0,0,:,1], strips[7,0,:,2]
    guard = np.unique(strips[7:,0,:,2])
    if not np.array_equal(before[:,guard],after[:,guard]):
        raise ValueError('Moved the inner return')
    def span(points):
        lengths = np.linalg.norm(points[:,lip]-points[:,inner],axis=2)
        # Fix the anterior stitches using standing geometry on both legs.
        return np.median(lengths[:,before[0,lip,2]>75],axis=1).tolist()
    previous['front_span_mm'], revised['front_span_mm'] = span(before), span(after)
    dots = []
    for p, q in zip(before,after,strict=True):
        def normals(xyz):
            a,b,c = xyz[faces].transpose(1,0,2)
            n = np.cross(b-a,c-a)
            return n/np.linalg.norm(n,axis=1)[:,None]
        dots.append(np.sum(normals(p)*normals(q),axis=1))
    if not np.all(np.asarray(dots)>0):
        raise ValueError('Reversed or collapsed shorts face')
    delta = np.linalg.norm(after-before,axis=2)
    report = dict(model=sha,control=old,frames=len(before),edges=len(edges),prior=previous,current=revised,
                new_over_1_8=int(((right.max(0)>1.8)&(left.max(0)<=1.8)).sum()),
                new_below_half=int(((right.min(0)<.5)&(left.min(0)>=.5)).sum()),
                unchanged_inner_rows=len(guard),max_displacement_mm=float(delta.max()),
                minimum_face_dot=float(np.min(dots)),unchanged_controls=3*len(retained),
                witness_faces=[5208,5211],witness_weld=witness.tolist(),
                scope='Each edge relative to its own standing length. Counts are distinct edges. '
                      'Span is the straight chord from lip to inner roll, not skin clearance. '
                      'Face dots compare corresponding poses. No continuous guarantee.')
    if settled_folder is not None:
        pin, triangles, cut, settled, controls = readback(SETTLED,settled_folder)
        if (pin!=SETTLED_SHA or not np.array_equal(faces,triangles) or controls!=original
                or any(not np.array_equal(v,cut[k]) for k,v in reference.items())
                or not np.array_equal(before[0],settled[0])
                or not np.array_equal(before[:,guard],settled[:,guard])):
            raise ValueError('Changed v14 control')
        _, middle = strain(settled,edges,faces,witness)
        report['cuffs'] = cuff_comparison(faces,edges,(left,middle,right),(before,settled,after))
    if relieved_folder is not None:
        pin, triangles, cut, relieved, controls = readback(RELIEVED,relieved_folder)
        if (pin!=RELIEVED_SHA or not np.array_equal(faces,triangles) or controls!=original
                or any(not np.array_equal(v,cut[k]) for k,v in reference.items())
                or not np.array_equal(before[0],relieved[0])
                or not np.array_equal(before[:,guard],relieved[:,guard])):
            raise ValueError('Changed v15 control')
        _, ratios = strain(relieved,edges,faces,witness)
        report['profile'] = profile_comparison(faces,edges,relieved,after,ratios,right)
    return report


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('control_folder','model','folder','report'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--settled-folder',type=Path,help='Also compare with the fixed v14 capture')
    parser.add_argument('--relieved-folder',type=Path,help='Also compare with the fixed v15 capture')
    args = parser.parse_args()
    result = compare(args.control_folder,args.model,args.folder,args.settled_folder,args.relieved_folder)
    with args.report.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print({k:v for k,v in result.items() if k not in ('prior','current','cuffs','profile')})
    for key in ('prior','current'):
        print(key,{k:v for k,v in result[key].items() if not isinstance(v,list)})
