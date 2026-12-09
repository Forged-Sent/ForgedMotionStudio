"""Measure the counterbalance skin at 120 Hz and at bracketed parent hinge flattenings."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from squat_pelvis_audit import (PARENT, PARENT_SHA, check_skin, prepare_shape, quality_summary,
                                sha, shape)
from hand_capabilities_validate import posed_vertices, trs


def unit(vectors):
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if np.any(lengths <= 1e-15):
        raise ValueError('Degenerate normal or hinge edge')
    return vectors/lengths


def signed_angles(points, triangles, hinges, edges):
    """Orient each normal cross product using a consistently ordered welded edge."""
    a,b,c = points[triangles].transpose(1,0,2)
    normals = unit(np.cross(b-a,c-a))
    u,v = normals[hinges[:,0]],normals[hinges[:,1]]
    edge = unit(points[edges[:,1]]-points[edges[:,0]])
    sine = np.einsum('ni,ni->n', np.cross(u,v), edge)
    return np.degrees(np.arctan2(sine,(u*v).sum(axis=1)))


def skinned_normal_angles(data, world, points, faces):
    attrs = data['attributes']
    operators = np.asarray([world[n] for n in data['joints']]) @ data['ibm']
    vertex_normals = np.einsum('ns,nsij,nj->ni',attrs['WEIGHTS_0'],
                               operators[attrs['JOINTS_0']][:,:,:3,:3],attrs['NORMAL'])
    a,b,c = points[faces].transpose(1,0,2)
    geometric = unit(np.cross(b-a,c-a))
    average = unit(vertex_normals[faces].mean(axis=1))
    return np.degrees(np.arccos(np.clip((geometric*average).sum(axis=1),-1,1)))


def local_skin(data, ids):
    return {**data, 'attributes':{name:values[ids] for name,values in data['attributes'].items()}}


class HingeAtTime:
    """Evaluate two specific skinned faces using only the contributing bones and ancestors."""

    def __init__(self, parent, trial, clip, faces, edge):
        ids, self.faces = np.unique(faces, return_inverse=True)
        self.faces = self.faces.reshape(2,3)
        self.edge = np.searchsorted(ids,edge)[None,:]
        self.hinge = np.array([[0,1]])
        self.clip = clip
        slot_arrays = [data['attributes']['JOINTS_0'][ids] for data in (parent,trial)]
        used = np.unique(np.concatenate(slot_arrays))
        self.joints = np.asarray(parent['joints'])[used]
        self.bind = parent['ibm'][used]
        self.slots = [np.searchsorted(used,slots) for slots in slot_arrays]
        self.weights = [data['attributes']['WEIGHTS_0'][ids] for data in (parent,trial)]
        self.rest = np.c_[parent['attributes']['POSITION'][ids],np.ones(len(ids))]
        # Clip.world also forms parent @ local. A hinge often uses fewer than
        # ten nodes, while evaluating the full MPFB rig costs 166 local samples.
        closure = set()
        def include(i):
            if i not in closure:
                if i in clip.parent:
                    include(clip.parent[i])
                self.order.append(i)
                closure.add(i)
        self.order = []
        for node in self.joints:
            include(node)

    def operators(self, t):
        world = {}
        for i in self.order:
            m = np.asarray(trs(*self.clip.local(i,t)))
            world[i] = world[self.clip.parent[i]] @ m if i in self.clip.parent else m
        return np.asarray([world[i] for i in self.joints]) @ self.bind

    def angle(self, operators, case):
        points = np.einsum('ns,nsij,nj->ni',self.weights[case],operators[self.slots[case]][:,:,:3,:],self.rest)
        return float(signed_angles(points,self.faces,self.hinge,self.edge)[0])


def parent_crossings(parent, trial, clip, triangles, hinges, edge, times, signed):
    # A change of sign at pi denotes opposite normals, not a flat hinge.
    mask = ((signed[:-1]*signed[1:] < 0) & (np.abs(signed[:-1]) < 90)
            & (np.abs(signed[1:]) < 90))
    events = []
    for k in np.flatnonzero(mask.any(axis=0)):
        probe = HingeAtTime(parent,trial,clip,triangles[hinges[k]],edge[k])
        for i in np.flatnonzero(mask[:,k]):
            lo,hi = times[i:i+2]
            def angle_at(t):
                return probe.angle(probe.operators(t),0)
            # Verify the restricted hierarchy against both full decoded poses
            # before trusting a root inside the bracket.
            np.testing.assert_allclose([angle_at(lo),angle_at(hi)],signed[i:i+2,k],atol=1e-6,rtol=0)
            root = brentq(angle_at,lo,hi,xtol=1e-12)
            operators = probe.operators(root)
            before,after = [abs(probe.angle(operators,j)) for j in (0,1)]
            if before > 1e-4:
                raise ValueError(f'Unresolved parent flattening at {root}, hinge {hinges[k]}')
            events.append(dict(seconds=root,bracket_s=[lo,hi],faces=hinges[k].tolist(),
                               parent_deg=before,candidate_deg=after,added_deg=after-before))
    return events


def measure(candidate, expected, destination):
    if destination.exists() or sha(PARENT) != PARENT_SHA or sha(candidate) != expected:
        raise ValueError('Expected fresh evidence and the exact parent and candidate GLB fingerprints')
    tool_hash = sha(__file__)
    data, other, clip, half_keys, first, weld, changed = check_skin(PARENT,candidate)
    edges, lengths, faces, areas, hinges = prepare_shape(data,first,weld,changed)
    tri = data['tri']
    ids = np.unique(np.r_[edges.ravel(),tri[faces].ravel(),tri[hinges].ravel()])
    lookup = np.full(len(weld),-1)
    lookup[ids] = np.arange(len(ids))
    triangles = lookup[tri]
    neighborhood = (lookup[edges],lengths,faces,areas,hinges)
    first_face,second_face = weld[tri[hinges[:,0]]],weld[tri[hinges[:,1]]]
    common = (first_face[:,:,None]==second_face[:,None,:]).any(axis=2)
    if (common.sum(axis=1)!=2).any():
        raise ValueError('Expected two shared welded corners at every hinge')
    hinge_edges = triangles[hinges[:,0]][common].reshape(-1,2)
    hinge_face_ids, hinge_rows = np.unique(hinges,return_inverse=True)
    hinge_rows = hinge_rows.reshape(-1,2)
    parent,trial = local_skin(data,ids),local_skin(other,ids)
    times = np.sort(np.r_[half_keys,(half_keys[:-1]+half_keys[1:])/2])
    if len(times) != 365 or not np.all(np.diff(times)>0):
        raise ValueError('Expected 365 distinct poses for the pinned 91-key clip')
    rows, signed = [], []
    for i,t in enumerate(times):
        world = clip.world(t)
        points = [posed_vertices(d,world) for d in (parent,trial)]
        geometry = [shape(p,triangles,neighborhood) for p in points]
        metrics = quality_summary(*geometry,(edges,lengths,faces,areas,hinges))
        p_angles = signed_angles(points[0],triangles[hinge_face_ids],hinge_rows,hinge_edges)
        np.testing.assert_allclose(abs(p_angles),geometry[0][2],rtol=0,atol=1e-6)
        signed.append(p_angles)
        sa,sb = [skinned_normal_angles(d,world,p,triangles[faces]) for d,p in zip((parent,trial),points)]
        metrics['geometric_vs_skinned_normal_deg'] = dict(parent_reversed=int((sa>90).sum()),
            candidate_reversed=int((sb>90).sum()),incoming=int(((sa<=90)&(sb>90)).sum()),
            parent_p95=float(np.percentile(sa,95)),candidate_p95=float(np.percentile(sb,95)))
        rows.append(dict(i=i,time_s=t,interleaved_quarter=bool(i%2),metrics=metrics))
    events = parent_crossings(parent,trial,clip,triangles,hinges,hinge_edges,times,np.asarray(signed))
    peak = {label:max(r['metrics'][label]['incoming'] for r in rows)
            for label in ('edge_under_half','edge_over_double','area_under_tenth')}
    peak['sampled_hinges_over_10'] = max(r['metrics']['dihedral_change_deg']['over_10'] for r in rows)
    breaches = sum(e['added_deg']>10 for e in events)
    passed = not (any(peak.values()) or breaches)
    if sha(PARENT)!=PARENT_SHA or sha(candidate)!=expected or sha(__file__)!=tool_hash:
        raise ValueError('GLB or measurement source changed during the audit')
    report = dict(status='NO_NEW_SHAPE_FAILURES' if passed else 'SHAPE_LIMIT_EXCEEDED',
        parent_sha256=PARENT_SHA,candidate_sha256=expected,tool_sha256=tool_hash,
        samples=len(rows),quarter_samples=len(times)-len(half_keys),eligible_edges=len(edges),
        eligible_triangles=len(faces),hinges=len(hinges),peak_new=peak,root_events=len(events),
        root_witnesses_over_10=breaches,max_root_added_deg=max((e['added_deg'] for e in events),default=None),
        limits='All faces incident to changed skin rows and their welded shared-edge collar. Ordinary edges >=0.5 mm checked at 0.5x and 2x bind length. Faces above 1e-12 m² checked at 0.1x bind area. Hinge limit 10 degrees above the phase-matched parent. Root search covers acute parent dihedral sign changes bracketed at 120 Hz. It does not prove continuous bounds, unbracketed double crossings, tangent roots, or fully coplanar and contained contacts. Skinned-normal disagreement is descriptive.',
        measurements=rows,parent_flattenings=events)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('x',encoding='utf-8') as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print(report['status'],len(events),'bracketed roots,',breaches,'root witnesses over 10 degrees,',peak)
    return 0 if passed else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('expected_sha256')
    parser.add_argument('fresh_report',type=Path)
    args = parser.parse_args()
    raise SystemExit(measure(args.candidate,args.expected_sha256,args.fresh_report))
