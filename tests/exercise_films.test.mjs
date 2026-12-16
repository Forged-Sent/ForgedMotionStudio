import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {checkDownload, filmChoices, matchFilm, sameFilm} from '../studio/exercise_films.js';

const variation_id = 'air-squat';
const row = {variation_id, capability_sha256:'a'.repeat(64), action:'generate',
  cameras:['side','front'], equipment:{}, parameters:{arm_path:{choices:['low-arm','counterbalance']},
    duration_s:{choices:[3,4]}}};
const parameters = {arm_path:'low-arm', duration_s:4};
const selection = {binding:{movementId:'Goblet Squat', equipment:'Bodyweight Only', mapping:'candidate',
    variation_id, displayName:'Bodyweight Squat', weightMode:'none'},
  request:{schema:'fms-exercise-request/1', variation_id, capability_sha256:row.capability_sha256,
    equipment:{}, parameters}, camera:'side', recipes_sha256:'b'.repeat(64), film_id:'c'.repeat(64),
  review_sha256:'d'.repeat(64), files_sha256:{'preview.mp4':'e'.repeat(64), 'model.glb':'f'.repeat(64),
    'poster.png':'1'.repeat(64)}};
const book = {schema:'fms-studio-films/1', public_ready:false, films:[selection]};
const review = {variation_id, capability_sha256:row.capability_sha256, parameters, public_ready:false,
  members:{glb:{sha256:selection.files_sha256['model.glb']}}};
const view = {camera:'side',archive_sha256:selection.review_sha256,video:{sha256:selection.files_sha256['preview.mp4']}};

test('saved copies check every byte without parsing or opening an untrusted player', async () => {
  const data = 'catalog + player + unopened bundle';
  const delivery = {bytes:data.length,sha256:createHash('sha256').update(data).digest('hex')};
  await checkDownload(new Blob([data]),delivery);
  for (const changed of ['','zip',data.replace('player','script'),data.replace('bundle','edited')])
    await assert.rejects(checkDownload(new Blob([changed]),delivery),/differs/);
  let reads = 0;
  const huge = {size:34*1024*1024,arrayBuffer:() => reads++};
  await assert.rejects(checkDownload(huge,{...delivery,bytes:huge.size}),/differs/);
  assert.equal(reads,0);
});

test('the open review and selected camera identify exactly one private film', () => {
  const films = filmChoices(book,row);
  assert.equal(matchFilm(films,review,view,selection), selection);
  assert.equal(matchFilm(films,review,view), selection);
  assert.throws(() => matchFilm(films,review,{...view,archive_sha256:'2'.repeat(64)}), /not registered/);
  for (const changes of [{camera:'front'}, {video:{sha256:'0'.repeat(64)}}])
    assert.throws(() => matchFilm(films,review,{...view,...changes}));
  for (const changes of [{public_ready:true}, {variation_id:'other'}, {parameters:{...parameters,duration_s:3}},
    {members:{glb:{sha256:'0'.repeat(64)}}}, {capability_sha256:'0'.repeat(64)}])
    assert.throws(() => matchFilm(films,{...review,...changes},view));
  for (const key of ['recipes_sha256','film_id'])
    assert.throws(() => matchFilm(films,review,view,{...selection,[key]:'9'.repeat(64)}));
});

test('only the identical choice can recover after the library goes away', () => {
  assert.equal(sameFilm(selection,undefined),false);
  assert.ok(sameFilm(structuredClone(selection),selection));
  for (const key of ['film_id','recipes_sha256','review_sha256','camera'])
    assert.equal(sameFilm({...selection,[key]:'0'.repeat(64)},selection),false);
  for (const [key,change] of [['files_sha256',{'poster.png':'4'.repeat(64)}],
    ['binding',{equipment:'Full Gym'}],['request',{parameters:{...parameters,duration_s:3}}]]) {
    const next = {...selection,[key]:{...selection[key],...change}};
    assert.equal(sameFilm(next,selection),false);
  }
});

test('the list rejects ambiguous, mixed, incomplete or promoted film choices', () => {
  const other = {...selection,film_id:'0'.repeat(64),review_sha256:'1'.repeat(64)};
  for (const changes of [{schema:'future'}, {public_ready:true}, {films:[]}, {films:[selection,selection]},
    {films:[selection,{...other,film_id:selection.film_id}]},
    {films:[selection,{...other,review_sha256:selection.review_sha256}]},
    {films:[selection,{...other,recipes_sha256:'0'.repeat(64)}]},
    {films:[{...selection,files_sha256:{}}]}, {films:[{...selection,camera:'rear'}]}])
    assert.throws(() => filmChoices({...book,...changes},row));
  for (const changes of [{action:'planned'}, {variation_id:'farmers-carry-two-dumbbells'},
    {equipment:{dumbbell:2}}, {capability_sha256:'b'.repeat(64)}])
    assert.throws(() => filmChoices(book,{...row,...changes}));
});

test('a display name, adjacent setup or other prescription cannot act as a workout key', () => {
  for (const change of [{movementId:'Bodyweight Squat'},{equipment:'Full Gym'},{weightMode:'optional'},
    {mapping:'confirmed'},{movementId:'Pause Squat'},{displayName:'Other'},{variation_id:'other'}]) {
    const f = {...selection,binding:{...selection.binding,...change}};
    assert.throws(() => filmChoices({...book,films:[f]},row));
  }
  for (const change of [{duration_s:3.01},{arm_path:'unknown'},{sets:3}]) {
    const request = {...selection.request,parameters:{...parameters,...change}};
    assert.throws(() => filmChoices({...book,films:[{...selection,request}]},row));
  }
});
