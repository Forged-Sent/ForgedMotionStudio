import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {test} from 'node:test';
import {openFilmCache} from '../studio/consumer_cache.js';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const movementId = 'Goblet Squat', equipment = 'Bodyweight Only', other = 'Dumbbells Only';
const filmId = hash('test film');
const row = {schema:'fms-fns-row/1', program:'Forged', day:1, position:1, fourthDay:false, movementId, equipment,
  movements_sha256:hash('movements'), workouts_sha256:hash('workouts')};

function fixture(edit = () => {}, editManifest = () => {}) {
  const gates = {movement_approved:false, appearance_approved:false, anatomy_approved:false,
    artwork_approved:false, safety_approved:false, redistribution_approved:false};
  const flags = {development_only:true, public_ready:false, technique_review:'pending'};
  const binding = {movementId,equipment,mapping:'candidate',variation_id:'air-squat',
    displayName:'Bodyweight Squat',weightMode:'none'};
  const film = {...flags, binding, status:'TECHNICAL_PREVIEW', film_id:filmId, files:[],
    review:{...gates, technical:'PASS', public_ready:false, movement:'unapproved', anatomy:'unapproved',
      redistribution:'unreviewed'}, request:{variation_id:'air-squat',parameters:{duration_s:4}},
    presentation:{codec:'h264',fps:30,frames:120,duration_s:4,poster_frame:60,loop_policy:'play_once'}};
  const entries = new Map();
  for (const [name, role, mime] of [
    ['preview.mp4','video','video/mp4'], ['poster.png','poster','image/png'],
    ['manifest.json','manifest','application/json'], ['ATTRIBUTION.md','attribution','text/markdown'],
    ...['MPFB-ASSETS-CC0.md','MPFB-CODE-GPL3.md','MPFB-LICENSE.md','OPENGYM-MIT.txt','THREE-LICENSE.txt']
      .map(n => ['licenses/'+n,'license', n.endsWith('.md') ? 'text/markdown' : 'text/plain'])]) {
    const path = filmId + '/' + name;
    const file = new Blob([name]);
    entries.set(path, file);
    film.files.push({path,role,mime,bytes:file.size,sha256:hash(name)});
    if (role === 'manifest') film.manifest_sha256 = hash(name);
  }
  const labels = {[equipment]:['Bodyweight Squat','none'],[other]:['Bodyweight Squat','none']};
  const cache = {...flags, schema:'fms-consumer-cache/1',program:'Forged',library_sha256:hash('library'),
    movements_sha256:row.movements_sha256,workouts_sha256:row.workouts_sha256,review:gates,
    profiles:{'air-squat':{status:film.status,public_ready:false},carry:{status:'DIAGNOSTIC',blocker:'grip'}},
    candidates:[{...binding},{movementId:'Farmer Carry',equipment:other,variation_id:'carry',mapping:'candidate'}],
    setups:[equipment,other],films:[film],lookup:{
      days:[{templateDay:1,sessionType:'Core',exercises:['Pause Squat',movementId,'Farmer Carry']},
        {templateDay:6,sessionType:'Optional',exercises:[movementId]},
        {templateDay:7,sessionType:'Rest',exercises:[movementId]}],
      movements:{[movementId]:labels,'Pause Squat':labels,'Farmer Carry':{
        [equipment]:['Loaded Backpack Carry','required'],[other]:['Dumbbell Farmer Carry','required']}}}};
  const files = film.files.filter(m => m.role !== 'manifest').map(m => ({...m,path:m.path.slice(65)}));
  const hashes = list => Object.fromEntries(list.map(m => [m.path,m.sha256]));
  const source = {schema:'fms-consumer-source/1', request:film.request, presentation:film.presentation,
    evidence:{contact:'PASS',gltf_errors:0}, motion:{license:'MIT'},
    files_sha256:{...hashes(files),'model.glb':hash('original')},
    approval:{technical:'PASS',movement:'unapproved',anatomy:'unapproved',redistribution:'unreviewed',
      public_ready:false},
    rights:{motion_license:'MIT',reference:{included_media:false,rights_review:'unreviewed'},
      notices_sha256:hashes(files.filter(m => ['license','attribution'].includes(m.role)))}};
  film.source_sha256 = hash(JSON.stringify(source));
  const manifest = structuredClone({schema:'fms-consumer-bundle/1',movements_sha256:row.movements_sha256,
    film_id:filmId,status:film.status,development_only:true,public_ready:false,binding,
    review:film.review,files,source,source_sha256:film.source_sha256});
  editManifest(manifest);
  const text = JSON.stringify(manifest);
  const meta = film.files.find(m => m.role === 'manifest');
  meta.sha256 = film.manifest_sha256 = hash(text);
  meta.bytes = Buffer.byteLength(text);
  entries.set(meta.path,new Blob([text]));
  edit(cache, film);
  const raw = JSON.stringify(cache);
  entries.set('cache.json',new Blob([raw]));
  return [entries, hash(raw)];
}

test('the verified raw cache needs an explicit choice, keeps the slot and returns detached results', async () => {
  const [entries, pin] = fixture();
  const cache = await openFilmCache(entries, pin);
  entries.clear();
  const result = cache.resolve(row);
  assert.equal(result.decision,'CHOOSE_FILM');
  assert.equal(result.choices.length,1);
  result.choices[0].presentation.fps = 25;
  result.review.movement_approved = true;
  assert.throws(() => cache.openFilm(row));
  const {match,files} = cache.openFilm(row, filmId);
  assert.equal(match.selection.slot,2);
  assert.equal(match.film.presentation.fps,30);
  assert.equal(match.review.movement_approved,false);
  assert.equal(await files.get('preview.mp4').text(), 'preview.mp4');
  assert.equal(files.get('poster.png').type,'image/png');
  assert.equal(files.size,9);
  files.clear();
  match.film.binding.mapping = 'confirmed';
  const next = cache.openFilm(row, filmId);
  assert.equal(next.match.film.binding.mapping,'candidate');
  assert.equal(next.files.size,9);
});

test('ambiguous names, diagnostic implements and missing original context cannot select an asset', async () => {
  const cache = await openFilmCache(...fixture());
  for (const [edit, expected] of [
    [{position:0,movementId:'Pause Squat'}, 'UNMAPPED'], [{equipment:other},'UNMAPPED'],
    [{position:2,movementId:'Farmer Carry'},'UNMAPPED'],
    [{position:2,movementId:'Farmer Carry',equipment:other},'DIAGNOSTIC']]) {
    const input = {...row,...edit};
    const result = cache.resolve(input);
    assert.equal(result.decision,'TEXT_ONLY');
    assert.equal(result.reason,expected);
    assert.equal(result.film,undefined);
    assert.throws(() => cache.openFilm(input,filmId));
  }
  for (const change of [{fourthDay:0},{day:2,position:0},{day:3,position:0,fourthDay:true},{day:0},
    {day:1.5},{position:true},{position:0},{position:'1'},{equipment:undefined},{equipment:'bodyweight only'},
    {program:'Other'},{movementId:'Bodyweight Squat'},{slot:2},{public_ready:true},{workouts_sha256:hash('old')},
    {movements_sha256:undefined},{schema:'fms-fns-row/2'}])
    assert.throws(() => cache.resolve({...row,...change}));
  assert.throws(() => cache.openFilm(row,hash('unrelated')));
  assert.equal(cache.openFilm({...row,day:2,position:0,fourthDay:true},filmId).match.selection.slot,1);
});

test('each plain file, including the manifest, license set and index, must be present exactly once', async () => {
  const [entries,pin] = fixture();
  for (const [name, file] of entries) {
    const changed = new Map(entries);
    changed.delete(name);
    await assert.rejects(openFilmCache(changed,pin));
    changed.set(name,new Blob([new Uint8Array(file.size)]));
    await assert.rejects(openFilmCache(changed,pin));
    await assert.rejects(openFilmCache([...entries,[name,file]],pin));
  }
  await assert.rejects(openFilmCache(entries,hash('wrong pin')));
  entries.set('extra.txt', new Blob(['other']));
  await assert.rejects(openFilmCache(entries,pin));
});

test('even a repinned fixture cannot override the review, source binding, paths, clock or delivery mode', async () => {
  for (const change of [c => c.public_ready = true, c => c.development_only = false,
    c => c.review.movement_approved = true, c => c.technique_review = 'accepted',
    c => c.profiles['air-squat'].status = 'APPROVED', c => c.candidates[0].mapping = 'confirmed',
    (_,f) => f.request.variation_id = 'other', (_,f) => f.review.artwork_approved = true,
    (_,f) => f.review.redistribution_approved = true, (_,f) => f.review.technical = 'BLOCKED',
    (_,f) => f.presentation.frames--, (_,f) => f.binding.weightMode = 'required',
    (_,f) => f.files[0].path = '../preview.mp4', (_,f) => f.files[1].role = 'model',
    (_,f) => f.files[0].bytes = 33554433, (_,f) => f.files[0].mime = 'text/html',
    (_,f) => f.files[1] = f.files[0], (_,f) => f.manifest_sha256 = hash('other')])
    await assert.rejects(openFilmCache(...fixture(change)));
});

test('cancellation stops verification and invalidates the open handle', async () => {
  const controller = new AbortController();
  const loading = openFilmCache(...fixture(),controller.signal);
  controller.abort();
  await assert.rejects(loading,{name:'AbortError'});
  const current = new AbortController();
  const cache = await openFilmCache(...fixture(),current.signal);
  current.abort();
  assert.throws(() => cache.openFilm(row,filmId),{name:'AbortError'});
});

test('reissued manifest hashes cannot substitute different reviews, motion or license projections', async () => {
  for (const change of [
    m => m.schema = 'fms-consumer-bundle/2', m => m.public_ready = true, m => m.review.safety_approved = true,
    m => m.source.approval.movement = 'approved', m => m.source.evidence.contact = 'BLOCKED',
    m => m.binding.equipment = other, m => m.files.reverse(), m => m.source.presentation.fps = 25,
    m => m.source_sha256 = hash('wrong'), m => m.source.motion.license = 'other',
    m => m.source.rights.reference.included_media = true, m => delete m.source.files_sha256['model.glb'],
    m => delete m.source.rights.notices_sha256['ATTRIBUTION.md']])
    await assert.rejects(openFilmCache(...fixture(undefined,change)), /Manifest differs/);
});
