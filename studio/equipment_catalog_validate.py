"""Independent catalog geometry/metadata/hash gate; no animation generation."""
import json
from pathlib import Path
import sys
import numpy as np
from equipment_catalog import ROOT, OUT, sha, validate_catalog
sys.path.insert(0,str(ROOT/'pipeline'))
from qa_glb import Clip
from heatsy_gltf import load, accessor


def contact_distance(kind, positions):
    """Nominal analytical surfaces of the unchanged procedural handles."""
    p=np.asarray(positions,float)
    if kind=='kettlebell':
        return abs(np.sqrt((np.linalg.norm(p[:,:2],axis=1)-.062)**2+p[:,2]**2)-.014)
    return abs(np.linalg.norm(p[:,1:],axis=1)-(.017 if kind=='dumbbell' else .014))


def measure_geometry(path, item):
    """Measure the actual exported world-space vertices and nominal handle targets."""
    gltf, blob = load(path)
    if gltf.get('animations') or gltf.get('skins'):
        raise ValueError('Standalone asset must have no animation or character')
    world = Clip(gltf, blob).world(0)
    points = []
    for index, node in enumerate(gltf['nodes']):
        if 'matrix' in node:
            raise ValueError('Static matrix nodes require explicit decoder support')
        if 'mesh' not in node:
            continue
        for primitive in gltf['meshes'][node['mesh']]['primitives']:
            vertices = accessor(gltf, blob, primitive['attributes']['POSITION'])
            if not np.isfinite(vertices).all():
                raise ValueError('Nonfinite equipment vertex')
            points.append((np.c_[vertices, np.ones(len(vertices))] @ np.array(world[index]).T)[:, :3])
    points = np.concatenate(points)
    lo, hi = points.min(axis=0), points.max(axis=0)
    dimensions = item['dimensions']
    expected = [dimensions[key] for key in ('length', 'height', 'width')]
    np.testing.assert_allclose(hi - lo, expected, atol=1e-5)
    gaps = contact_distance(item['id'], [contact['position'] for contact in item['contactPoints']])
    if not np.isfinite(gaps).all() or max(gaps) >= 1e-6:
        raise ValueError('Nominal contact is outside the generator handle surface')
    return dict(bounds=dict(min=lo.tolist(), max=hi.tolist()), vertex_count=len(points),
                bounds_error_m=float(np.max(abs(hi-lo-expected))), nominal_contact_error_m=float(max(gaps)))


def main():
    report_path=OUT/'catalog-validation.json'
    report_path.write_text(json.dumps(dict(status='BUILDING')))
    try:
        catalog=json.loads((OUT/'catalog.json').read_text());validate_catalog(catalog)
        records=[]
        for item in catalog['items']:
            path=OUT/item['geometry']
            assert sha(path)==item['sha256']
            assert sha(OUT/item['thumbnail'])==item['thumbnailSha256']
            assert sha(ROOT/item['provenance']['sourcePath'])==item['provenance']['generatorSha256']
            assert (OUT/item['provenance']['licensePath']).read_bytes()==(ROOT/'LICENSE').read_bytes()
            validation=json.loads(Path(str(path)+'.gltf.json').read_text())
            assert validation['status']=='PASS' and validation['glb_sha256']==sha(path)
            assert validation['issues']['numErrors']==0 and not validation['issues'].get('truncated')
            measured=measure_geometry(path,item)
            for key in ('min','max'):
                np.testing.assert_allclose(measured['bounds'][key],item['bounds'][key],atol=1e-6)
            records.append(dict(id=item['id'],sha256=sha(path),bounds_error_m=measured['bounds_error_m'],
                                nominal_contact_error_m=measured['nominal_contact_error_m'],bytes=path.stat().st_size,thumbnail_bytes=(OUT/item['thumbnail']).stat().st_size))
        report=dict(status='PASS',catalog_sha256=sha(OUT/'catalog.json'),items=records,
                    scope='Static geometry, dimensions, nominal analytic contact targets and provenance; no equipment technique approval')
        report_path.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    except Exception as exc:
        report_path.write_text(json.dumps(dict(status='FAIL',error=str(exc)),indent=2));raise


if __name__=='__main__':main()
