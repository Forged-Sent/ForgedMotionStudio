import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {checkDownload, compareRepeat, exportWarning, filmChoices, matchFilm, placeFilm, placeText,
  readPlace, reviewCopy, sameFilm} from '../studio/exercise_films.js';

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
    {approved:true}, {films:[{...selection,path:'x.zip'}]}, {films:[{...selection,ready:true}]},
    {films:[{...selection,files_sha256:{...selection.files_sha256,other:'a'.repeat(64)}}]},
    {films:[{...selection,files_sha256:{}}]}, {films:[{...selection,camera:'rear'}]}])
    assert.throws(() => filmChoices({...book,...changes},row));
  for (const changes of [{action:'planned'}, {variation_id:'farmers-carry-two-dumbbells'},
    {equipment:{dumbbell:2}}, {capability_sha256:'b'.repeat(64)}])
    assert.throws(() => filmChoices(book,{...row,...changes}));
});

test('source notices distinguish watch-only from an unknown or stale check', () => {
  const pin = '1'.repeat(64);
  const result = {schema:'fms-film-inputs/1',request_sha256:pin,public_ready:false,export_problem:null};
  assert.equal(exportWarning(result,pin),'');
  for (const value of ['poster-missing','poster-changed','decoder','motion','notices','verification'])
    assert.match(exportWarning({...result,export_problem:value},pin),/review only/i);
  for (const changes of [{schema:'v2'},{public_ready:true},{ready:true},{request_sha256:'9'.repeat(64)},
    {export_problem:'review-missing'},{export_problem:'toString'},{export_problem:'D:/private'},
    {export_problem:[]},{export_problem:true}])
    assert.throws(() => exportWarning({...result,...changes},pin),error => !error.message.includes('private'));
});

test('a saved place round trips without a filename, server, media or review decision', async () => {
  for (const index of [0,37,119]) for (const model of [true,false]) for (const pin of [null,'5'.repeat(64)]) {
    const text = placeText(selection,index,model,pin);
    const place = await readPlace(new Blob([text]));
    assert.equal(placeText(place,place.frame,place.include_model,place.download_sha256),text);
    assert.equal(placeFilm(filmChoices(book,row),place,30),selection);
    assert.deepEqual(place,{schema:'fms-studio-place/1',camera:'side',recipes_sha256:selection.recipes_sha256,
      film_id:selection.film_id,review_sha256:selection.review_sha256,frame:index,include_model:model,download_sha256:pin});
    assert.ok(text.length < 1024);
  }
});

test('a place cannot cross a film, camera, catalog or last decoded frame', async () => {
  const place = await readPlace(new Blob([placeText(selection,37,true)]));
  assert.throws(() => placeFilm([],place,30));
  for (const key of ['recipes_sha256','film_id','review_sha256'])
    assert.throws(() => placeFilm([selection],{...place,[key]:'9'.repeat(64)},30));
  for (const changes of [{camera:'front'},{frame:120},{frame:1.2},{frame:-1}])
    assert.throws(() => placeFilm([selection],{...place,...changes},30));
  assert.throws(() => placeFilm([selection],{...place,frame:90},undefined));
});

test('saved places reject noncanonical or oversized input before use', async () => {
  const text = placeText(selection,17,false);
  const obj = JSON.parse(text);
  for (const changed of ['', 'null', '[]', 'bad', text.trim(), '\ufeff' + text, text + ' ',
    text.replace('17','17.0'),text.replace('{','{"frame":1,'),text.replace('side','rear'),
    ...[{schema:'future'},{approval:'PASS'},{path:'C:/private'},{url:'http://localhost/'},{include_model:1},
      {frame:null},{frame:'17'},{frame:-1},{frame:1.5},{frame:Number.MAX_SAFE_INTEGER+1},
      {download_sha256:'x'},{film_id:'a'.repeat(63)}].map(change => JSON.stringify({...obj,...change}) + '\n')])
    await assert.rejects(readPlace(new Blob([changed])),/original place/);
  let reads = 0;
  await assert.rejects(readPlace({size:1025,text:() => reads++}));
  assert.equal(reads,0);
});

test('a repeat checksum applies only to the saved model option and cannot authorize changed bytes', () => {
  const pin = '9'.repeat(64);
  const place = {include_model:true,download_sha256:pin};
  assert.equal(compareRepeat(place,true,pin),true);
  assert.equal(compareRepeat(null,true,pin),false);
  assert.equal(compareRepeat({...place,download_sha256:null},true,pin),false);
  assert.equal(compareRepeat(place,false,pin),false);
  assert.throws(() => compareRepeat(place,true,'8'.repeat(64)),/differs/);
  assert.throws(() => compareRepeat(place,true,'bad'),/differs/);
});

test('only a matching, bounded snapshot can reach the review receiver after source loss', async () => {
  const source = Buffer.from('original camera review');
  const film = {...selection,review_sha256:createHash('sha256').update(source).digest('hex')};
  let reads = 0;
  const file = {size:source.length,arrayBuffer:async () => { reads++; return source; }};
  for (const change of [{camera:'front'},{recipes_sha256:'0'.repeat(64)},{film_id:'5'.repeat(64)}])
    await assert.rejects(reviewCopy(file,film,[{...film,...change}]),/selection changed/i);
  for (const size of [0,32*1024*1024+1])
    await assert.rejects(reviewCopy({...file,size},film,[film]),/32 MiB/);
  assert.equal(reads,0);
  await assert.rejects(reviewCopy({...file,size:3},film,[film]),/does not match/);
  const copy = await reviewCopy(file,film,[film]);
  source[0] ^= 1;
  await assert.rejects(reviewCopy(file,film,[film]),/does not match/);
  assert.equal(copy.type,'application/zip');
  assert.equal(await copy.text(),'original camera review');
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
