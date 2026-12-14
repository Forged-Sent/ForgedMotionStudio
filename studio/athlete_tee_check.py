"""Compare actual tee hinges across UV splits and sharp normal fans."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from athlete_frame_check import frames
from athlete_graphite import LANE, PARENT_SHA
from heatsy_gltf import accessor, load


CONTROL = LANE/'apparel-v16/apparel.glb'
CONTROL_SHA = 'ee38a48ad3036c3cd7331f117fb259f7f8d740a4b3a588418716ddd9f6610fbb'


def hinges(faces):
    """Pair the faces of each interior edge, excluding the open trim boundaries."""
    edges = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    _, labels, counts = np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    order = labels.ravel().argsort()
    shared = np.flatnonzero(np.diff(labels.ravel()[order])==0)
    a,b = order[shared],order[shared+1]
    if counts.max()>2 or not np.array_equal(edges[a],edges[b,::-1]):
        raise ValueError('Invalid tee edge winding or incidence')
    return a%len(faces), b%len(faces), edges[a]


def bend(points, faces, left, right):
    """Unsigned dihedral angle in degrees. Zero is flat, 180 is folded back."""
    a,b,c = points[faces].transpose(1,0,2)
    normal = np.cross(b-a,c-a)
    area = np.linalg.norm(normal,axis=1)
    if not np.all(np.isfinite(area) & (area>0)):
        raise ValueError('Collapsed or invalid tee triangle')
    normal /= area[:,None]
    dot = np.sum(normal[left]*normal[right],axis=1)
    return np.rad2deg(np.arccos(np.clip(dot,-1,1)))


def capture(model, folder):
    digest = sha256(model.read_bytes()).hexdigest()
    doc,blob = load(model)
    part, = doc['meshes'][1]['primitives']
    if doc['meshes'][1]['name']!='Training tee':
        raise ValueError('Expected training tee')
    attr = {k:accessor(doc,blob,v) for k,v in part['attributes'].items()}
    rest,first,weld = np.unique(attr['POSITION'],axis=0,return_index=True,return_inverse=True)
    weld = weld.ravel()
    tri = accessor(doc,blob,part['indices']).reshape(-1,3)
    if len(rest)!=10815 or len(tri)!=21118:
        raise ValueError('Expected the measured tee cut')
    poses, controls = [], []
    for row in frames(folder,digest,PARENT_SHA,4).values():
        hashes = []
        for i,entry in enumerate(row['files']):
            name = f"surface-{row['frame']}-{i}.f32"
            data = (folder/name).read_bytes()
            if (name!=entry['file'] or len(data)!=12*entry['vertices']
                    or sha256(data).hexdigest()!=entry['hash']):
                raise ValueError('Changed tee comparison buffer')
            if i!=1:
                hashes.append(entry['hash'])
                continue
            points = np.frombuffer(data,'<f4').reshape(-1,3)
            if not np.isfinite(points).all() or not np.array_equal(points,points[first][weld]):
                raise ValueError('Invalid or separated tee seam')
            poses.append(points[first].astype(float))
        controls.append(hashes)
    if not np.array_equal(poses[0],poses[-1]):
        raise ValueError('Tee did not close')
    skin = [attr[key][tri] for key in ('JOINTS_0','WEIGHTS_0','COLOR_0')]
    return digest, rest, weld[tri], skin, controls, np.array(poses)


def stretch(poses, faces, standing):
    """Compare every welded edge to the same standing cut, including the trim."""
    edges = np.unique(np.sort(np.vstack([faces[:,[j,(j+1)%3]] for j in range(3)]),axis=1),axis=0)
    a,b = edges.T
    rest = np.linalg.norm(standing[b]-standing[a],axis=1)
    lengths = np.array([np.linalg.norm(q[b]-q[a],axis=1) for q in poses])
    if not all(np.all(np.isfinite(x) & (x>0)) for x in (rest,lengths)):
        raise ValueError('Collapsed or invalid tee edge')
    ratios = lengths/rest
    t,k = np.unravel_index(ratios.argmax(),ratios.shape)
    pair = np.flatnonzero(np.isin(faces,edges[k]).sum(axis=1)==2)
    return dict(edges=len(rest), peak=float(ratios[t,k]), frame=int(t),
                edge=edges[k].tolist(), faces=pair.tolist(),
                standing_mm=float(rest[k]*1000), peak_mm=float(lengths[t,k]*1000),
                minimum=float(ratios.min()), below_half=int((ratios.min(0)<.5).sum()),
                over_1_8=int((ratios.max(0)>1.8).sum()))


def compare(control_folder, model, folder):
    pin,rest,faces,skin,controls,before = capture(CONTROL,control_folder)
    digest,ref,tri,attrs,retained,after = capture(model,folder)
    if (pin!=CONTROL_SHA or not np.array_equal(rest,ref) or not np.array_equal(faces,tri)
            or any(not np.array_equal(x,y) for x,y in zip(skin,attrs,strict=True)) or controls!=retained):
        raise ValueError('Expected matching neutral cut, tee skin, trim colour, body, shorts and eyes')
    # The remaining faces are the intentionally rolled bindings. A sharp
    # edge there is not comparable to a buckle across the main fabric.
    shell = faces[:13910]
    left,right,edges = hinges(shell)
    x,y,z = rest[edges].mean(axis=1).T
    regions = {
        'upper_neck': (abs(x)<.135)&(y>1.416),
        'front': (abs(x)<.165)&(y>1.175)&(y<=1.416)&(z>.070),
        'shoulders': (abs(x)>=.135)&(abs(x)<.225)&(y>1.36),
        'sleeves': (abs(x)>=.225),
        'underarm': (abs(x)>=.165)&(abs(x)<.225)&(y>1.2)&(y<=1.36),
    }
    pair, = np.flatnonzero((np.minimum(left,right)==943)&(np.maximum(left,right)==944))

    def measure(poses):
        angles = np.array([bend(q,shell,left,right) for q in poses])
        summary = {}
        for name,mask in regions.items():
            indices = np.flatnonzero(mask)
            sample = angles[:,indices]
            t,j = np.unravel_index(sample.argmax(),sample.shape)
            k = indices[j]
            summary[name] = dict(hinges=len(indices),peak_deg=float(sample[t,j]),frame=int(t),
                                 faces=sorted([int(left[k]),int(right[k])]),
                                 over_15=int((sample.max(0)>15).sum()),
                                 over_90=int((sample.max(0)>90).sum()))
        return dict(regions=summary,witness_deg=angles[:,pair].tolist())

    return dict(model=digest,control=pin,frames=len(after),matching_buffers=3*len(controls),
                outer_faces=len(shell),neutral_witness_deg=float(bend(rest.astype(float),shell,left,right)[pair]),
                max_shift_mm=float(np.linalg.norm(after-before,axis=2).max()*1000),
                stretch=dict(control=stretch(before,faces,before[0]),
                             candidate=stretch(after,faces,after[0]),
                             candidate_vs_control=stretch(after,faces,before[0])),
                witness_faces=[943,944],previous=measure(before),current=measure(after),
                scope='Interior edges of the outer cut only. Regions use neutral edge midpoints in metres. '
                      'Counts are distinct hinges over the 97 Studio poses. A large angle is diagnostic, '
                      'not evidence of a crossing. Bind angles use local POSITION. '
                      'Stretch includes the trim. Compare to frame zero of each shirt '
                      'and to the fixed control, so changing the standing cut cannot hide strain.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('control_folder','model','folder','report'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    result = compare(args.control_folder,args.model,args.folder)
    with args.report.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    for name in ('previous','current'):
        print(name,result[name]['regions'])
