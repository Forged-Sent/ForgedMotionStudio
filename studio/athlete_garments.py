"""Cut two open, welded shells from the pinned MPFB bind surface, in metres."""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import factorized
from scipy.spatial import cKDTree

from hand_capabilities_validate import posed_vertices
from hand_contact_geometry import _point_triangle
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


def relax_seam(bind, faces, matrix, standing, posed, zone):
    """Shape the gusset first, then share tension across the finished panels."""
    x,y,z = bind.T
    if zone == 'gusset':
        region = (np.clip((.090-abs(x))/.045,0,1) * np.clip((.97-y)/.067,0,1) *
                  np.clip((y-.70)/.060,0,1) * np.clip((z+.025)/.012,0,1))
        ratio, steps, lateral = 2.6, 50, 0.
    elif zone == 'underarm':
        region = (ramp((.073-abs(abs(x)-.197))/.021) *
                  ramp((.080-abs(y-1.325))/.031) * ramp((-.003-z)/.027))
        ratio, steps, lateral = 1.78, 80, 1.
    elif zone == 'shorts':
        region = ramp((.148-abs(x))/.045) * ramp((1.049-y)/.026) * ramp((y-.695)/.055)
        ratio, steps, lateral = 1.98, 100, .55
    else:
        raise ValueError('Unknown garment seam')
    edges = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    edges = edges[(region[edges]>0).any(axis=1)]
    u,v = np.unique(np.sort(edges,axis=1),axis=0).T
    rest = np.linalg.norm(standing[u]-standing[v],axis=1)
    if not np.all(rest > 0):
        raise ValueError('Collapsed standing seam')
    # Weight by short edges. Share each pull among the stretched neighbours
    # with a small contribution from the full one-ring for damping.
    stiffness = rest**(-.7)
    total = np.bincount(np.r_[u,v], weights=np.tile(stiffness,2), minlength=len(bind))
    # Keep the narrow thigh gap fixed during the first pass. Only after
    # adding the seat panel can the shorts share some tension laterally.
    finish = zone != 'gusset'
    gain = region[:,None]*[lateral,1.,1.]
    target = np.minimum(ratio*rest,rest+(.012 if finish else .018))
    q = posed.copy()
    for _ in range(steps):
        diff = q[v]-q[u]
        length = np.linalg.norm(diff,axis=1)
        stretched = length>target
        if not stretched.any():
            break
        a,b,k = u[stretched],v[stretched],stiffness[stretched]
        pull = diff[stretched]*(k*(1-target[stretched]/length[stretched]))[:,None]
        update = np.zeros_like(q)
        np.add.at(update,a,pull)
        np.add.at(update,b,-pull)
        if not finish:
            q += gain*update*(.8/np.maximum(total,1e-12))[:,None]
            continue
        active = np.bincount(np.r_[a,b], weights=np.tile(k,2), minlength=len(bind))
        update *= (.65/np.maximum(active+.2*total,1e-12))[:,None]
        # Smooth the displacement, leaving the underlying drape intact.
        delta = q-posed
        update += .055*(matrix @ delta - delta)
        q += gain*smooth(matrix,update,1,.35)
    return q-posed if finish else smooth(matrix,q-posed,1,.25)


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
    v = np.full(len(a),top) if single else np.where(points[a,0]>0,top+.12,top)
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
    poses = [np.vstack([p]+[p[ids]+(delta[i] if delta.ndim==3 else delta) for delta in rings])
             for i,p in enumerate(poses)]
    rows = np.r_[np.arange(len(edge)),np.tile(ids,len(rings))]
    return poses, np.vstack(strips), joints[rows], weights[rows], edge[rows], uv


def shorten_diagonals(points, faces, uv, width, rows):
    """Retriangulate skewed quads in the last sewn strips, including their UVs."""
    # The facing follows the rounded shoulder. A long diagonal can cut
    # through it between otherwise clear vertices during interpolation.
    first = (len(faces)-2*rows*width + 2*width*np.arange(rows)[:,None] + np.arange(width)).ravel()
    a,b,c = faces[first].T
    d = faces[first+width,2]
    if not np.array_equal(faces[first+width,:2],np.column_stack((a,c))):
        raise ValueError('Unexpected facing triangles')
    long = np.linalg.norm(points[c]-points[a],axis=1) > 2*np.linalg.norm(points[d]-points[b],axis=1)
    i = first[long]
    # ABC, ACD -> ABD, BCD. Preserve the perimeter and winding of the strip.
    for corners in (faces,uv):
        corners[i,2] = corners[i+width,2]
        corners[i+width,0] = corners[i,1]


def facing_rows(data, clip, variants, times, joints, weights, ids,
                origin, outward, travel, fractions, gap):
    """Project the facing onto the bind surface and follow the same triangles at every key."""
    body = data['attributes']['POSITION'][data['tri']].astype(float)
    centers = cKDTree(body.mean(axis=1))
    skins = np.array([posed_vertices(data,clip.world(t)) for t in times])
    operators = np.array([np.einsum('nk,nkij->nij',weights[ids],skin_matrices(data,clip,t)[joints[ids]])
                          for t in times])
    edge = np.array([p[ids] for p in variants])
    def dot(u, v):
        return np.sum(u*v,axis=2)

    for t in fractions:
        p = origin + t*travel
        _,near = centers.query(p,k=64)
        a,b,c = body[near].transpose(2,0,1,3)
        e,f = b-a,c-a
        n = np.cross(e,f)
        direction = outward[:,None,:]
        det = dot(n,direction)
        offset = p[:,None,:]-a
        u = dot(np.cross(offset,f),direction)
        v = dot(np.cross(e,offset),direction)
        valid = (det>1e-12)&(u>=0)&(v>=0)&(u+v<=det)
        if not np.all(valid.any(axis=1)):
            raise ValueError(f'Missing facing support {np.flatnonzero(~valid.any(axis=1))} at {t}')
        ray = -dot(n,offset)/np.maximum(det,1e-12)
        selected = np.argmin(np.where(valid,np.abs(ray),np.inf),axis=1)
        index = np.arange(len(p)),selected
        s,r = u[index]/det[index],v[index]/det[index]
        bary = np.column_stack((1-s-r,s,r))
        tri = data['tri'][near[index]]
        posed = np.einsum('nk,tnki->tni',bary,skins[:,tri])
        local = np.linalg.solve(operators[:,:,:3,:3],(posed-operators[:,:,:3,3])[...,None])[...,0]
        yield local+gap*outward-edge


def seam_allowance(bind, faces, keys, shirt):
    """Put extra length into the standing cut where the rep pulls on the seam."""
    x,y,z = bind.T
    if shirt:
        region = (ramp((.045-abs(abs(x)-.197))/.020) * ramp((.050-abs(y-1.325))/.024)
                  * ramp((-.012-z)/.024))
        limit, steps, lateral = 1.91, 55, 1.
    else:
        inseam = ramp((.075-abs(x))/.038)*ramp((y-.745)/.060)*ramp((.951-y)/.063)
        seat = ramp((.15-abs(x))/.025)*ramp((y-.95)/.043)*ramp((1.052-y)/.024)
        region = np.maximum(inseam*ramp((z+.080)/.025),seat*ramp((-z-.015)/.024))
        limit, steps, lateral = 1.82, 300, .50
    edges = np.vstack([faces[:,[j,(j+1)%3]] for j in range(3)])
    edges = edges[(region[edges]>0).any(axis=1)]
    a,b = np.unique(np.sort(edges,axis=1),axis=0).T
    # Work in posed metres after skinning. Project onto the original grain
    # so a seam can't satisfy the length request by growing a sharp wrinkle.
    lengths = np.linalg.norm(keys[:,b]-keys[:,a],axis=2)
    if not np.all(np.isfinite(lengths) & (lengths > 0)):
        raise ValueError('Invalid edge in garment seam')
    # Resist shortening neighbouring edges as the new cloth spreads.
    desired = np.maximum(lengths.max(axis=0)/limit, .95*lengths[0])
    direction = (keys[0,b]-keys[0,a])/lengths[0,:,None]
    gain = region[:,None]*[lateral,1.,1.]
    n = len(bind)
    indices = np.r_[a,b]
    degree = np.bincount(indices,minlength=n)
    adj = coo_matrix((1./degree[indices],(indices,np.r_[b,a])),shape=(n,n)).tocsr()
    shift = np.zeros_like(bind)
    for _ in range(steps):
        along = np.sum((shift[b]-shift[a])*direction,axis=1)
        demand = desired-lengths[0]-along
        active = demand>0
        if not active.any():
            break
        u,v = a[active],b[active]
        push = demand[active,None]*direction[active]
        delta = np.zeros_like(shift)
        np.add.at(delta,u,-push)
        np.add.at(delta,v,push)
        count = np.bincount(np.r_[u,v],minlength=n)
        delta *= (.6/np.maximum(1,count+.15*degree))[:,None]
        delta += .02*(adj@shift-shift)
        shift += gain*(.5*delta+.5*(adj@delta))
    return shift


def panel_clearance(frames, surfaces, triangles):
    """Estimate the tightest support along the rep for each material point.

    The shortlist controls compliance only. Full unmasked triangle checks
    on the exported mesh remain independent of this construction estimate.
    """
    gap = np.full(frames.shape[1], np.inf)
    for points, surface in zip(frames, surfaces, strict=True):
        body = surface[triangles]
        _, near = cKDTree(body.mean(axis=1)).query(points, k=16)
        sample = np.repeat(points, near.shape[1], axis=0)
        closest = _point_triangle(sample, body[near.ravel()])
        distance = np.linalg.norm(sample-closest, axis=1).reshape(near.shape)
        gap = np.minimum(gap, distance.min(axis=1))
    if not np.all(np.isfinite(gap)):
        raise ValueError('Invalid shorts support')
    return gap


def balance_panel(bind, faces, matrix, frames, gap):
    """Distribute inseam tension over the thigh panels in posed metres."""
    x, y, _ = bind.T
    region = ramp((.155-abs(x))/.048)*ramp((.975-y)/.060)*ramp((y-.690)/.046)
    edges = np.vstack([faces[:, [i, (i+1)%3]] for i in range(3)])
    edges = edges[(region[edges]>0).any(axis=1)]
    u, v = np.unique(np.sort(edges, axis=1), axis=0).T
    original = frames[:, v]-frames[:, u]
    rest = np.linalg.norm(original[0], axis=1)
    if not np.all(np.isfinite(rest) & (rest>0)):
        raise ValueError('Collapsed standing panel')
    # A single weighted edge operator for all keys. Resist changes to
    # short stitches, with extra support where the body limits sliding.
    # Spread support over adjacent stitches to avoid isolated hard pins.
    w = np.clip(.007/rest, .4, 3.)
    rows = np.tile(np.arange(len(u)), 2)
    gradient = coo_matrix((np.r_[-w,w], (rows, np.r_[u,v])),
                          shape=(len(u),len(bind))).tocsr()
    support = smooth(matrix, (.002/np.maximum(.001,gap))**2, 3)
    anchor = .055 + support + 3*(1-region)**2
    solve = factorized((1.1*gradient.T@gradient + diags(anchor)).tocsc())

    def project(request):
        # Least squares for the requested edge vectors, with a penalty on
        # the displacement gradient and an anchor to the fitted drape.
        vectors = (request*w[None,:,None]).transpose(1,0,2).reshape(len(u),-1)
        result = solve(gradient.T@vectors).reshape(len(bind),len(frames),3).transpose(1,0,2)
        result[:,:,0] *= .24 + .76*ramp((abs(x)-.008)/.036)
        return result*region[None,:,None]

    shift = np.zeros_like(frames)
    # First fit a soft band around the standing lengths. Then redistribute
    # residual tension only. Pushing compressed edges apart in the second
    # pass can buckle the thin fold across the front of the thigh.
    for tension_only in (False, True):
        for _ in range(10):
            edge = original + shift[:,v] - shift[:,u]
            length = np.linalg.norm(edge, axis=2)
            if not np.all(np.isfinite(length) & (length>0)):
                raise ValueError('Invalid posed panel edge')
            if tension_only:
                excess = np.minimum(length,1.70*rest)/length - 1
                shift += .5*project(excess[:,:,None]*edge)
            else:
                scale = np.clip(length,.64*rest,1.35*rest)/length
                shift = project(scale[:,:,None]*edge-original)
    return shift


def cuff_axes(before, faces, matrix, tri, axes, lengths, panel):
    """Turn compressed material toward the shared tangent of the outer thigh."""
    # A single triangle's polar rotation can follow a kink in the support
    # surface. Use the surrounding drape, without averaging across the gap
    # between the legs. Freeze the result before solving for displacement.
    field = np.array([smooth(matrix,normals(q,faces),5)[tri].mean(axis=1) for q in before])
    normal = field.transpose(1,0,2)
    size = np.linalg.norm(normal,axis=-1,keepdims=True)
    if not np.all(np.isfinite(size) & (size>1e-10)):
        raise ValueError('Invalid cuff tangent field')
    normal = (normal/size)[:,:,None,:]
    blend = ramp((.90-lengths[:,:,1])/.38)*panel[tri].mean(axis=1)[:,None]
    plane = axes-blend[:,:,None,None]*(axes*normal).sum(axis=-1,keepdims=True)*normal
    # Recover an orthonormal pair without favouring either material axis.
    first, span, last = np.linalg.svd(plane,full_matrices=False)
    if not np.all(span>1e-8):
        raise ValueError('Collapsed cuff tangent plane')
    return first @ last


def distribute_cuff_strain(bind, faces, before, fitted, gap, matrix):
    """Share compression above both front hems without rolling the fold over.

    Work in the standing triangle's two material directions. Freeze their
    rotation on the posed panel *before* the lip settles. Following each
    iteration's rotation instead lets a compressed triangle gain length by
    buckling. The lip, lining, gusset and upper panel remain fixed.
    """
    x,y,z = bind.T
    region = (ramp((y-.663)/.019)*ramp((.820-y)/.055)*
              ramp((z-.012)/.024)*ramp((abs(x)-.006)/.018))
    tri = faces[region[faces].max(axis=1)>0]
    if not len(tri):
        return np.zeros_like(fitted)
    a,b,c = fitted[0,tri].transpose(1,0,2)
    area = np.linalg.norm(np.cross(b-a,c-a),axis=1)
    if not np.all(np.isfinite(area) & (area>0)):
        raise ValueError('Collapsed standing cuff panel')
    # Derivatives of the three barycentric coordinates in a local 2D
    # chart. Weight by area and a 10 mm stitch length to solve in metres.
    basis = np.linalg.qr(np.stack((b-a,c-a),axis=2))[1]
    grad = np.array([[-1.,-1.],[1.,0.],[0.,1.]]) @ np.linalg.inv(basis)
    scale = .010*np.sqrt(area/np.median(area))
    rows = np.arange(len(tri)*2).reshape(-1,2)
    indices = (np.broadcast_to(rows[:,None,:],grad.shape).ravel(),
               np.broadcast_to(tri[:,:,None],grad.shape).ravel())
    gradient = coo_matrix(((grad*scale[:,None,None]).ravel(),indices),
                          shape=(rows.size,len(bind))).tocsr()
    anchor = .15 + (.0035/np.maximum(gap,.0005))**2 + 5*(1-region)**2
    solve = factorized((gradient.T@gradient + diags(anchor)).tocsc())

    def derivatives(points):
        return gradient @ points.transpose(1,0,2).reshape(len(bind),-1)

    def charts(values):
        return values.reshape(len(tri),2,len(fitted),3).transpose(0,2,1,3)/scale[:,None,None,None]

    u, lengths, v = np.linalg.svd(charts(derivatives(before)),full_matrices=False)
    if not np.all(lengths>0):
        raise ValueError('Collapsed posed cuff panel')
    panel = ramp((abs(x)-.046)/.046)*ramp((z-.055)/.042)
    axes = cuff_axes(before,faces,matrix,tri,u@v,lengths,panel)
    initial = derivatives(fitted)
    current = initial
    for _ in range(5):
        # Project the symmetric in-plane stretch onto a soft target band.
        # One sparse solve reconciles the requests at shared vertices.
        strain = charts(current) @ axes.swapaxes(-1,-2)
        values, vectors = np.linalg.eigh((strain+strain.swapaxes(-1,-2))*.5)
        target = (vectors*np.clip(values,.76,1.70)[:,:,None,:]) @ vectors.swapaxes(-1,-2) @ axes
        wanted = (scale[:,None,None,None]*target).transpose(0,2,1,3).reshape(initial.shape)
        change = region[:,None]*solve(gradient.T@(wanted-initial))
        current = initial + gradient@change
    shift = change.reshape(len(bind),len(fitted),3).transpose(1,0,2)
    shift[0] = 0  # Standing is the material reference.
    return shift


def settle_cuffs(bind, matrix, start, ids, tuck, up):
    """Let the outer lip settle toward the thigh as the leg turns up."""
    width = np.linalg.norm(tuck, axis=1)
    if not np.all(np.isfinite(width) & (width>0)):
        raise ValueError('Invalid leg return width')
    # The world-up row of each skin operator measures how much of the
    # return points down. The underside and the narrow side seam stay free.
    load = ramp((np.einsum('tni,ni->tn',up,-tuck/width[:,None])-.10)/.86)
    # Retain some width through the diagonal from the roll to the facing.
    pull = .46*load
    uptake = pull*ramp((width-.004)/.013)
    lip = uptake[:,:,None]*tuck
    lip[:,:,1] += .006*pull
    # As the front folds inward, let the lip slide the same distance
    # down the leg in cut space. Otherwise the material bunches above
    # the binding. Fade before the narrow inseam and the rear return.
    x, _, z = bind[ids].T
    front = ramp((z-.032)/.050)*ramp((abs(x)-.038)/.035)
    lip[:,:,1] -= front*width*uptake
    # Diffuse the change into the shell, holding the sewn rim fixed at
    # its target. Fade out before the gusset. All keys share the same cut.
    field = np.zeros((len(bind),len(up)*3))
    field[ids] = lip.transpose(1,0,2).reshape(len(ids),-1)
    interior = matrix[:start]
    for _ in range(22):
        field[:start] = interior @ field
    field[:start] *= ramp((.760-bind[:start,1])/.062)[:,None]
    return field.reshape(len(bind),len(up),3).transpose(1,0,2)


def garment(data, shirt, clip, *, bind_only=False):
    """Fit a complete squat, or a single cut on the unanimated skeleton."""
    if bind_only and clip.tracks:
        raise ValueError('Expected unanimated garment reference')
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
        times = sorted(times + [.8, 1.075, 1.325, 1.575, 1.85, 1.925])
    if bind_only:
        times = [0.]
    variants, keys = [], []
    shorts_skin, supports = [], []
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
            # Bridge the dense pectoral relief with one smooth front panel.
            # Only move fabric outwards, keeping the sleeve pocket clear.
            cx,cy,cz = adjusted.T
            front = ramp((.158-abs(cx))/.042)*ramp((cz-.065)/.046)
            front *= ramp((cy-1.145)/.067)*ramp((1.361-cy)/.055)
            arc = .151-3.5*(abs(cx)-.052)**2-2.1*(cy-1.276)**2
            adjusted[:,2] += front*np.maximum(arc-cz,0)
        else:
            pose = np.einsum('nij,nj->ni', linear, cloth) + transform[:,:3,3]
            surface = posed_vertices(data,clip.world(time))
            shorts_skin.append(transform)
            supports.append(surface)
            refit = drape(p, pose, matrix, surface, data, operators)
            adjusted = cloth + np.linalg.solve(linear,(refit-pose)[:,:,None])[:,:,0]
        posed = np.einsum('nij,nj->ni', linear, adjusted) + transform[:,:3,3]
        if time == 0:
            cut_rest = posed
        elif not shirt:
            gusset = relax_seam(p, faces, matrix, cut_rest, posed, 'gusset')
            posed += gusset
            adjusted += np.linalg.solve(linear,gusset[:,:,None])[:,:,0]
        panel = back_panel(p,posed,matrix,operators[0,:3,3],shirt)
        if time > 0:
            zone = 'underarm' if shirt else 'shorts'
            panel += relax_seam(variants[0], faces, matrix, rest, posed+panel, zone)
            if not shirt:
                # Lift the anterior waistband under the rising tee. This is
                # world up in the flexed pose, before inverting the skin.
                panel[:,1] += .012*band*ramp((time-1.2)/.6)
        adjusted += np.linalg.solve(linear,panel[:,:,None])[:,:,0]
        if time == 0:
            rest = posed + panel
            standing_linear = linear
            if not shirt:
                band = ramp((adjusted[:,1]-.966)/.078)*ramp((adjusted[:,2]+.005)/.065)
        variants.append(adjusted)
        keys.append(np.einsum('nij,nj->ni',linear,adjusted)+transform[:,:3,3])
    # Use every fitted key to cut the standing seam. Release the extra
    # length before the tightest fold, preserving the deeper poses.
    reserve = seam_allowance(variants[0],faces,np.array(keys),shirt)
    local = np.linalg.solve(standing_linear,reserve[:,:,None])[:,:,0]
    for t,variant in zip(times,variants,strict=True):
        variant += (1-ramp((t-.1)/1.10))*local
    border = np.arange(len(p)) >= start
    if shirt:
        sleeves = np.flatnonzero(border & (y>1.14) & (y<=1.39))
        out = np.column_stack((.58*np.sign(x[sleeves]),np.full(len(sleeves),-.815),np.zeros(len(sleeves))))
        width = .0003+.006*ramp((ax[sleeves]-.270)/.044)
        # Allow extra fabric on the front where the lifted arm opens the cuff.
        front = ramp((z[sleeves]-.03)/.028)*ramp((ax[sleeves]-.26)/.022)
        width += .0038*front*ramp((.316-ax[sleeves])/.022)
        inside = -direction[sleeves]*width[:,None]
        turns = [.001*out+.08*inside, .0014*out+.24*inside, inside]
        # Roll just past the lip before turning up the inside of the sleeve.
        # The front facing follows the arm. Fade into a narrow return at
        # the back and in the very tight fold against the ribs.
        start = variants[0][sleeves]+inside
        blend = ramp((start[:,2]-.025)/.018)*ramp((.326-abs(start[:,0]))/.025)
        use = blend>0
        rows = facing_rows(data,clip,variants,times,joints,weights,sleeves[use],
                           start[use],direction[sleeves[use]],-.018*out[use],
                           (-.12,.12,.36,.65,1.),.00050)
        for j,row in enumerate(rows):
            tip = inside-.00015*(j+1)*out
            target = np.broadcast_to(tip,(len(times),*tip.shape)).copy()
            target[:,use] += blend[use,None]*(row-tip[use])
            turns.append(target)
        variants, faces, joints, weights, edge, uv = turn_edge(
            variants, faces, joints, weights, edge, sleeves, turns, uv, top=.52)
        ids = np.flatnonzero(border & (y>1.39))
        up = np.array([0.,1.,0.])
        inward = ([0.,0.,.025] - variants[0][ids])*[1.,0.,1.]
        inward /= np.linalg.norm(inward,axis=1)[:,None]
        rings = [.0016*up+.0016*inward, .002*up+.0027*inward, .0017*up+.0035*inward]
        # Follow the shoulder slope, turning down at the front of the neck.
        # Keep the facing short over the ridge where the shoulder folds.
        start = variants[0][ids]+rings[-1]
        n = direction[ids]
        along = -inward-n*np.sum(-inward*n,axis=1)[:,None]
        along /= np.linalg.norm(along,axis=1)[:,None]
        shoulder = ramp((abs(start[:,0])-.048)/.032)
        reach = .028-shoulder*(.023-.014*ramp((start[:,2]-.002)/.014))
        gap = .00085+(.0016-.0008*ramp((start[:,2]-.011)/.008))*shoulder
        front = ramp((start[:,2]-.038)/.030)
        along = along*(1-front[:,None])-up*front[:,None]
        reach = reach*(1-front)+.008*front
        gap = gap*(1-front)+.00038*front
        fractions = (0.,.2,.4,.6,.8,1.)
        rings.extend(facing_rows(data,clip,variants,times,joints,weights,ids,
                                 start,n,reach[:,None]*along,fractions,gap[:,None]))
    else:
        # A turned-under hem and close inner thigh band. Fit the return
        # to the actual clipped section of each thigh, not its bounding box.
        interior = start
        ids = np.flatnonzero(border & (y<.70))
        # A shallow arch at the outside seam. Carry the whole facing up
        # with the opening and allow for the increasing thigh radius.
        rise = .022*ramp((.78-y)/.117)*ramp((ax-.110)/.044)*np.exp(-((z-.016)/.044)**2)
        target = smooth(matrix,p,7)[ids] + .0035*direction[ids]
        target[:,0] += .28*rise[ids]*np.sign(x[ids])
        tuck = target - variants[0][ids]
        down = np.array([0.,-1.,0.])
        # Retain the longer sightline guard inside the legs. Taper it where
        # it would otherwise hang below the outside and rear of the cuff.
        lining = .003+.009*ramp((.086-ax[ids])/.044)
        # Roll the lip into a recessed facing. Leave the inside guard at
        # its original height to block oblique views through the opening.
        recess = .009*ramp((np.linalg.norm(tuck,axis=1)-.004)/.016)[:,None]
        rings = [.0017*down+.04*tuck, .0024*down+.13*tuck, .0022*down+.24*tuck,
                 .64*tuck-recess*down*.65, .84*tuck-recess*down,
                 .90*tuck-recess*down*.7, .95*tuck+.002*down, .95*tuck+lining[:,None]*down]
        for variant in variants:
            variant[:,1] += rise
        start = variants[0][ids]+rings[-1]
        n = direction[ids]*[1.,0.,1.]
        n /= np.linalg.norm(n,axis=1)[:,None]
        # The inner return needs to reach past the tangent of the flexed
        # thigh. Keep the shorter outer return clear of the hand and seat.
        travel = .019+.045*ramp((.163-ax[ids])/.034)*ramp((z[ids]+.052)/.04)
        travel += .032*ramp((.102-ax[ids])/.022)*ramp((z[ids]+.058)/.025)
        rings.extend(facing_rows(data,clip,variants,times,joints,weights,ids,
                                 start,n,-travel[:,None]*down,
                                 (0.,.10,.23,.38,.57,.78,1.),.00085))
        if not bind_only:
            skin = np.asarray(shorts_skin)
            linear = skin[:,:,:3,:3]
            frames = np.einsum('tnij,tnj->tni',linear,variants) + skin[:,:,:3,3]
            gap = panel_clearance(frames,supports,data['tri'])
            shift = balance_panel(p,faces,matrix,frames,gap)
            settle = settle_cuffs(p,matrix,interior,ids,tuck,linear[:,ids,1])
            fitted = frames + shift + np.einsum('tnij,tnj->tni',linear,settle)
            shift += distribute_cuff_strain(p,faces,frames,fitted,gap,matrix)
            local = np.linalg.solve(linear,shift[...,None])[...,0]
            moved = shift + np.einsum('tnij,tnj->tni',linear,settle)
            if not np.all(np.linalg.norm(moved,axis=2) <= .015):
                raise ValueError('Shorts correction exceeds 15 mm')
            def area_vectors(points):
                a,b,c = points[:,faces].transpose(2,0,1,3)
                return np.cross(b-a,c-a)
            before, after = area_vectors(frames), area_vectors(frames+moved)
            if not np.all(np.sum(before*after,axis=2)>0):
                raise ValueError('Reversed shorts panel')
            for i, variant in enumerate(variants):
                variant += local[i] + settle[i]
            # Ring offsets are relative to the moving lip. Absorb the
            # motion across its roll and leave the inner facing in place.
            for i, fraction in enumerate((.04,.13,.24,.64,.84,.90)):
                rings[i] = rings[i] - fraction*settle[:,ids]
            for i in range(6,len(rings)):
                rings[i] = rings[i] - settle[:,ids]
    variants, faces, joints, weights, edge, uv = turn_edge(
        variants, faces, joints, weights, edge, ids, rings, uv, single=shirt)
    if shirt:
        shorten_diagonals(variants[0],faces,uv,len(ids),len(fractions)-1)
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
