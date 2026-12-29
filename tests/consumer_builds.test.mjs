import assert from 'node:assert/strict';
import {test} from 'node:test';
import {choicesFor, planText} from '../studio/consumer_builds.js';

const pin = '7'.repeat(64);
function options() {
  const variation_id = 'farmers-carry-two-dumbbells';
  const requirements = {equipment:{dumbbell:2},family:'carry'};
  const bindings = ['Home Gym (Barbell + Dumbbells)','Dumbbells Only'].map(equipment =>
    ({displayName:'Dumbbell Farmer Carry',equipment,mapping:'candidate',movementId:'Farmer Carry',variation_id}));
  const jobs = [1.6,2].map(duration_s => ({inputs_sha256:pin,request:{
    equipment:{dumbbell:2},parameters:{duration_s},variation_id}, requirements,status:'DIAGNOSTIC'}));
  const review = Object.fromEntries(['anatomy','appearance','artwork','movement','redistribution','safety']
    .map(name => [name + '_approved',false]));
  return {schema:'fms-review-options/1',groups:[
    {variation_id,requirements,bindings,jobs,status:'DIAGNOSTIC',rights:{motion_license:'fixture'}},
    {variation_id:'push-up',jobs:[],bindings:[],status:'DIAGNOSTIC'}
  ],review,development_only:true,public_ready:false,technique_review:'pending'};
}

test('two explicit setups for the same requested stride remain separate in canonical selection order', () => {
  const data = options();
  const rows = choicesFor(data);
  assert.equal(rows.length,4);
  assert.deepEqual(rows[0].request,rows[1].request);
  assert.notDeepEqual(rows[1].request,rows[2].request);
  const raw = planText(data,pin,new Set([3,1,0]));
  assert.equal(raw,planText(data,pin,new Set([0,1,3])));
  const plan = JSON.parse(raw);
  assert.deepEqual(plan.choices,[rows[0],rows[1],rows[3]]);
  assert.deepEqual(plan.choices.map(c => c.binding.equipment),[
    'Home Gym (Barbell + Dumbbells)','Dumbbells Only','Dumbbells Only'
  ]);
  assert.equal(plan.schema,'fms-review-plan/1');
  assert.equal(plan.options_sha256,pin);
  assert.equal(plan.public_ready,false);
  assert.equal(plan.technique_review,'pending');
  assert.equal(plan.development_only,true);
  assert.deepEqual(plan.review,data.review);
});

test('missing and inconsistent options leave the entire page without a plan', () => {
  for (const edit of [
    o => o.schema = 'unknown', o => o.development_only = false, o => o.public_ready = true,
    o => o.technique_review = 'approved', o => delete o.review.artwork_approved,
    o => o.review.appearance_approved = true, o => o.groups[0].jobs[1].inputs_sha256 = null,
    o => o.groups[0].status = 'APPROVED', o => o.groups[0].bindings[1].mapping = 'confirmed',
    o => o.groups[0].bindings[1].variation_id = 'push-up', o => o.groups[0].rights = null,
    o => o.groups[0].jobs[0].request.equipment.dumbbell = 1, o => o.groups[0].bindings = [],
  ]) {
    const data = options();
    edit(data);
    assert.throws(() => planText(data,pin,new Set([0])));
  }
  for (const indices of [[],[-1],[0,'1'],[0,4]])
    assert.throws(() => planText(options(),pin,new Set(indices)));
});

test('the plan escapes exact labels without trimming, normalizing or injecting paths', () => {
  const data = options();
  const label = 'Écarté · 🏋 ';
  data.groups[0].bindings[1].displayName = label;
  const raw = planText(data,pin,new Set([1]));
  assert.ok(raw.includes('\\u00c9cart\\u00e9 \\u00b7 \\ud83c\\udfcb '));
  assert.equal(JSON.parse(raw).choices[0].binding.displayName,label);
});

test('the per-plan bound counts choices even when several would share a render', () => {
  const data = options();
  const group = data.groups[0];
  group.bindings = Array.from({length:51},(_,i) => ({...group.bindings[0],movementId:'Fixture ' + i}));
  const first = new Set(Array.from({length:100},(_,i) => i));
  assert.equal(JSON.parse(planText(data,pin,first)).choices.length,100);
  first.add(100);
  assert.throws(() => planText(data,pin,first));
});
