"""Cut two open, welded shells from the pinned MPFB bind surface, in metres."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from hand_capabilities_validate import posed_vertices
from hand_lab_export import normals


def cut(data, field):
    """Clip crossing faces at the hem planes. Share new vertices along cut edges."""
    attrs = data['attributes']
    points, first, inverse = np.unique(attrs['POSITION'], axis=0, return_index=True, return_inverse=True)
    faces = inverse.ravel()[data['tri']]
    distance = field(*points.T)
    keep = distance[faces] > 0
    inside = keep.all(axis=1)
    border = np.flatnonzero(keep.any(axis=1) & ~inside)
    # Weld positions, never UV corners. The two sides of a source seam can
    # give the very same hem vertex two different texture coordinates.
    uv = attrs['TEXCOORD_0'][data['tri']].astype(float)
    seams, new, corners = {}, [], []
    for index in border:
        polygon, tex = [], []
        for i, a in enumerate(faces[index]):
            j = (i+1)%3
            b = faces[index,j]
            if distance[a] > 0:
                polygon.append(a)
                tex.append(uv[index,i])
            if (distance[a] > 0) != (distance[b] > 0):
                edge = (min(a,b), max(a,b))
                polygon.append(seams.setdefault(edge, len(points) + len(seams)))
                t = distance[a] / (distance[a]-distance[b])
                tex.append(uv[index,i]*(1-t) + uv[index,j]*t)
        for k in range(1, len(polygon)-1):
            new.append([polygon[0], polygon[k], polygon[k+1]])
            corners.append([tex[0], tex[k], tex[k+1]])
    ids, indices = np.unique(np.vstack((faces[inside], new)), return_inverse=True)
    triangles = indices.reshape(-1, 3)
    a, b = np.array(list(seams)).T
    t = distance[a] / (distance[a]-distance[b])
    # Linear interpolation of the actual local four-influence skin, including
    # seams whose endpoints have different joint sets.
    original = ids[ids < len(points)]
    rows = first[np.r_[original, a, b]]
    values = np.zeros((len(rows), len(data['joints'])))
    np.add.at(values, (np.arange(len(rows))[:,None], attrs['JOINTS_0'][rows]), attrs['WEIGHTS_0'][rows])
    wa, wb = np.split(values[len(original):], 2)
    weights = np.vstack((values[:len(original)], wa + t[:,None]*(wb-wa)))
    coords = np.vstack((points[original], points[a] + t[:,None]*(points[b]-points[a]))).astype(float)
    return coords, triangles, weights, len(original), np.vstack((uv[inside], corners))


def averages(faces, n, start, loops):
    edges = np.vstack([faces[:, [i,(i+1)%3]] for i in range(3)])
    edges, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    rim = edges[counts == 1]
    if counts.max() > 2 or not np.array_equal(np.bincount(rim.ravel()-start), np.full(n-start,2)):
        raise ValueError('Non-manifold hem')
    def graph(e, size):
        m = coo_matrix((np.ones(len(e)), e.T), shape=(size,size)).tocsr()
        return m + m.T
    if connected_components(graph(rim-start,n-start))[0] != loops:
        raise ValueError('Unexpected garment opening count')
    matrix = graph(edges,n)
    if connected_components(matrix)[0] != 1:
        raise ValueError('Detached fabric')
    # Relax cut contours along themselves to keep the collar and cuffs open.
    matrix = matrix.tolil()
    matrix[start:] = 0
    matrix = matrix.tocsr() + graph(rim,n)
    return matrix.multiply(1 / matrix.sum(axis=1)).tocsr()


def neckline(x,y,z):
    # A shallow crew neck with a smooth transition over the trapezius.
    drop = .031 - .024*np.minimum((x/.082)**2,1.)
    return np.maximum(1.473 - drop*np.clip((z+.005)/.090,0,1) - y, abs(x)-.115)


def shirt_field(x,y,z):
    sleeve = .155 - (.58 * (abs(x)-.20) - .815 * (y-1.386))
    return np.minimum.reduce([y-.997, neckline(x,y,z),
                              np.maximum(.203-abs(x), sleeve)])


def shorts_field(x,y,z):
    return np.minimum.reduce([y-.663, 1.057-y, .24-abs(x)])


def smooth(matrix, value, steps, rate=.45):
    for _ in range(steps):
        value = value + rate*(matrix @ value - value)
    return value


def ramp(t):
    a = np.clip(t, 0, 1)
    return a*a*(3-2*a)


def back_panel(bind, posed, matrix, root, shirt):
    """Bridge the centre recess between lateral supports in each posed cut."""
    x,y,z = bind.T
    ax = abs(x)
    change = np.zeros_like(posed)
    if shirt:
        # Ease the back of the shirt over the new seat. A vertical section
        # works here because the lower back never turns under like a thigh.
        region = ramp((.129-ax)/.07)*ramp((1.106-y)/.078)*ramp((-.004-z)/.035)
        i = np.flatnonzero(region>0)
        j = np.flatnonzero((ax>.045)&(ax<.095)&(z<-.035)&(y<1.124))
        target = (posed[j,2]+35*(posed[i,None,1]-posed[j,1])**2).min(axis=1)
        change[i,2] = -(.9*np.maximum(posed[i,2]-target,0)+.0025)*region[i]
        # Relax the upward pucker over the middle seam.
        change[i,1] = -.005*region[i]*np.exp(-(x[i]/.045)**2)
    else:
        # Sample the posterior arc around the translating hip in the sagittal
        # plane. Penalize angular distance so the seat can turn under at depth.
        region = (ramp((.122-ax)/.055)*ramp((y-.810)/.046)*
                  ramp((1.020-y)/.070)*ramp((-.002-z)/.042))
        i = np.flatnonzero(region>0)
        j = np.flatnonzero((ax>.045)&(ax<.108)&(y>.855)&(y<1.025)&(z<-.021))
        yz = posed[:,1:]-root[1:]-[.935,.030]
        radius = np.linalg.norm(yz,axis=1)
        radial = yz/np.maximum(radius[:,None],1e-9)
        target = (radius[j]-.85*(1-radial[i] @ radial[j].T)).max(axis=1)
        gain = .004+.93*np.clip(target-radius[i],0,.031)
        change[i,1:] = radial[i]*(gain*region[i])[:,None]
        # Cut extra length into the standing gusset. Release it over the
        # existing descent, leaving the depth pose and leg openings alone.
        ease = np.exp(-((x/.035)**2+((y-.847)/.075)**2+((z-.022)/.055)**2))
        ease *= np.clip(1+root[1]/.395,0,1)
        width = .12*x*ramp((.024-ax)/.012)
        change += ease[:,None]*np.column_stack((width,np.full(len(x),-.003),
                                                .004+.007*np.tanh((z-.020)/.019)))
    return smooth(matrix,change,4)


def relax_seam(bind, faces, matrix, standing, posed, shirt):
    """Spread excess edge extension over the adjacent fabric at a pose key."""
    x,y,z = bind.T
    if shirt:
        region = (np.clip((.065-abs(abs(x)-.199))/.035,0,1) *
                  np.clip((.067-abs(y-1.322))/.033,0,1) * np.clip((-.002-z)/.032,0,1))
        ratio, steps = 2., 20
    else:
        region = (np.clip((.090-abs(x))/.045,0,1) * np.clip((.97-y)/.067,0,1) *
                  np.clip((y-.70)/.060,0,1) * np.clip((z+.025)/.012,0,1))
        ratio, steps = 2.6, 50
    edges = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    edges = edges[(region[edges]>0).any(axis=1)]
    u,v = np.unique(np.sort(edges,axis=1),axis=0).T
    rest = np.linalg.norm(standing[u]-standing[v],axis=1)
    if not np.all(rest > 0):
        raise ValueError('Collapsed standing seam')
    # Short edges get more influence. The targets start relaxation, they
    # are not hard strain bounds. Keep the narrow inner thigh gap in X.
    stiffness = rest**(-.7)
    total = np.bincount(np.r_[u,v], weights=np.tile(stiffness,2), minlength=len(bind))
    gain = (.8*region/np.maximum(total,1e-12))[:,None]
    if not shirt:
        gain = gain * [0.,1.,1.]
    target = np.minimum(ratio*rest,rest+.018)
    q = posed.copy()
    for _ in range(steps):
        diff = q[v]-q[u]
        length = np.linalg.norm(diff,axis=1)
        stretch = np.maximum(0,1-target/np.maximum(length,1e-12))
        if not stretch.any():
            break
        pull = diff*(stiffness*stretch)[:,None]
        update = np.zeros_like(q)
        np.add.at(update,u,pull)
        np.add.at(update,v,-pull)
        q += gain*update
    return smooth(matrix,q-posed,1,.25)


def skin_matrices(data, clip, t):
    world = clip.world(t)
    return np.asarray([world[i] for i in data['joints']]) @ data['ibm']


def fold_clearance(points, faces):
    """In a sharp underarm fold, keep the offset outside every incident face."""
    direction = normals(points,faces)
    a,b,c = points[faces].transpose(1,0,2)
    face = np.cross(b-a,c-a)
    face /= np.linalg.norm(face,axis=1)[:,None]
    for _ in range(18):
        dots = np.einsum('ijk,ik->ij', direction[faces],face)
        rows, corners = np.where(dots<.12)
        if not len(rows):
            break
        np.add.at(direction,faces[rows,corners],(.12-dots[rows,corners])[:,None]*face[rows])
        direction /= np.linalg.norm(direction,axis=1)[:,None]
    return direction


def trim_uv(points, rim, count, single, top):
    """Unroll a single binding or two leg facings below the MPFB UV islands."""
    next_id = dict(rim)
    u = np.zeros(len(points))
    for sign in ((0,) if single else (-1,1)):
        ids = rim[:,0] if single else rim[points[rim[:,0],0]*sign>0,0]
        first = ids[np.argmin(points[ids,2] if single else sign*points[ids,0])]
        loop = [first]
        for _ in ids:
            loop.append(next_id[loop[-1]])
        if loop[-1]!=first or set(loop)!=set(ids):
            raise ValueError('Incomplete trim loop')
        length = np.linalg.norm(np.diff(points[loop],axis=0),axis=1)
        u[loop[1:-1]] = np.cumsum(length)[:-1]/length.sum()
    a,b = rim.T
    left = .02+.96*u[a]
    right = .02+.96*np.where(u[b]==0,1.,u[b])
    v = np.full(len(a),top) if single else np.where(points[a,0]>0,.87,.75)
    strips = []
    for _ in range(count):
        low = v+.08/count
        # Winding matches (b,a,c), (b,c,d) in turn_edge.
        s,t = np.column_stack((left,v)),np.column_stack((right,v))
        q,r = np.column_stack((left,low)),np.column_stack((right,low))
        strips.extend((np.stack((t,s,q),axis=1),np.stack((t,q,r),axis=1)))
        v = low
    return np.vstack(strips)


def turn_edge(poses, faces, joints, weights, edge, ids, rings, uv, *, single=False, top=.75):
    """Sew a profile onto complete oriented boundary loops, sharing the seam.

    Each ring is a bind-space displacement from the outer edge. Keep its
    skin operator and every fabric correction in sync with the parent rim.
    """
    directed = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    _, inverse, count = np.unique(np.sort(directed,axis=1), axis=0,
                                  return_inverse=True, return_counts=True)
    rim = directed[count[inverse.ravel()]==1]
    rim = rim[np.isin(rim[:,0],ids)]
    if not all(np.array_equal(np.sort(col),ids) for col in rim.T):
        raise ValueError('Expected closed trim loops')
    if uv is not None:
        if uv[:,:,1].max()>=top:
            raise ValueError('Trim UV would overlap the garment')
        uv = np.vstack((uv,trim_uv(poses[0],rim,len(rings),single,top)))
    n = len(poses[0])
    a,b = rim.T
    strips = [faces]
    for _ in rings:
        c,d = n + np.searchsorted(ids,rim).T
        strips.extend((np.column_stack((b,a,c)), np.column_stack((b,c,d))))
        a,b = c,d
        n += len(ids)
    poses = [np.vstack([p]+[p[ids]+delta for delta in rings]) for p in poses]
    rows = np.r_[np.arange(len(edge)),np.tile(ids,len(rings))]
    return poses, np.vstack(strips), joints[rows], weights[rows], edge[rows], uv


def garment(data, shirt, clip):
    p, faces, w, start, uv = cut(data, shirt_field if shirt else shorts_field)
    matrix = averages(faces, len(p), start, 4 if shirt else 3)
    x,y,z = p.T
    ax = abs(x)
    # Area-weighted normals, regularized across the welded body. Relax anatomy
    # under the fabric and allow more ease near the two lower edges.
    direction = smooth(matrix, normals(p,faces), 5)
    direction /= np.linalg.norm(direction,axis=1)[:,None]
    if shirt:
        loose = np.clip((1.28-y)/.20,0,1) * np.clip((.22-ax)/.055,0,1)
        ease = .012 + .014*loose
        folds = .0032 * loose * np.sin(86*x + 12*z + 7*y) + .0016*np.sin(61*y+36*x)
        # At a low arm angle the underarm has very little free space.
        pocket = ((ax-.21)/.084)**2 + ((y-1.281)/.088)**2 + ((z-.009)/.066)**2
        conform = np.clip((1.65-pocket)/.83,0,1)
        band = np.minimum(np.maximum(.203-ax, .155-(.58*(ax-.20)-.815*(y-1.386))), y-.997)
        neck = neckline(x,y,z)
        edge = np.minimum(band, neck)
        # Taper the sides over the waistband. Keep more room over the
        # thigh crease, where the front lifts during flexion.
        taper = np.clip((1.09-y)/.093,0,1)
        ease -= taper**2*(.0035+.005*np.clip((ax-.112)/.04,0,1))
        # The rib binding resists the bias folds of the main fabric.
        # Carrying those folds into the neckline opens one side on flexion.
        binding = np.clip((.036-neck)/.036,0,1)
        folds *= 1-binding
        facing = np.clip((z-.032)/.032,0,1)
        ease -= (.004+.00375*facing)*binding
    else:
        loose = np.clip((.94-y)/.30,0,1)
        ease = .013 + .016*loose
        folds = .0023*loose*np.sin(99*x + 26*z + 5*y)
        # A pair of shallow diagonal folds between the side panel and
        # the lifted front. Keep the hand corridor and cuff binding clear.
        panel = ramp((.159-ax)/.047)*ramp((ax-.035)/.047)*ramp((z-.047)/.050)
        bias = y+.54*ax
        folds += panel*(.004*np.exp(-((bias-.869)/.019)**2)
                       +.003*np.exp(-((bias-.921)/.016)**2))
        ease *= .24 + .76*np.clip((ax-.018)/.055,0,1)
        # Reserve room for the unloaded thumb as it passes the outer thigh.
        ease *= 1-.54*np.clip((ax-.14)/.035,0,1)*np.clip((.96-y)/.105,0,1)
        edge = np.minimum(y-.663, 1.057-y)
    rib = np.exp(-((edge-.012)/.006)**2)
    cloth = smooth(matrix, p, 5) + direction*(ease + folds + .0018*rib)[:,None]
    cloth = smooth(matrix, cloth, 3)
    # Collapse smoothed influence rows to the four strongest normalized weights.
    if shirt:
        # Let cloth bridge the navel, breast and lower back furrows.
        center = np.clip((.17-ax)/.05,0,1)*np.clip((1.40-y)/.07,0,1)
        center *= np.clip((1.32-y)/.12,0,1)*np.clip((y-.997)/.047,0,1)
        cloth += (smooth(matrix, cloth, 35) - cloth)*center[:,None]
        # The bind arm points out. Fit the narrow fold in the lowered arm
        # pose and bring that displacement back through each skin operator.
        transforms = (w @ skin_matrices(data, clip, 0).reshape(-1,16)).reshape(-1,4,4)
        standing = np.einsum('nij,nj->ni', transforms, np.c_[p,np.ones(len(p))])[:,:3]
        delta = np.linalg.solve(transforms[:,:3,:3], fold_clearance(standing,faces)[:,:,None])[:,:,0]
        # Only the apex of the fold needs a near-contact fit. Restore
        # thickness on either side to keep the sleeve clear of the arm.
        sides = np.clip((abs(ax-.204)-.016)/.028,0,1)
        allowance = (.00012+.00018*np.clip(pocket,0,1)+.0007*sides)[:,None]
        cloth += (p + allowance*delta - cloth)*conform[:,None]
        w += (smooth(matrix, w, 2, .23) - w)*(1-conform[:,None])
        w += (smooth(matrix, w, 35) - w)*center[:,None]
        lower = np.clip((1.10-y)/.07,0,1)
        chest = np.clip((.162-ax)/.045,0,1)*np.clip((z-.06)/.04,0,1)*np.clip((y-1.25)/.06,0,1)
        cloth += (smooth(matrix,cloth,8)-cloth)*lower[:,None]
        cloth[:,1] += (y-cloth[:,1])*lower*.8
        w += (smooth(matrix,w,18)-w)*lower[:,None]
        # The cut crosses a shoulder influence transition. Even a short
        # rim edge can otherwise span a large change of skin operator.
        collar = np.clip((.034-neck)/.034,0,1)[:,None]
        w += (smooth(matrix,w,16)-w)*collar
        cloth += (smooth(matrix,cloth,8)-cloth)*collar
    else:
        front = np.clip((z-.01)/.05,0,1)*np.clip((y-.725)/.08,0,1)*np.clip((1.03-y)/.06,0,1)
        cloth += (smooth(matrix,cloth,16) - cloth)*front[:,None]
        cloth[:,2] += .010*front
        w = smooth(matrix, w, 7)
    joints = np.argsort(-w, axis=1, kind='stable')[:,:4]
    weights = np.take_along_axis(w, joints, axis=1)
    weights /= weights.sum(axis=1)[:,None]
    # Sample the symmetric rep once on descent. Corrections live exclusively
    # on fabric and are baked in pre-skin space for ordinary glTF players.
    times = [0., .35, .65, .95, 1.2, 1.45, 1.7, 2.]
    if not shirt:
        # The folded shorts change surface direction rapidly during these
        # intervals. Refit geometry and normals at the intermediate poses.
        times = sorted(times + [.8, 1.075, 1.85])
    variants = []
    for time in times:
        operators = skin_matrices(data, clip, time)
        transform = np.einsum('nk,nkij->nij', weights, operators[joints])
        linear = transform[:,:3,:3]
        if shirt:
            pose = np.einsum('nij,nj->ni', linear, p) + transform[:,:3,3]
            local = np.linalg.solve(linear, fold_clearance(pose,faces)[:,:,None])[:,:,0]
            adjusted = cloth + allowance*(local-delta)*conform[:,None]
            # Allow the front hem to rise clear of the proximal thighs.
            lift = np.clip((operators[0,1,3]*-1-.13)/.23,0,1)
            adjusted[:,1] += (.006+.029*lift)*np.clip((1.16-y)/.158,0,1)*np.clip((z+.025)/.09,0,1)
            hem = np.einsum('nij,nj->ni', linear, adjusted) + transform[:,:3,3]
            relaxed = (smooth(matrix,hem,12)-hem)*lower[:,None]
            relaxed += (smooth(matrix,hem,4)-hem)*chest[:,None]
            # Relax after the four-slot projection as well. Where a fifth
            # influence drops out, smoothing dense weights alone leaves a kink.
            relaxed += (smooth(matrix,hem,12)-hem)*collar
            adjusted += np.linalg.solve(linear,relaxed[:,:,None])[:,:,0]
        else:
            pose = np.einsum('nij,nj->ni', linear, cloth) + transform[:,:3,3]
            surface = posed_vertices(data,clip.world(time))
            refit = drape(p, pose, matrix, surface, data, operators)
            adjusted = cloth + np.linalg.solve(linear,(refit-pose)[:,:,None])[:,:,0]
        posed = np.einsum('nij,nj->ni', linear, adjusted) + transform[:,:3,3]
        if time == 0:
            rest = posed
        else:
            delta_seam = relax_seam(p, faces, matrix, rest, posed, shirt)
            adjusted += np.linalg.solve(linear,delta_seam[:,:,None])[:,:,0]
            posed += delta_seam
        panel = back_panel(p,posed,matrix,operators[0,:3,3],shirt)
        adjusted += np.linalg.solve(linear,panel[:,:,None])[:,:,0]
        variants.append(adjusted)
    border = np.arange(len(p)) >= start
    if shirt:
        ids = np.flatnonzero(border & (y>1.39))
        up = np.array([0.,1.,0.])
        inward = ([0.,0.,.025] - variants[0][ids])*[1.,0.,1.]
        inward /= np.linalg.norm(inward,axis=1)[:,None]
        rings = [.0016*up+.0016*inward, .002*up+.0027*inward, .0017*up+.0035*inward]
    else:
        # A turned-under hem and close inner thigh band. Fit the return
        # to the actual clipped section of each thigh, not its bounding box.
        ids = np.flatnonzero(border & (y<.70))
        target = smooth(matrix,p,7)[ids] + .0035*direction[ids]
        tuck = target - variants[0][ids]
        down = np.array([0.,-1.,0.])
        # Retain the longer sightline guard inside the legs. Taper it where
        # it would otherwise hang below the outside and rear of the cuff.
        lining = .003+.009*ramp((.086-ax[ids])/.044)
        rings = [.0015*down+.04*tuck, .002*down+.12*tuck, .90*tuck,
                 tuck+.002*down, tuck+lining[:,None]*down]
    variants, faces, joints, weights, edge, uv = turn_edge(
        variants, faces, joints, weights, edge, ids, rings, uv, single=shirt)
    if shirt:
        # A small rolled return softens the free edge without widening the
        # silhouette. Keep a separate UV strip below the neckline binding.
        ids = np.flatnonzero(border & (y<1.14))
        inward = ([0.,0.,.025]-variants[0][ids])*[1.,0.,1.]
        inward /= np.linalg.norm(inward,axis=1)[:,None]
        rings = [-.0014*up+.0006*inward, -.002*up+.0016*inward,
                 -.0014*up+.0026*inward, .0005*up+.003*inward]
        variants, faces, joints, weights, edge, uv = turn_edge(
            variants, faces, joints, weights, edge, ids, rings, uv, single=True, top=.87)
    return variants, times, faces, joints, weights, int(border.sum()), edge, uv


def drape(bind, posed, matrix, skin, data, operators):
    """Relax the compressed front panel against sampled outward support."""
    source = data['attributes']['POSITION']
    keep = (source[:,1]>.65) & (source[:,1]<1.16) & (abs(source[:,0])<.22)
    body_faces = data['tri'][keep[data['tri']].all(axis=1)]
    samples = np.vstack((np.unique(skin[keep],axis=0),skin[body_faces].mean(axis=1)))
    tree = cKDTree(samples)
    x,y,z = bind.T
    patch = (np.clip((y-.698)/.088,0,1)*np.clip((1.051-y)/.047,0,1)*
             np.clip((z-.012)/.058,0,1))
    ids = np.flatnonzero(patch>0)
    factor = patch[ids,None]
    # Track the bisector of the thigh and the pelvis. The front panel must
    # span the entire crease even where the underlying mesh folds back.
    forward = sum(operators[data['names'].index(j),:3,2] for j in ('upperleg01.L','upperleg01.R','spine05','spine05'))
    forward /= np.linalg.norm(forward)
    direction = np.tile(forward,(len(ids),1))
    direction[:,0] = np.sign(x[ids])*np.clip((abs(x[ids])-.098)/.063,0,1.5)
    direction /= np.linalg.norm(direction,axis=1)[:,None]
    strength = np.clip((forward[1]-.05)/.33,0,1)
    # Give the inner seam room between the thighs. Pull the gusset forward
    # with hip flexion so the seam clears the narrowing medial gap.
    base = posed.copy()
    medial = np.clip((.046-abs(x))/.026,0,1)*np.clip((.93-y)/.073,0,1)
    medial *= np.clip((z+.022)/.042,0,1)
    base[:,0] *= 1-.46*medial
    base[:,2] += .049*medial*np.exp(-((y-.847)/.072)**2-((z-.035)/.066)**2)
    base[:,1] -= .013*medial*np.exp(-((y-.847)/.084)**2-((z-.020)/.044)**2)
    result = base.copy()
    tangent = np.array([0.,forward[2],-forward[1]])
    delta = (smooth(matrix,base,150)-base) @ tangent
    result += (patch*delta)[:,None]*tangent
    for _ in range(10):
        trial = smooth(matrix,result,5)
        result[ids] += (trial[ids]-result[ids])*factor
        # Local parabolic support avoids chasing every recess in a hip fold.
        _, near = tree.query(result[ids]+direction*.018,k=42)
        vector = samples[near]-result[ids,None]
        along = np.einsum('nij,nj->ni',vector,direction)
        across2 = np.maximum(0,np.einsum('nij,nij->ni',vector,vector)-along**2)
        lift = np.clip((along-16*across2).max(axis=1)+.008,0,.021)
        result[ids] += factor*lift[:,None]*direction
    result = smooth(matrix, result, 5) * patch[:,None] + result*(1-patch[:,None])
    return posed + strength*(result-posed)
