import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {previewArchive, previewNotices} from '../studio/consumer_preview.js';
import {checkedFilm} from '../studio/consumer_media.js';

const hash = data => createHash('sha256').update(data).digest('hex');
const key = ['Goblet Squat','Bodyweight Only'];

function fixture() {
  const binding = {movementId:key[0], equipment:key[1], mapping:'candidate', variation_id:'air-squat'};
  const workout = {schema:'fms-consumer-selection/1', program:'Forged', day:145, slot:2,
    fourth_day:false, public_ready:false, development_only:true, library_sha256:hash('catalog'),
    film_id:hash('film'), binding};
  const data = Buffer.from('jsonmp4png<em>notice</em>license');
  const members = [
    ['manifest','application/json',0,4], ['video','video/mp4',4,3], ['poster','image/png',7,3],
    ['attribution','text/markdown',10,15], ['license','text/plain',25,7]
  ].map(([role,mime,start,bytes]) =>
    ({path:role, role, mime, start, bytes, sha256:hash(data.subarray(start,start+bytes))}));
  const film = {binding:{...binding}, film_id:workout.film_id, status:'TECHNICAL_PREVIEW', public_ready:false,
    request:{variation_id:'air-squat', parameters:{duration_s:4}}, bundle:{bytes:data.length,sha256:hash(data)},
    manifest_sha256:members[0].sha256, presentation:{fps:30, codec:'h264', duration_s:4, frames:120,
      poster_frame:60, loop_policy:'play_once'}};
  const review = {technical:'PASS', movement:'unapproved', anatomy:'unapproved', redistribution:'unreviewed',
    public_ready:false, movement_approved:false, appearance_approved:false, anatomy_approved:false,
    safety_approved:false, artwork_approved:false, redistribution_approved:false};
  return {data, plan:{workout, film, members, review}, text:data.toString('base64')};
}

test('one immutable snapshot supplies the verified video, poster and plain text notices', async () => {
  const {plan,text,data} = fixture();
  const file = previewArchive(plan,text);
  assert.equal(file.size,data.length);
  const checked = await checkedFilm(file,plan,...key);
  assert.equal(await checked.video.text(),'mp4');
  assert.equal(await checked.poster.text(),'png');
  assert.deepEqual(await previewNotices(file,plan.members),[
    {path:'attribution',text:'<em>notice</em>'},{path:'license',text:'license'}]);
  for (const {start} of plan.members) {
    const changed = Buffer.from(data);
    changed[start] ^= 1;
    await assert.rejects(checkedFilm(previewArchive(plan,changed.toString('base64')),plan,...key),/unchanged/);
  }
});

test('slot reader rejects extra bytes, noncanonical encoding and oversized input before playback', () => {
  const {plan,text} = fixture();
  for (const value of [null,'',text.slice(1),text+' ',text.slice(0,-1)+'!',text.slice(0,-1)+'A'])
    assert.throws(() => previewArchive(plan,value));
  plan.film.bundle.bytes = 1;
  assert.throws(() => previewArchive(plan,'YR=='),/Invalid/);
  for (const bytes of [-1,0,1.5,1024*1024+1]) {
    plan.film.bundle.bytes = bytes;
    assert.throws(() => previewArchive(plan,text),/size/);
  }
});

test('no fallback for a different context, hidden model or approval', async () => {
  const {plan,text} = fixture();
  for (const change of [{day:0},{day:366},{slot:true},{slot:0},{fourth_day:null},
    {schema:'new'},{program:'Other'},{library_sha256:'?'},{film_id:hash('other')},
    {public_ready:true},{development_only:1},{binding:{...plan.workout.binding,equipment:'Full Gym'}}])
    assert.throws(() => previewArchive({...plan,workout:{...plan.workout,...change}},text),/selection/);
  assert.throws(() => previewArchive({...plan,members:[...plan.members,{role:'model'}]},text),/selection/);
  for (const status of ['DIAGNOSTIC','REVIEW_ONLY','PLANNED','APPROVED']) {
    const bad = {...plan,film:{...plan.film,status}};
    await assert.rejects(checkedFilm(previewArchive(bad,text),bad,...key),/unavailable/);
  }
});
