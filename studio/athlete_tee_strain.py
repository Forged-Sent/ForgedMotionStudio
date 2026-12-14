"""Compare triangle deformation on two matching, welded Studio shirt captures."""
import argparse
import json
from pathlib import Path

import numpy as np

from athlete_tee_check import CONTROL, CONTROL_SHA, capture


def geometry(points, faces):
    """Return edge columns, double area and shortest altitude, all in metres or m²."""
    a,b,c = points[faces].transpose(1,0,2)
    u,v = b-a,c-a
    area = np.linalg.norm(np.cross(u,v),axis=1)
    if not np.all(np.isfinite(area) & (area>0)):
        raise ValueError('Invalid tee triangle')
    longest = np.maximum.reduce([np.linalg.norm(x,axis=1) for x in (u,v,c-b)])
    return np.stack((u,v),axis=-1), area, area/longest


def compare_poses(before, after, faces):
    """Use the standing triangle's material coordinates, including the bias directions."""
    if before.shape!=after.shape or len(before)==0 or not len(faces):
        raise ValueError('Expected matching tee samples')
    # As in athlete_shorts_check.panel_strain, QR defines two orthogonal
    # standing directions. Preserve both references when the first key changes.
    reference = [np.linalg.inv(np.linalg.qr(geometry(q[0],faces)[0])[1]) for q in (before,after)]
    scales = {name:[] for name in ('control','candidate','candidate_vs_control')}
    worst = None
    for frame,(old,new) in enumerate(zip(before,after,strict=True)):
        initial,area0,h0 = geometry(old,faces)
        current,area1,h1 = geometry(new,faces)
        for name,basis,inv in (('control',initial,reference[0]),
                               ('candidate',current,reference[1]),
                               ('candidate_vs_control',current,reference[0])):
            values = np.linalg.svd(basis@inv,compute_uv=False)
            if not np.all(np.isfinite(values) & (values>0)):
                raise ValueError('Invalid tee deformation gradient')
            scales[name].append(values)
        # Comparing only to each shirt's own standing shape can conceal a
        # damaged first key. Compare like-for-like altitudes in every pose.
        ratio = h1/h0
        face = int(ratio.argmin())
        if worst is None or ratio[face]<worst['ratio']:
            worst = dict(face=face, frame=frame, ratio=float(ratio[face]),
                         control_mm=float(1000*h0[face]), candidate_mm=float(1000*h1[face]),
                         control_area_mm2=float(5e5*area0[face]), candidate_area_mm2=float(5e5*area1[face]),
                         weld=faces[face].tolist(), control_xyz_mm=(old[faces[face]]*1000).tolist(),
                         candidate_xyz_mm=(new[faces[face]]*1000).tolist())
    summary = dict(frames=len(before), faces=len(faces), worst_relative_altitude=worst)
    low,high = {},{}
    for name,rows in scales.items():
        values = np.asarray(rows)
        low[name] = values[:,:,1].min(0)<.5
        high[name] = values[:,:,0].max(0)>2
        stats = dict(below_half=int(low[name].sum()), over_two=int(high[name].sum()),
                     new_below_half=int((low[name] & ~low['control']).sum()),
                     new_over_two=int((high[name] & ~high['control']).sum()))
        for key,k in (('minimum',values.argmin()),('maximum',values.argmax())):
            t,f,axis = map(int,np.unravel_index(k,values.shape))
            stats[key] = dict(frame=t,face=f,scale=float(values[t,f,axis]))
        f = worst['face']
        stats['at_worst_altitude'] = values[worst['frame'],f].tolist()
        summary[name] = stats
    return summary


def compare(control_folder, model, folder):
    pin,rest,faces,skin,controls,before = capture(CONTROL,control_folder)
    digest,base,tri,attrs,retained,after = capture(model,folder)
    if (pin!=CONTROL_SHA or not np.array_equal(rest,base) or not np.array_equal(faces,tri)
            or any(not np.array_equal(x,y) for x,y in zip(skin,attrs,strict=True)) or controls!=retained):
        raise ValueError('Changed cut, skin, body, shorts or eyes')
    result = compare_poses(before,after,faces[:13910])
    result.update(control_sha256=pin, model=digest, human_review='pending', public_ready=False,
                  scope='Outer shell only. Principal scales use the first key of each shirt '
                        'and fixed control standing. Relative altitude compares the same face '
                        'at the same frame. Unsigned magnitudes cannot certify winding or contact.')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('control_folder','model','folder','report'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    result = compare(args.control_folder,args.model,args.folder)
    with args.report.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print(result)
