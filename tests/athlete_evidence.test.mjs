import assert from 'node:assert/strict';
import {test} from 'node:test';
import {checkFabric} from '../studio/athlete_evidence.js';

// Synthetic measurements keep the negative cases independent of private art.
function reports() {
  const model = 'a'.repeat(64);
  const garments = ['Training tee','Gym shorts'].map((name,i) =>
    ({name, welded:50+i, triangles:75+i, rim_vertices:10+i}));
  const record = {model:{sha256:model}, garments};
  const quality = {model, garments:garments.map(g => ({
    mesh:g.name, welded:g.welded, triangles:g.triangles, boundary_edges:g.rim_vertices,
    uv_collapsed:0, uv_reverse_winding:0,
    samples:Array.from({length:97},(_,k) => ({seconds:k/24,min_area_mm2:.1}))
  }))};
  const screens = {model,samples:[]};
  for (const view of ['chest','back-print']) {
    for (const width of [960,320]) {
      for (let k=0;k<=96;k++) {
        if (width === 960 || [0,30,48,66,96].includes(k))
          screens.samples.push({view,width,time:k/24,min_right_px:10,min_down_px:10,
            min_border_px:2,upright:.9,mirrored:.4,flipped:.1});
      }
    }
  }
  return [record, quality, screens];
}

test('both prints and welded garments must belong to the same measured model', () => {
  assert.doesNotThrow(() => checkFabric(...reports()));
  for (const i of [1,2]) {
    const args = reports();
    args[i].model = 'b'.repeat(64);
    assert.throws(() => checkFabric(...args), /Wrong garment/);
  }
});

test('a correct model hash cannot excuse a collapsed, reversed or incomplete garment', () => {
  for (const damage of [
    g => g.uv_reverse_winding++, g => g.uv_collapsed++, g => g.boundary_edges--,
    g => g.welded--, g => g.triangles--, g => g.samples.pop(),
    g => {g.samples[32] = g.samples[31]}, g => {g.samples[1].min_area_mm2 = 0}
  ]) {
    const args = reports();
    damage(args[1].garments[1]);
    assert.throws(() => checkFabric(...args),/Gym shorts surface/);
  }
});

test('partial, clipped and mirrored shirt views fail at either resolution', () => {
  for (const view of ['chest','back-print']) for (const width of [960,320]) {
    for (const change of [{time:0},{min_border_px:-1},{min_right_px:0},{min_down_px:0},
      {flipped:.95},{mirrored:.9},{upright:null}]) {
      const args = reports();
      const rows = args[2].samples;
      Object.assign(rows.find(r => r.view === view && r.width === width && r.time === 2),change);
      assert.throws(() => checkFabric(...args), /shirt print/);
    }
  }
});
