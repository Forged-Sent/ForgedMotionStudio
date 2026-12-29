import assert from 'node:assert/strict';
import {test} from 'node:test';
import {activeDay, availableDays, exactFilm, slotFilms} from '../studio/consumer_lookup.js';

const equipment = 'Bodyweight Only';
const movementId = 'Goblet Squat';
const setups = ['Full Gym', 'Dumbbells Only', 'Home Gym (Barbell + Dumbbells)', equipment];
const key = {equipment, movementId, day:1, slot:2, fourthDay:false};
const labels = () => Object.fromEntries(setups.map(name => [name, ['Bodyweight Squat', 'none']]));
const lookup = {
  movements:{[movementId]:labels(), 'Tempo Squat':labels()},
  days:[
    {templateDay:1, sessionType:'Core', exercises:['Tempo Squat',movementId,movementId]},
    {templateDay:6, sessionType:'Optional', exercises:[movementId]},
    {templateDay:7, sessionType:'Rest', exercises:[movementId]},
    {templateDay:2, sessionType:'Recovery', exercises:['Tempo Squat']}
  ]
};
const plans = ['a','b'].map(letter => ({film:{
  film_id:letter.repeat(64), status:'TECHNICAL_PREVIEW', public_ready:false,
  binding:{equipment, movementId, displayName:'Bodyweight Squat', weightMode:'none',
    variation_id:'air-squat', mapping:'candidate'}, request:{variation_id:'air-squat'}
}}));
const library = {lookup, plans, setups};

test('one-based active slots and fourth day switching across identical names', () => {
  assert.deepEqual(availableDays(library, equipment, false), [1]);
  assert.deepEqual(availableDays(library, equipment, true), [1,2]);
  assert.deepEqual(availableDays(library, 'Dumbbells Only', true), []);
  assert.deepEqual(slotFilms(library, key), plans);
  assert.deepEqual(slotFilms(library, {...key,slot:3}), plans);
  assert.deepEqual(slotFilms(library, {...key,day:2,slot:1,fourthDay:true}), plans);
  assert.equal(activeDay(lookup.days[1], false), false);
  assert.equal(activeDay(lookup.days[2], true), false);
  assert.equal(activeDay(lookup.days[3], false), true);
});

test('a saved name or a missing setup cannot reconstruct a planned film', () => {
  for (const change of [{day:2,slot:1},{day:3,slot:1,fourthDay:true},{day:4,slot:1},
    {day:0},{day:1.5},{slot:1},{slot:1,movementId:'Tempo Squat'},{slot:0},{slot:4},{day:366},
    {movementId:'Bodyweight Squat'},{movementId:'air-squat'},{movementId:undefined},{day:'1'},
    {fourthDay:undefined},{fourthDay:1},{equipment:undefined},{equipment:'bodyweight only'},
    {equipment:'Bodyweight Only '},{equipment:'Full Gym'},{equipment:'__proto__'}]) {
    const request = {...key,...change};
    assert.deepEqual(slotFilms(library, request), []);
    assert.throws(() => exactFilm(library, request, plans[0].film.film_id));
  }
});

test('the user must select one exact film even for a one-film library', () => {
  for (const plan of plans) assert.equal(exactFilm(library, key, plan.film.film_id), plan);
  for (const id of [undefined, '', 'a', 'a'.repeat(63), 'A'.repeat(64)]) {
    assert.throws(() => exactFilm({...library,plans:[plans[0]]}, key, id));
  }
  assert.throws(() => exactFilm({...library,plans:[...plans,...plans]}, key, plans[1].film.film_id));
});

test('stale names, weight modes, bindings, capabilities and approval overrides never qualify', () => {
  for (const change of [
    p => p.binding.displayName = 'Goblet Squat', p => p.binding.weightMode = 'required',
    p => p.binding.movementId = 'Tempo Squat', p => p.binding.equipment = 'Dumbbells Only',
    p => p.binding.mapping = 'confirmed', p => p.request.variation_id = 'high-bar',
    p => p.status = 'APPROVED', p => p.status = 'DIAGNOSTIC', p => p.public_ready = true
  ]) {
    const edited = structuredClone(library);
    change(edited.plans[0].film);
    assert.deepEqual(slotFilms(edited, key), [plans[1]]);
    assert.throws(() => exactFilm(edited, key, plans[0].film.film_id));
  }
});
