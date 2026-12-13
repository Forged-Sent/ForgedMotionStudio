"""Immutable neutral MPFB presentation with separate head-skinned eye inserts."""
import argparse
import json
from pathlib import Path

import numpy as np

import athlete_graphite as gray
from animation_recipe import ROOT, fingerprint, verify_file
from hand_lab_export import add, normals
from heatsy_gltf import accessor, load, save


# These two exports have the same head, bind transform and animation. Keep
# every byte of the chosen parent BIN, including both original colour maps.
BASES = {
    'graphite-v3': ('graphite-v1', 'graphite.glb',
                    'f32405d1fdfcfea2a80015f0e34ba4b38667914a4bd1e1953edc792116cdd52d',
                    '056aa682882f69198748e9ea35f7b4c05b1c850fe10956b1ced14d2c10bdda92'),
    'apparel-v9': ('apparel-v7', 'apparel.glb',
                   '25b764d62b5e092edc6ae1e53b993cb68c528cc3dd7b40269da01a4cf5738f5d',
                   'f5b433b1b067903fb8138ff1d3331921ddf3d9651508eb780737107c50f9e11c'),
}
NAME = 'Graphite eyes'
EXPORTS = {
    'graphite-v3': 'd8adfbb7fb20b83e89972f16fd7c912e46495fed9c62b8d617992476bde42acc',
    'apparel-v9': '513853ab9bbc27ccc815256af68b955e915d4ba1e804e5a6745629ea8848a56d',
}


def corner(doc, binary):
    """Trace just the outer canthus of the pinned, unmodified eye opening."""
    primitive, = doc['meshes'][0]['primitives']
    p = accessor(doc,binary,primitive['attributes']['POSITION'])
    tri = accessor(doc,binary,primitive['indices']).reshape(-1,3)
    # Walk the original free edges after welding split UVs. Landmarks on
    # the athlete's left are mirrored in bind space with the rest of the insert.
    _, first, ids = np.unique(p,axis=0,return_index=True,return_inverse=True)
    faces = ids.ravel()[tri]
    edges = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    _, rev, counts = np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    follow = dict(first[edges[counts[rev.ravel()]==1]])
    seam = [18278]
    for _ in range(35):
        seam.append(follow[seam[-1]])
    if seam[-1]!=51977:
        raise ValueError('Changed eye boundary')
    rim = p[seam].astype(float)*1000
    center = rim.mean(axis=0)
    # Leave a narrow reveal rather than coincident triangles at the edge.
    lip = np.vstack([rim + .008*(center-rim), center + [.04,0,.06]])
    normal = accessor(doc,binary,primitive['attributes']['NORMAL'])[seam]
    return lip, np.vstack([normal, normal.mean(axis=0)])


def orbital_floor():
    """Shallow elliptical cup under the globe, inside the hollow MPFB orbit."""
    # A rim alone leaves oblique views from the lid into the hollow torso.
    # Keep a separate physical surface clear of both the globe and the face.
    angle = np.arange(32)*2*np.pi/32
    points = [[30,1602,119]]
    faces = []
    for r in [.25,.5,.75,1.]:
        start = len(points)
        points.extend(np.column_stack([30+22*r*np.cos(angle), np.full_like(angle,1602+6*r*r),
                                       119-16*r*np.sin(angle)]))
        for i in range(32):
            a, b = start+i, start+(i+1)%32
            if start==1:
                faces.append((0,a,b))
            else:
                faces.extend([(a-32,a,b),(a-32,b,b-32)])
    return np.array(points), np.array(faces)


def inserts(doc, binary):
    """One side in bind millimetres. Lathe a subdued iris into a matte globe."""
    # The circular rows lie in the plane perpendicular to forward (+Z).
    # Closely spaced rows at the pupil and limbus keep the colour edge round.
    degrees = [0, 5, 9, 10, 14, 21, 24, 26, 28, 32, 40, 52, 64, 76,
               88, 100, 112, 124, 136, 148, 160, 170, 180]
    tone = [.009, .009, .012, .054, .085, .066, .042, .035, .31, .33,
            .32, .28, .22, .17, .13, .11, .10, .10, .10, .10, .10, .10, .10]
    count = 48
    rings, values, faces = [], [], []
    tilt = np.radians(4)
    rotation = [[np.cos(tilt),0,-np.sin(tilt)],[0,1,0],[np.sin(tilt),0,np.cos(tilt)]]
    for angle, shade in zip(degrees, tone, strict=True):
        theta = np.radians(angle)
        phi = np.arange(count if 0 < angle < 180 else 1) * (2*np.pi/count)
        ring = np.column_stack((np.sin(theta)*np.cos(phi), np.sin(theta)*np.sin(phi),
                                np.full_like(phi, np.cos(theta))))
        start = len(values)
        rings.append([29.25, 1625.9, 125.8] + 13.25*(ring @ rotation))
        # Slightly darker under the upper lid. All values are linear RGB.
        values.extend(shade*(1-.48*np.clip(ring[:,1], 0, 1)))
        if start:
            outer = start + np.arange(count) % len(ring)
            inner = start - len(rings[-2]) + np.arange(count) % len(rings[-2])
            for a, b, c, d in zip(inner, outer, np.roll(outer,-1), np.roll(inner,-1)):
                if b != c:
                    faces.append((a,b,c))
                if a != d:
                    faces.append((a,c,d))

    # The outer opening extends past the globe. Follow its edge normals
    # without removing or replacing any of the original faces.
    lip, lip_normals = corner(doc,binary)
    ids = np.arange(len(lip)-1)
    fan = len(values)+np.column_stack([np.roll(ids,-1),ids,np.full_like(ids,len(ids))])
    cup, base = orbital_floor()
    points = np.vstack([*rings, lip, cup]) / 1000
    tint = np.r_[values, np.full(len(lip),.211), np.full(len(cup),.095)]
    triangles = np.vstack([faces,fan,base+len(values)+len(lip)])
    normal = normals(points,triangles)
    normal[len(values):len(values)+len(lip)] = lip_normals / np.linalg.norm(lip_normals,axis=1)[:,None]
    return (np.vstack([points, points*[-1,1,1]]),
            np.vstack([triangles, len(points)+triangles[:,::-1]]),
            np.vstack([normal, normal*[-1,1,1]]),
            np.repeat(np.tile(tint,2)[:,None],3,axis=1))


def append(doc, binary):
    points, faces, normal, colors = inserts(doc,binary)
    skin, = doc['skins']
    head, = [i for i, node in enumerate(skin['joints']) if doc['nodes'][node]['name']=='head']
    joints = np.tile([head,0,0,0], (len(points),1))
    weights = np.tile([1.,0.,0.,0.], (len(points),1))
    attrs = {}
    for key, array, kind in [('POSITION',points,'VEC3'), ('NORMAL',normal,'VEC3'),
                             ('COLOR_0',colors,'VEC3'), ('JOINTS_0',joints,'VEC4'),
                             ('WEIGHTS_0',weights,'VEC4')]:
        attrs[key] = add(doc,binary,array,kind,5123 if key=='JOINTS_0' else 5126)
        doc['bufferViews'][-1]['target'] = 34962
    indices = add(doc,binary,faces.ravel(),'SCALAR',5123)
    doc['bufferViews'][-1]['target'] = 34963
    primitive = dict(attributes=attrs, indices=indices, material=len(doc['materials']))
    doc['materials'].append(dict(name=NAME, doubleSided=True,
                                 pbrMetallicRoughness=dict(roughnessFactor=.53,metallicFactor=0)))
    doc['scenes'][doc['scene']]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name=NAME,skin=0,mesh=len(doc['meshes'])))
    doc['meshes'].append(dict(name=NAME,primitives=[primitive]))
    doc['buffers'][0]['byteLength'] = len(binary)
    return dict(name=NAME, joint=head, vertices=len(points), triangles=len(faces))


def build(revision, *, verify=False, lane=gray.LANE):
    folder, name, model_sha, receipt_sha = BASES[revision]
    parent = gray.LANE / folder
    model, receipt = parent/name, parent/'provenance.json'
    out = lane/revision
    if out.resolve()!=out or (not verify and out.exists()):
        raise ValueError('Preserve the existing presentation revision')
    if gray.digest(model.read_bytes())!=model_sha or gray.digest(receipt.read_bytes())!=receipt_sha:
        raise ValueError('Expected the pinned presentation and its record')
    graphite = gray.build(verify=True)
    source = json.loads(receipt.read_bytes())
    if name=='apparel.glb':
        if source['source']['sha256']!=graphite['model']['sha256']:
            raise ValueError('Unexpected apparel skin')
        for ref in source['artwork'] + source['generators'] + [source['source'],source['source_record']]:
            verify_file(ref, ROOT)
    for ref in source['notices']:
        verify_file(ref, parent)
    doc, original = load(model)
    blob = bytearray(original)
    eyes = append(doc,blob)
    target = out/name
    if not verify:
        out.mkdir()
        (out/'licenses').mkdir()
        save(target, doc, blob)
    actual, data = load(target)
    if actual!=doc or data!=blob+bytes(-len(blob)%4) or data[:len(original)]!=original:
        raise ValueError('Changed source, insert, material, rig or motion')
    if gray.digest(target.read_bytes())!=EXPORTS[revision]:
        raise ValueError('Changed presentation GLB bytes')
    notices = []
    for ref in source['notices']:
        path = out/ref['path']
        raw = (parent/ref['path']).read_bytes()
        if path.name=='ATTRIBUTION.md':
            raw += b'\nNeutral procedural eye inserts fitted to the CC0 MPFB head. No change to body or motion.\n'
        if not verify:
            with path.open('xb') as stream:
                stream.write(raw)
        if path.read_bytes()!=raw:
            raise ValueError('Changed notice '+path.name)
        notices.append(fingerprint(path,out))
    record = dict(source, schema='fms-'+revision+'/1', model=fingerprint(target,out),
                  parent=fingerprint(model), parent_record=fingerprint(receipt),
                  parent_binary_sha256=gray.digest(original), parent_binary_bytes=len(original),
                  inserts=eyes, inset_generator=fingerprint(Path(__file__)), inset_numpy=np.__version__,
                  notices=notices,
                  **gray.PENDING)
    manifest = out/'provenance.json'
    if not verify:
        with manifest.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(record,stream,indent=2)
            stream.write('\n')
    if json.loads(manifest.read_bytes())!=record:
        raise ValueError('Changed presentation provenance')
    return record


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision',choices=BASES)
    parser.add_argument('--verify',action='store_true')
    args = parser.parse_args()
    print(json.dumps(build(args.revision,verify=args.verify),indent=2))
