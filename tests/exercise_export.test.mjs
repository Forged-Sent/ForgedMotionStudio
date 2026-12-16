import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {selectionText} from '../studio/consumer_authoring.js';
import {restoreSelection, checkedBatch, guidance} from '../studio/exercise_export.js';
import {previewMedia} from '../studio/exercise_export_preview.js';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const pin = sha('catalog');
const binding = {movementId:'Goblet Squat',equipment:'Bodyweight Only',variation_id:'air-squat',
  displayName:'Bodyweight Squat',mapping:'candidate'};
const index = {pairs:[binding],variations:{'air-squat':{status:'TECHNICAL_PREVIEW'}},
  films:Array.from({length:5},(_,i) => ({film_id:sha('film' + i),public_ready:false,problem:null,binding,
    parameters:{arm_path:'low-arm',duration_s:4},presentation:{camera:'side'}}))};
const chosen = new Map(index.films.map((row,i) => [row.film_id,i === 1]));
const text = selectionText(index,pin,chosen);
const zip = Buffer.from('private batch');
const headers = {'X-Film-Request':sha(text),'X-Authoring-SHA256':pin,'X-Batch-Films':'5','X-Batch-Models':'1',
  'X-Film-SHA256':sha(zip),'X-Batch-SHA256':sha('batch'),'Content-Length':String(zip.length),
  'Content-Type':'application/zip'};
const response = (overrides = {},data = zip) => new Response(data,{headers:{...headers,...overrides}});

test('load a large catalog selection only with an independent pin and exact current choices', async () => {
  assert.ok(text.length > 1024);
  assert.deepEqual(await restoreSelection(new Blob([text]),sha(text),index,pin),chosen);
  await assert.rejects(restoreSelection(new Blob([text]),sha('other'),index,pin));
  await assert.rejects(restoreSelection(new Blob([text]),sha(text),index,sha('changed')));
  const missing = structuredClone(index);
  missing.films.at(-1).problem = 'review-missing';
  await assert.rejects(restoreSelection(new Blob([text]),sha(text),missing,pin));
});

test('reject noncanonical, partial, promoted, ambiguous and oversized choices even with matching file digests', async () => {
  for (const raw of ['',text + ' ', '\ufeff' + text, text.replace('{','{"films":[],'),
    text.replace('Bodyweight Only','Full Gym'), text.replace('true','1'), text.replace('false','null'),
    text.replace('"schema"', '"approved":true,"schema"'), text.replace('selection/1','selection/2'),
    text.replace('Goblet Squat','Bodyweight Squat'), text.replace('air-squat','carry'),
    JSON.stringify({...JSON.parse(text),films:JSON.parse(text).films.reverse()}),'x'.repeat(65537)]) {
    await assert.rejects(restoreSelection(new Blob([raw]),sha(raw),index,pin));
  }
});

test('accept only complete responses bound to the exact request, catalog and model count', async () => {
  const data = await checkedBatch(response(),text);
  assert.equal(data.sha256,sha(zip));
  assert.equal(data.batch,sha('batch'));
  assert.equal(data.bytes,zip.length);
  assert.equal(sha(Buffer.from(await data.file.arrayBuffer())),sha(zip));
  for (const name of Object.keys(headers)) {
    await assert.rejects(checkedBatch(response({[name]:'bad'}),text));
  }
  for (const bad of [{'X-Film-Request':sha('other')},{'X-Authoring-SHA256':sha('other')},
    {'X-Batch-Films':'4'},{'X-Batch-Models':'0'},{'Content-Length':'0'},{'Content-Length':String(34*1048576)},
    {'X-Film-SHA256':sha('different')}]) await assert.rejects(checkedBatch(response(bad),text));
  await assert.rejects(checkedBatch(response({},zip.subarray(1)),text));
  await assert.rejects(checkedBatch(response({},Buffer.alloc(zip.length)),text));
});

test('a different repeat or batch receipt cannot silently replace a previous export', async () => {
  const prior = await checkedBatch(response(),text);
  assert.equal((await checkedBatch(response(),text,prior)).sha256,prior.sha256);
  await assert.rejects(checkedBatch(response({'X-Batch-SHA256':sha('other')}),text,prior),/repeat/);
  const other = Buffer.alloc(zip.length);
  await assert.rejects(checkedBatch(response({'X-Film-SHA256':sha(other)},other),text,prior),/repeat/);
});

test('missing originals identify the recording with trusted labels and no server path or injected text', () => {
  const film_id = index.films[0].film_id;
  assert.match(guidance({problem:'review-missing',film_id},index.films),/Low arm · 4 s · side.*camera ZIP/);
  assert.match(guidance({problem:'poster-changed',film_id},index.films),/original picture/);
  assert.match(guidance({problem:'motion'},index.films),/original movement source/);
  assert.match(guidance({problem:'squat-motion'},index.films),/original squat motion/);
  assert.match(guidance({problem:'notices'},index.films),/license files/);
  for (const problem of ['__proto__','constructor','private/path',null,42,{}]) {
    assert.match(guidance({problem,film_id:'private/path'},index.films),/^Studio could not check/);
  }
});

// The host supplies two hash-bound spans of the verified download. Recompute
// both outer hashes after each change to exercise independent catalog checks.
function previewFixture(edit = () => {}) {
  const current = structuredClone(index);
  const row = current.films[0];
  const {film_id,parameters,binding} = row;
  const profile = current.variations['air-squat'].profile = {blocker:'Pending review',equipment:{},
    capability_sha256:sha('profile'),rights:{component_notices_sha256:{notice:sha('license')}}};
  const request = {schema:'fms-exercise-request/1',variation_id:'air-squat',parameters,
    capability_sha256:profile.capability_sha256,equipment:profile.equipment};
  const presentation = row.presentation = {camera:'side',fps:30,codec:'h264',frames:120,duration_s:4,
    poster_frame:60,loop_policy:'play_once'};
  row.technique_review = 'pending';
  row.review = {public_ready:false,technical:'PASS',movement:'unapproved',anatomy:'unapproved',
    redistribution:'unreviewed',movement_approved:false,appearance_approved:false,anatomy_approved:false,
    safety_approved:false,artwork_approved:false,redistribution_approved:false};
  let body = '';
  const members = [['manifest','manifest.json','application/json'],['attribution','ATTRIBUTION.md','text/plain'],
    ['license','licenses/notice','text/plain'],['video','preview.mp4','video/mp4'],['poster','poster.png','image/png'],
    ['model','model.glb','model/gltf-binary']].map(([role,path,mime]) => {
      const start = body.length;
      body += role;
      return {role,path,mime,start,bytes:role.length,sha256:sha(role)};
    });
  row.media_sha256 = Object.fromEntries(members.map(m => [m.path,m.sha256]));
  const film = {film_id,binding,request,presentation,status:'TECHNICAL_PREVIEW',public_ready:false,
    bundle:{bytes:body.length,sha256:sha(body)},manifest_sha256:members[0].sha256};
  const plan = structuredClone({film,members,start:0,blocker:profile.blocker,review:row.review});
  const selection = new Map([[film_id,true]]);
  const changed = {plan,selection,row,body};
  edit(changed);
  const json = JSON.stringify([plan]);
  const file = new Blob(['x',json,'x',changed.body]);
  const headers = new Headers({'X-Plan-Start':1,'X-Plan-Bytes':json.length,'X-Plan-SHA256':sha(json),
    'X-Library-Start':2+json.length,'X-Library-Bytes':changed.body.length,'X-Library-SHA256':sha(changed.body)});
  return {headers,film_id,open:(signal = new AbortController().signal) =>
    previewMedia(file,headers,current,selection,signal)};
}

test('preview reads the exact recording and poster from a complete checked delivery',async () => {
  const {open,film_id} = previewFixture();
  const result = await open();
  assert.deepEqual([...result.keys()],[film_id]);
  assert.equal(await result.get(film_id).video.text(),'video');
  assert.equal(await result.get(film_id).poster.text(),'poster');
  assert.equal(result.get(film_id).blocker,'Pending review');
});

test('rehashed preview cannot change the chosen model, request, media, notices or review',async () => {
  for (const edit of [
    ({plan}) => plan.film.request.schema += 'x', ({plan}) => plan.film.request.equipment.load = 2,
    ({plan}) => plan.film.request.capability_sha256 = sha('new'), ({plan}) => plan.film.request.parameters.arm_path = 'other',
    ({plan}) => plan.film.binding.movementId = 'Bodyweight Squat', ({plan}) => plan.film.presentation.camera = 'front',
    ({plan}) => plan.review.appearance_approved = true, ({plan}) => plan.blocker = '',
    ({plan}) => plan.members[2].path = 'licenses/other', ({plan}) => plan.members.pop(),
    ({row,selection}) => selection.set(row.film_id,false), ({row}) => row.technique_review = 'approved',
    ({row}) => row.media_sha256['model.glb'] = sha('different'), ({row}) => row.problem = 'review-missing',
    ({plan}) => plan.start++, f => {f.body = f.body.replace('video','other'); f.plan.film.bundle.sha256 = sha(f.body);}
  ]) await assert.rejects(previewFixture(edit).open());
});

test('bad offsets, invalid range checksums and aborted reads never return media',async () => {
  for (const name of ['Plan','Library']) for (const [field,value] of [
    ['Start','0'],['Start','2.5'],['Bytes','99999999'],['SHA256',sha('different')]
  ]) {
    const {open,headers} = previewFixture();
    headers.set('X-' + name + '-' + field,value);
    await assert.rejects(open());
  }
  await assert.rejects(previewFixture().open(AbortSignal.abort()),{name:'AbortError'});
});
