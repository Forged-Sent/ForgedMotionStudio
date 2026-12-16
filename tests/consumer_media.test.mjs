import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {test} from 'node:test';
import {checkedFilm} from '../studio/consumer_media.js';

const key = ['Goblet Squat', 'Bodyweight Only'];
const hash = data => createHash('sha256').update(data).digest('hex');

// Synthetic spans test the offline reader separately from Python ZIP validation.
function fixture() {
  const data = Buffer.from('manifestmovieposterGLBnotice');
  const members = [
    ['manifest', 'application/json', 0, 8], ['video', 'video/mp4', 8, 5],
    ['poster', 'image/png', 13, 6], ['model', 'model/gltf-binary', 19, 3],
    ['license', 'text/plain', 22, 6]
  ].map(([role, mime, start, bytes]) => ({
    role, mime, start, bytes, sha256:hash(data.subarray(start, start + bytes))
  }));
  const binding = {movementId:key[0], equipment:key[1], variation_id:'air-squat', mapping:'candidate'};
  const request = {variation_id:'air-squat', parameters:{duration_s:4}};
  const presentation = {fps:30, codec:'h264', duration_s:4, frames:120, loop_policy:'play_once'};
  const film = {binding, request, presentation, status:'TECHNICAL_PREVIEW', public_ready:false,
    bundle:{bytes:data.length, sha256:hash(data)}, manifest_sha256:members[0].sha256};
  const review = {public_ready:false, technical:'PASS', movement:'unapproved', anatomy:'unapproved',
    redistribution:'unreviewed', movement_approved:false, appearance_approved:false,
    anatomy_approved:false, safety_approved:false, artwork_approved:false, redistribution_approved:false};
  return {file:new File([data], 'renamed.zip'), plan:{film, members, review}, data};
}

test('only the verified MP4 and poster become playable blobs', async () => {
  const {file,plan} = fixture();
  const media = await checkedFilm(file, plan, ...key);
  assert.deepEqual(Object.keys(media), ['video','poster']);
  assert.equal(media.video.type, 'video/mp4');
  assert.equal(await media.video.text(), 'movie');
  assert.equal(media.poster.type, 'image/png');
  assert.equal(await media.poster.text(), 'poster');
});

test('an unsupported key, promotion or altered clock cannot open the file', async () => {
  const {file,plan} = fixture();
  for (const wrong of [['Bodyweight Squat', key[1]], [key[0], 'Dumbbells Only'], ['Push-Up', key[1]]])
    await assert.rejects(checkedFilm(file, plan, ...wrong), /unavailable/);
  for (const change of [
    p => p.film.binding.mapping = 'confirmed', p => p.film.public_ready = true,
    p => p.film.status = 'APPROVED', p => p.film.request.variation_id = 'other',
    p => p.film.presentation.fps = 25, p => p.film.presentation.loop_policy = 'repeat',
    p => p.film.presentation.frames++, p => p.review.movement_approved = 0,
    p => p.review.artwork_approved = true, p => delete p.review.redistribution_approved,
    p => p.review.appearance_approved = true, p => p.review.technical = 'BLOCKED'
  ]) {
    const bad = structuredClone(plan);
    change(bad);
    await assert.rejects(checkedFilm(file, bad, ...key));
  }
});

test('a matching whole-file hash does not bypass manifest, model and notice checks', async () => {
  const {plan, data} = fixture();
  for (const {start} of plan.members) {
    const changed = Buffer.from(data);
    changed[start] ^= 1;
    const bad = structuredClone(plan);
    bad.film.bundle.sha256 = hash(changed);
    await assert.rejects(checkedFilm(new Blob([changed]), bad, ...key), /differs/);
  }
  const missing = structuredClone(plan);
  missing.members.splice(0,1);
  await assert.rejects(checkedFilm(new Blob([data]), missing, ...key), /Incomplete/);
  const stale = structuredClone(plan);
  stale.film.manifest_sha256 = '0'.repeat(64);
  await assert.rejects(checkedFilm(new Blob([data]), stale, ...key), /Incomplete/);
});

test('size and fingerprint checks precede decoding and consume only one snapshot', async () => {
  const {file,plan,data} = fixture();
  let reads = 0;
  const input = {size:file.size, arrayBuffer() { reads++; return file.arrayBuffer(); }};
  await checkedFilm(input, plan, ...key);
  assert.equal(reads, 1);
  input.size = 32 * 1024 * 1024 + 1;
  plan.film.bundle.bytes = input.size;
  await assert.rejects(checkedFilm(input, plan, ...key), /size/);
  assert.equal(reads, 1);
  data[8] ^= 1;
  await assert.rejects(checkedFilm(new Blob([data]), fixture().plan, ...key), /unchanged/);
});
