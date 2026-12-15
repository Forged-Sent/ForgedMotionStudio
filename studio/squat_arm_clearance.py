"""Check sampled distal-arm separation on one exported, unloaded MPFB squat."""
import argparse
import json
from pathlib import Path

import numpy as np

from hand_capabilities_validate import Clip, body, load, posed_vertices, sha
from hand_contact_geometry import closest_surface


# The cell size controls the tightness of the broad phase. Every assigned face
# participates, including triangles which extend outside the rest-space cell.
CELL_M = .04
REFINE_M = .003
DISTAL = ('lowerarm', 'wrist', 'metacarpal', 'finger')
ARM = ('upperarm',) + DISTAL


class Region:
    def __init__(self, data, included):
        attrs = data['attributes']
        joint_mask = np.array([included(name) for name in data['names']])
        weights = (attrs['WEIGHTS_0'] * joint_mask[attrs['JOINTS_0']]).sum(axis=1)
        faces = np.flatnonzero(weights[data['tri']].mean(axis=1) > .5)
        if not len(faces):
            raise ValueError('Missing influence-defined triangle region')
        centers = attrs['POSITION'][data['tri'][faces]].mean(axis=1)
        cells = np.floor(centers / CELL_M).astype(int)
        _, groups = np.unique(cells, axis=0, return_inverse=True)
        order = np.argsort(groups, kind='stable')
        self.faces = faces[order]
        self.starts = np.r_[0, np.flatnonzero(np.diff(groups[order])) + 1]
        self.ends = np.r_[self.starts[1:], len(faces)]

    def boxes(self, triangles):
        selected = triangles[self.faces]
        return (np.minimum.reduceat(selected.min(axis=1), self.starts),
                np.maximum.reduceat(selected.max(axis=1), self.starts))

    def group_faces(self, group):
        return self.faces[self.starts[group]:self.ends[group]]


def clearance(triangles, left, right, box_a, box_b):
    """AABB distances lower-bound triangle gaps, including edge/face contact."""
    lo_a, hi_a = box_a
    lo_b, hi_b = box_b
    # Gap between each pair of closed boxes. Taking the min over the whole
    # Cartesian product covers every triangle pair across the two regions.
    squared = np.zeros((len(lo_a), len(lo_b)))
    for axis in range(3):
        forward = lo_a[:, None, axis] - hi_b[None, :, axis]
        reverse = lo_b[None, :, axis] - hi_a[:, None, axis]
        squared += np.maximum(np.maximum(forward, reverse), 0.) ** 2
    near = squared <= REFINE_M ** 2
    best = float(np.sqrt(squared.min(where=~near, initial=np.inf)))
    witness = None
    for a, b in zip(*near.nonzero()):
        if np.sqrt(squared[a, b]) >= best:
            continue
        faces_a, faces_b = left.group_faces(a), right.group_faces(b)
        result = closest_surface(triangles[faces_a], triangles[faces_b])
        if result['gap_m'] < best:
            best = result['gap_m']
            witness = [int(faces_a[result['hand_face_index']]),
                       int(faces_b[result['equipment_face_index']])]
            if best == 0.:
                break
    if not np.isfinite(best):
        raise ValueError('Missing finite clearance')
    # If a narrow-phase result wins, all other pairs have that gap or a
    # certified bound >= it, so the winning distance is exact at this sample.
    return dict(lower_bound_m=best, exact_triangle_pair=witness)


def measure(path):
    digest = sha(path)
    gltf, blob = load(path)
    if sum('mesh' in n for n in gltf['nodes']) != 1:
        raise ValueError('Expected one renderable MPFB body and no equipment')
    if any('matrix' in n for n in gltf['nodes']):
        raise ValueError('Expected TRS nodes for the MPFB animation sampler')
    if len(gltf.get('animations', [])) != 1:
        raise ValueError('Expected exactly one animation')
    if any(ch['target']['path'] not in ('rotation', 'scale', 'translation')
           for ch in gltf['animations'][0]['channels']):
        raise ValueError('Expected skeletal animation only')
    data = body(gltf, blob)
    if 'WEIGHTS_1' in data['attributes'] or any(
            p.get('targets') for m in gltf['meshes'] for p in m['primitives']):
        raise ValueError('Unsupported extra skin influences or morph targets')
    clip = Clip(gltf, blob)
    if not clip.tracks or not (np.isfinite(clip.duration) and clip.duration > 0):
        raise ValueError('Missing animated interval')
    keys = {0.}
    for tracks in clip.tracks.values():
        for times, _, interpolation in tracks.values():
            if interpolation not in ('STEP', 'LINEAR'):
                raise ValueError('Unsupported animation interpolation')
            if not np.isfinite(times).all() or times[0] < 0 or np.any(np.diff(times) <= 0):
                raise ValueError('Expected finite, strictly increasing key times')
            keys.update(times)
    key_times = np.array(sorted(keys))
    times = np.sort(np.r_[key_times, (key_times[:-1] + key_times[1:]) / 2])
    regions = {side: Region(data, lambda name: name.startswith(DISTAL) and
                            name.endswith('.' + side)) for side in ('L', 'R')}
    regions['body'] = Region(data, lambda name: not name.startswith(ARM))
    pairs = [('L', 'body'), ('R', 'body'), ('L', 'R')]
    summary = {}
    for index, time in enumerate(times):
        vertices = posed_vertices(data, clip.world(time))
        triangles = vertices[data['tri']]
        boxes = {key: r.boxes(triangles) for key, r in regions.items()}
        for a, b in pairs:
            key = a + '_vs_' + b
            sample = clearance(triangles, regions[a], regions[b], boxes[a], boxes[b])
            if key not in summary or sample['lower_bound_m'] < summary[key]['lower_bound_m']:
                summary[key] = dict(**sample, time_s=float(time), sample_index=index)
    if sha(path) != digest:
        raise ValueError('GLB changed during clearance measurement')
    return dict(glb_sha256=digest, tool_sha256=sha(__file__),
                samples=len(times), sampling='Every exported key plus its interval midpoint, from time zero through the endpoint.',
                duration_s=float(clip.duration), triangles={k: len(r.faces) for k, r in regions.items()},
                selection='Faces with mean three-vertex total influence > 0.5. Distal sets use lowerarm, wrist, metacarpal and finger joints on each side. Body includes every joint except upperarm and distal joints, including the legs, torso, shoulder girdle and head.',
                method='Minimum Euclidean distance between posed triangle-group AABBs. Group pairs within 3 mm use the triangle-surface narrow phase. An exact_triangle_pair gives the two exported primitive face indices when the narrow phase determines the minimum.',
                scope='Positive lower bounds certify surface separation for the selected faces at the sampled times. Zero indicates touching or intersection. The unsigned distances do not measure penetration depth or test containment. Upper arm interior, cut boundaries and times between samples remain outside the screen.',
                measurements=summary, sampled_surfaces_separated=all(m['lower_bound_m'] > 0 for m in summary.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb', type=Path)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    if args.report.suffix.lower() != '.json' or args.report.resolve() == args.glb.resolve():
        parser.error('Expected a separate JSON report path')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(dict(sampled_surfaces_separated=False, status='MEASURING')))
    report = measure(args.glb)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(report['measurements'], indent=2))
    return 0 if report['sampled_surfaces_separated'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
