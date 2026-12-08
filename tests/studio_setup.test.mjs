import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {verifySetup} from '../studio/review/setup-manifest.js';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const pinPaths = (await Promise.all(['reviewed-files', 'setup-files'].map(async name =>
  Object.keys(JSON.parse(await readFile('studio/review/' + name + '.json', 'utf8')))))).flat();
const body = 'outputs/bodyweight/';
const model = body + 'squat-technical.glb';
const motion = 'motions/synthetic/squat.json';
const recipe = 'studio/squat.json';

// Independent, in-memory build. The tests also run without the ignored outputs.
function fixture() {
  const files = new Map(pinPaths.map(path => [path, 'fixture ' + path]));
  const digestOf = path => hash(files.get(path));
  function record(path, value) { files.set(path, JSON.stringify(value)); }
  record(recipe, {id:'squat-technical', technical_preview:true, equipment:'None', mocap:'synthetic/squat.json'});
  record(body + 'validation.json', {technical_pass:true, public_ready:false, movement_approved:false,
    appearance_approved:false, glb_sha256:digestOf(model)});
  record(body + 'provenance.json', {glb_sha256:digestOf(model), input_sha256:{
    [motion]:digestOf(motion), [recipe]:digestOf(recipe)}, public_ready:false});
  record(body + 'preview.json', {status:'PASS', glb_sha256:digestOf(model), views:['front','side']});
  record(body + 'bundle.json', {local_only:true, files:Object.fromEntries(
    ['squat-technical.glb','front.mp4','side.mp4'].map(name => [name, {sha256:digestOf(body + name)}]))});
  const pins = Object.fromEntries([...files].map(([path, bytes]) => [path, hash(bytes)]));
  const read = async path => files.has(path) ? new Response(files.get(path)) : new Response(null, {status:404});
  const run = (camera = 'front', rate = 1) => verifySetup('squat-technical', camera, rate, pins, read);
  return {files, pins, run};
}

test('a setup revision covers camera, speed and checked evidence, and can be reproduced', async () => {
  const {run} = fixture();
  const front = await run(), slow = await run('front', 0.5), side = await run('side');
  assert.deepEqual((await run()).manifest, front.manifest);
  assert.notEqual(front.manifest.revision, slow.manifest.revision);
  assert.notEqual(front.manifest.revision, side.manifest.revision);
  for (const {manifest, preview} of [front, slow, side]) {
    const {revision, ...content} = manifest;
    assert.equal(hash(JSON.stringify(content)), revision);
    assert.equal(hash(new Uint8Array(await preview.arrayBuffer())), manifest.presentation.previewSha256);
    assert.equal(manifest.presentation.previewPath, body + manifest.presentation.camera + '.mp4');
    assert.equal(manifest.publicReady, false);
  }
});

test('missing attribution, stale video and absent notice fingerprints all block creation', async () => {
  const {files, pins, run} = fixture();
  files.delete(body + 'ATTRIBUTION.md');
  files.set(body + 'side.mp4', 'replacement');
  delete pins[body + 'licenses/MPFB-ASSETS-CC0.md'];
  await assert.rejects(run('side'), error =>
    error.message.includes('ATTRIBUTION.md · unavailable') &&
    error.message.includes('side.mp4 · changed') &&
    error.message.includes('MPFB-ASSETS-CC0.md · unverified'));
});

test('a newly fingerprinted record cannot join another proof, camera or approval gate', async () => {
  for (const [path, change] of [
    [recipe, r => { r.id = 'air-squat'; }],
    [body + 'bundle.json', r => { r.files['front.mp4'] = r.files['side.mp4']; }],
    [body + 'preview.json', r => { r.glb_sha256 = 'different model'; }],
    [body + 'provenance.json', r => { r.input_sha256[motion] = 'different motion'; }],
    [body + 'validation.json', r => { r.appearance_approved = true; }],
  ]) {
    const {files, pins, run} = fixture();
    const record = JSON.parse(files.get(path));
    change(record);
    files.set(path, JSON.stringify(record));
    pins[path] = hash(files.get(path));
    await assert.rejects(run(), error => error.message.includes(path));
  }
});

test('unsupported equipment, research IDs, cameras and speeds cannot become setups', async () => {
  const read = () => assert.fail('Unsupported selection attempted to load evidence');
  for (const args of [['kettlebell','front',1], ['air-squat','front',1], ['vertical-dumbbell-shaft','side',1],
    ['squat-technical','constructor',1], ['squat-technical','front',2]]) {
    await assert.rejects(verifySetup(...args, {}, read), /Choose/);
  }
});
