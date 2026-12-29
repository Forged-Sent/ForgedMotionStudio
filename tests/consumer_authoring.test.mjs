import assert from 'node:assert/strict';
import {test} from 'node:test';
import {matchingVariations, pairFor, filmsFor, selectionText} from '../studio/consumer_authoring.js';

const pin = '5'.repeat(64), id = n => n.toString(16).padStart(64, '0');
function lookup() {
  const pair = {movementId:'Goblet Squat', equipment:'Bodyweight Only', variation_id:'air-squat',
    displayName:'Bodyweight Squat', mapping:'candidate'};
  const variations = {'air-squat':{status:'TECHNICAL_PREVIEW'}, carry:{status:'DIAGNOSTIC'}};
  const pairs = [pair, {...pair, movementId:'Pause Squat', variation_id:null, mapping:'unmapped'},
    {...pair, equipment:'Full Gym', mapping:'unmapped', variation_id:null},
    {...pair, movementId:'Farmer Carry', equipment:'Dumbbells Only', variation_id:'carry'}];
  return {pairs, variations, films:[1,2,3].map(n =>
    ({binding:pair, film_id:id(n), problem:n === 2 ? 'review-missing' : null, public_ready:false}))};
}

test('an exact variation ID excluded by a filter cannot select a substring match', () => {
  const chair = {variation_id:'chair-squat',name:'Chair squat',settings:[]};
  const air = {variation_id:'air-squat',name:'Air squat',profile:{},settings:[{request:{}}]};
  const rows = [chair,air];
  assert.deepEqual(matchingVariations(rows,'squat','all'),rows);
  assert.deepEqual(matchingVariations(rows,'air-squat','all'),[air]);
  assert.deepEqual(matchingVariations(rows,'air-squat','research'),[]);
  assert.deepEqual(matchingVariations(rows,'chair-squat','settings'),[]);
});

test('a display name, alias, alternate setup or diagnostic pair cannot supply film choices', () => {
  const index = lookup(), [pair, ...others] = index.pairs;
  for (const name of ['Bodyweight Squat', 'goblet squat', 'Goblet Squat ', 'air-squat']) {
    assert.throws(() => pairFor(index,name,pair.equipment));
  }
  assert.equal(pairFor(index,pair.movementId,''), null);
  for (const other of others) assert.deepEqual(filmsFor(index,other), []);
  assert.deepEqual(filmsFor(index,{...pair,mapping:'confirmed'}), []);
  assert.deepEqual(filmsFor(index,pairFor(index,pair.movementId,pair.equipment)), index.films);
  index.pairs.push(pair);
  assert.throws(() => pairFor(index,pair.movementId,pair.equipment));
});

test('a selection is ordered by full film ID and names both setup and model choice', () => {
  const index = lookup();
  const raw = selectionText(index,pin,new Map([[id(3),false],[id(1),true]]));
  assert.equal(raw,JSON.stringify({catalog_sha256:pin, films:[1,3].map(n => ({
    equipment:'Bodyweight Only', film_id:id(n), include_model:n === 1,
    movementId:'Goblet Squat', variation_id:'air-squat'
  })),schema:'fms-authoring-selection/1'}));
  assert.equal(raw,selectionText(index,pin,new Map([[id(1),true],[id(3),false]])));
});

test('a single unavailable, ambiguous or promoted choice withholds the whole selection', () => {
  const index = lookup();
  for (const invalid of [[], [[id(2),false]], [[id(4),false]], [[id(1),1]],
    [[id(1),false],[id(2),false]]]) assert.throws(() => selectionText(index,pin,new Map(invalid)));
  for (const mutate of [
    x => x.films.push(x.films[0]), x => x.films[0].public_ready = true,
    x => x.variations['air-squat'].status = 'APPROVED', x => x.pairs[0].mapping = 'confirmed',
    x => x.films[0].binding = {...x.pairs[0],equipment:'Full Gym'},
  ]) {
    const changed = lookup();
    mutate(changed);
    assert.throws(() => selectionText(changed,pin,new Map([[id(1),false],[id(3),true]])));
  }
});

test('non-ASCII text preserves exact strings and Python canonical escaping', () => {
  const index = lookup();
  index.pairs[0].movementId = 'Écarté · 🏋';
  const raw = selectionText(index,pin,new Map([[id(3),true]]));
  assert.ok(raw.includes('\\u00c9cart\\u00e9 \\u00b7 \\ud83c\\udfcb'));
  assert.equal(JSON.parse(raw).films[0].movementId,index.pairs[0].movementId);
});
