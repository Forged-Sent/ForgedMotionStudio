import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {readFile} from 'node:fs/promises';
import {examples, outputPaths} from '../studio/review/catalog.js';
import {makePacket} from '../studio/review/packet.js';
import {timedRecipe} from '../studio/squat_build_controls.js';

test('timed recovery selects the generating recipe for every supported build ID', () => {
  const generated = execFileSync('python', ['-c', `
import json, sys
sys.path.insert(0, 'studio')
from squat_timing import ARM_PATHS, DURATIONS, build_id, recipe_for
print(json.dumps([[build_id(recipe_for(s, a)), s, a] for a in ARM_PATHS for s in DURATIONS]))
`], {encoding: 'utf8'});
  for (const [id, seconds, armPath] of JSON.parse(generated)) {
    assert.deepEqual(timedRecipe(id), {duration_s: seconds, arm_path: armPath});
  }
  assert.throws(() => timedRecipe('0'.repeat(64)), /Unknown timed build ID/);
});

const pins = JSON.parse(await readFile('studio/review/reviewed-files.json', 'utf8'));
const digest = value => createHash('sha256').update(value).digest('hex');
function fixture(item) {
  const files = new Map([item.source, ...outputPaths(item)].map(path => [path, path]));
  const modelHash = digest(item.model);
  const record = item.kind === 'Equipment' ? {status:'PASS', items:[{id:item.id, sha256:modelHash}]}
    : {technical_pass:true, public_ready:false, glb_sha256:modelHash};
  files.set(item.report, JSON.stringify(record));
  const expected = Object.fromEntries([...files].map(([path, bytes]) => [path, digest(bytes)]));
  const read = async path => files.has(path) ? new Response(files.get(path)) : new Response(null, {status:404});
  return {files, expected, packet: () => makePacket(item, expected, read)};
}

test('every example identifies tracked notes and pinned, local-only review files', async () => {
  const paths = new Set();
  assert.equal(new Set(examples.map(item => item.id)).size, examples.length);
  for (const item of examples) {
    await Promise.all([item.notes, item.reference].map(path => readFile(path)));
    for (const path of [item.source, ...outputPaths(item)]) {
      assert.match(path, /^(outputs\/(bodyweight|equipment-library)|motions\/synthetic|pipeline)\/[\w.-]+$/);
      assert.match(pins[path], /^[0-9a-f]{64}$/);
      paths.add(path);
    }
    const packet = await fixture(item).packet();
    assert.match(packet.statuses.technical, /^PASS/);
    assert.equal(packet.publicReady, false);
    assert.equal(packet.statuses.human, 'Unapproved');
    assert.equal(packet.variationId, item.kind === 'Exercise' ? item.id : null);
  }
  assert.deepEqual(paths, new Set(Object.keys(pins)));
});

test('missing preview, changed GLB or changed source downgrades the local packet', async () => {
  const item = examples[0];
  for (const path of [item.previewFiles[0], item.model, item.source]) {
    const sample = fixture(item);
    if (path === item.previewFiles[0]) sample.files.delete(path);
    else sample.files.set(path, 'changed');
    const packet = await sample.packet();
    assert.equal(packet.statuses.technical, 'NOT VERIFIED');
    assert.equal(packet.statuses.movement, 'Unapproved');
    const file = [packet.source, ...packet.outputs].find(f => f.path === path);
    assert.equal(file.state, sample.files.has(path) ? 'changed' : 'unavailable');
  }
});

test('even a pinned report must pass for this output and equipment identity', async () => {
  for (const item of [examples[0], examples.find(e => e.id === 'barbell')]) {
    for (const record of ['{}', '{', JSON.stringify({technical_pass:true, public_ready:false, glb_sha256:'other'}),
      JSON.stringify({status:'PASS', items:[{id:'other', sha256:digest(item.model)}]})]) {
      const sample = fixture(item);
      sample.files.set(item.report, record);
      sample.expected[item.report] = digest(record);
      assert.equal((await sample.packet()).statuses.technical, 'NOT VERIFIED');
    }
  }
});

test('a packet can reopen and recheck one selection after partial restoration', async () => {
  const item = examples[0];
  const sample = fixture(item);
  const complete = await sample.packet();
  assert.deepEqual(complete, await sample.packet());
  assert.equal(complete.reviewPage, 'studio/review/?item=' + item.id);
  assert.equal(complete.fingerprintManifest, 'studio/review/reviewed-files.json');
  assert.equal(complete.rightsStatus, 'Unreviewed for public use');
  assert.deepEqual(complete.affectedFiles, []);
  assert.equal(complete.recovery, null);
  sample.files.set(item.model, 'regenerated');
  sample.files.delete(item.previewFiles[1]);
  const incomplete = await sample.packet();
  assert.deepEqual(incomplete.affectedFiles, [
    {path:item.model, state:'changed'}, {path:item.previewFiles[1], state:'unavailable'},
  ]);
  assert.match(incomplete.recovery, /new technical review/);
  sample.files.set(item.previewFiles[1], item.previewFiles[1]);
  assert.equal((await sample.packet()).statuses.technical, 'NOT VERIFIED');
  sample.files.set(item.model, item.model);
  assert.deepEqual(await sample.packet(), complete);
});

test('the packet checks the generated metadata the 3D viewer consumes', async () => {
  for (const item of examples.filter(entry => entry.detailFiles.length)) {
    for (const path of item.detailFiles) {
      const sample = fixture(item);
      sample.files.delete(path);
      const packet = await sample.packet();
      assert.deepEqual(packet.affectedFiles, [{path, state:'unavailable'}]);
      assert.equal(packet.statuses.technical, 'NOT VERIFIED');
    }
  }
});

test('a missing fingerprint keeps the observed digest and exports an explicit unknown expectation', async () => {
  const item = examples[0];
  const sample = fixture(item);
  delete sample.expected[item.source];
  const packet = JSON.parse(JSON.stringify(await sample.packet()));
  assert.equal(packet.statuses.technical, 'NOT VERIFIED');
  assert.equal(packet.source.expectedSha256, null);
  assert.equal(packet.source.sha256, digest(item.source));
  assert.equal(packet.source.state, 'unverified');
});
