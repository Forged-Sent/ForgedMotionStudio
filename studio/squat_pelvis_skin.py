"""Build an isolated, four-influence hip skin for the pinned MPFB counterbalance clip."""
import argparse
import json
from pathlib import Path
import re
import shutil

import numpy as np
from scipy.spatial import cKDTree

from hand_capabilities_validate import Clip, body, load, sha
from heatsy_gltf import DTYPES, save
from squat_contact_build import dump
from squat_pelvis_audit import PARENT, PARENT_SHA, ROOT
from squat_timing import ARM_PATHS, COUNTERBALANCE, source_digest

MOTION = 'squat-counterbalance.json'
PAIR_FILE = PARENT.parent / 'crossings/face-pairs.npz'


def smooth(value):
    u = np.clip(value, 0, 1)
    return u*u*(3-2*u)


def material_seed(data, rest, first, weld):
    """Average femoral attachment in bind space, weighted by incident surface area.

    The inner thighs approach each other at the septum. A continuous bilateral
    field there avoids assigning opposite transforms across a submillimetre gap.
    The envelope tapers into the original hip, abdominal and lateral attachments.
    """
    names = data['names']
    attributes = data['attributes']
    joints = attributes['JOINTS_0'][first].copy()
    weights = attributes['WEIGHTS_0'][first].copy()
    hips = np.linalg.inv(data['ibm'])[[names.index('upperleg01.'+s) for s in ('L','R')], :3, 3]
    radius = abs(hips[0,0]-hips[1,0])/2
    x, y, z = (rest - hips.mean(axis=0)).T
    allowed = np.array([n.startswith(('pelvis','root','upperleg','spine')) for n in names])
    body_skin = ((~allowed[joints])*weights).sum(axis=1) == 0
    envelope = (smooth((y+2.15*radius)/(.75*radius))*smooth((1.15*radius-y)/(.65*radius))
                * smooth((z+.22*radius)/(.55*radius))*smooth((2.1*radius-abs(x))/(.62*radius)))
    mobile = np.flatnonzero((envelope>0) & body_skin)
    neighborhood = np.flatnonzero(body_skin & (abs(y)<.45) & (abs(x)<.29))
    width = .65*radius
    tree = cKDTree(rest[neighborhood])
    neighbors = tree.query_ball_point(rest[mobile], 3*width)
    triangle = weld[data['tri']]
    a,b,c = rest[triangle].transpose(1,0,2)
    area = np.linalg.norm(np.cross(b-a,c-a), axis=1)
    mass = np.bincount(triangle.ravel(), np.repeat(area,3), minlength=len(rest))
    femurs = [names.index(n+'.'+s) for s in ('L','R') for n in ('upperleg01','upperleg02')]
    source = np.stack([((joints==bone)*weights).sum(1) for bone in femurs], axis=1)
    filtered = np.empty((len(mobile),4))
    for row, (vertex, local) in enumerate(zip(mobile, neighbors)):
        ids = neighborhood[local]
        squared = np.sum((rest[ids]-rest[vertex])**2,axis=1)/width**2
        kernel = np.exp(-.5*squared)*np.maximum(0,1-squared/9)**2
        filtered[row] = np.average(source[ids], axis=0, weights=mass[ids]*kernel)
    field = source[mobile] + envelope[mobile,None]*(filtered-source[mobile])
    side = np.where(x[mobile]>0, 2, 0)
    rows = np.arange(len(mobile))
    lateral = smooth((abs(x[mobile])-.2*radius)/(.55*radius))
    medial = smooth((.8*radius-abs(x[mobile]))/(.4*radius))*envelope[mobile]
    for slot in (0,1):
        transfer = field[rows,side+slot]*lateral
        field[rows,side+slot] -= transfer
        field[rows,2-side+slot] += transfer
    for proximal in (0,2):
        transfer = field[:,proximal+1]*medial
        field[:,proximal+1] -= transfer
        field[:,proximal] += transfer

    axial = np.zeros((len(mobile),len(names)))
    for slot in range(4):
        np.add.at(axial, (rows,joints[mobile,slot]), weights[mobile,slot])
    # These axial operators coincide on this pinned clip. Preserve the
    # remaining articulated spine distribution, including the upper boundary.
    for group in [('root','pelvis.L','pelvis.R','spine04','spine05'),('spine03','spine02')]:
        ids = [names.index(n) for n in group]
        axial[:,ids[0]] = axial[:,ids].sum(1)
        axial[:,ids[1:]] = 0
    axial[:,femurs] = 0
    axial[axial.sum(1)==0,names.index('root')] = 1
    axial /= axial.sum(1,keepdims=True)
    axial *= 1-field.sum(1,keepdims=True)
    axial[:,femurs] = field
    slots = np.argsort(-axial,axis=1,kind='stable')[:,:4]
    retained = np.take_along_axis(axial,slots,axis=1)
    joints[mobile] = slots
    weights[mobile] = retained/retained.sum(1,keepdims=True)
    return joints[weld],weights[weld],float(np.max(1-retained.sum(1)))


def write_skin(path, doc, binary, joints, weights):
    """Edit only the two original packed streams. Preserve primitive and animation IDs."""
    out = bytearray(binary)
    primitive = doc['meshes'][0]['primitives'][0]
    for name, array in [('JOINTS_0',joints),('WEIGHTS_0',weights)]:
        accessor = doc['accessors'][primitive['attributes'][name]]
        view = doc['bufferViews'][accessor['bufferView']]
        values = array.astype(DTYPES[accessor['componentType']], copy=False)
        if (accessor.get('byteOffset',0) or 'byteStride' in view or 'sparse' in accessor
                or values.shape!=(accessor['count'],4) or values.nbytes!=view['byteLength']):
            raise ValueError('Unexpected layout in pinned skin')
        offset = view['byteOffset']
        out[offset:offset+values.nbytes] = values.tobytes()
    save(path, doc, out)


def build(run):
    from squat_pelvis_fit import fit
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,59}',run):
        raise ValueError('Expected a new local run name')
    source = PARENT.parent
    parent = json.loads((source/'provenance.json').read_bytes())
    verdict = json.loads((source/'validation.json').read_bytes())
    crossing = json.loads(PAIR_FILE.with_name('report.json').read_bytes())
    if (sha(PARENT)!=PARENT_SHA or parent['glb_sha256']!=PARENT_SHA or verdict['glb_sha256']!=PARENT_SHA
            or not verdict['technical_pass'] or crossing['glb_sha256']!=PARENT_SHA
            or sha(PAIR_FILE)!=crossing['pair_file_sha256']
            or sha(PAIR_FILE.with_name('report.json'))!=verdict['geometry_sha256']['crossings/report.json']
            or source_digest((source/MOTION).read_bytes())!=ARM_PATHS[COUNTERBALANCE]['motion_digest']
            or any(sha(source/n)!=parent['input_sha256'][n] for n in (MOTION,'recipe.json'))):
        raise ValueError('Counterbalance model or source evidence changed')
    out = ROOT/'outputs/bodyweight-pelvis'/run
    out.mkdir(parents=True,exist_ok=False)
    doc,binary = load(PARENT)
    data, clip = body(doc,binary), Clip(doc,binary)
    rest,first,weld = np.unique(data['attributes']['POSITION'].astype(float),axis=0,
                                return_index=True,return_inverse=True)
    joints,seed,discard = material_seed(data,rest,first,weld)
    with np.load(PAIR_FILE,allow_pickle=False) as archive:
        pairs = np.unique(archive['pairs'][:,1:3],axis=0)
        times = archive['seconds']
    weights,history = fit(data,clip,rest,first,weld,joints,seed,pairs,times)
    model = out/PARENT.name
    joints[weights==0] = 0
    write_skin(model,doc,binary,joints,weights)
    for name in (MOTION,'recipe.json','ATTRIBUTION.md'):
        shutil.copyfile(source/name,out/name)
    shutil.copytree(source/'licenses',out/'licenses')
    with (out/'ATTRIBUTION.md').open('a',encoding='utf-8') as stream:
        stream.write('\nThis experimental derivative refits the anterior hip skin on the pinned synthetic counterbalance clip. Movement, anatomy and public use await review.\n')
    dump(out/'provenance.json',dict(parent_sha256=PARENT_SHA,glb_sha256=sha(model),
         parent_provenance_sha256=sha(source/'provenance.json'),pair_input_sha256=sha(PAIR_FILE),
         recipe_sha256=sha(out/'recipe.json'),motion_sha256=sha(out/MOTION),
         source_sha256={n:sha(ROOT/'studio'/n) for n in ('squat_pelvis_skin.py','squat_pelvis_fit.py','squat_pelvis_audit.py','hand_arm_lattice.py','hand_elbow_weights.py')},
         upstream=parent['upstream'],character=parent['character'],motion=parent['motion'],reference=parent['reference'],
         max_discarded_seed_weight=discard,fit=history,movement_approved=False,appearance_approved=False,public_ready=False))
    print(model,sha(model),flush=True)
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',required=True)
    build(parser.parse_args().run)
