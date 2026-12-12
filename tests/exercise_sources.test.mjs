import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {test} from 'node:test';
import {inputsMatch, recordedInputs, sourceChecksFor} from '../studio/exercise_sources.js';

const row = {variation_id:'air-squat', action:'generate', capability_sha256:'a'.repeat(64),
  parameters:{arm_path:{choices:['low-arm','counterbalance']}}};
const checked = {arm_path:'low-arm',state:'checked',input_count:2,inputs_sha256:'b'.repeat(64)};
const cold = {arm_path:'counterbalance',state:'prepare',input_count:0,inputs_sha256:null};
const response = {variation_id:row.variation_id, capability_sha256:row.capability_sha256,
  schema:'fms-exercise-sources/1',checks:[checked,cold]};
const hash = data => createHash('sha256').update(JSON.stringify(data)).digest('hex');

test('readiness is specific to an exact capability and each supported arm path', () => {
  assert.deepEqual(sourceChecksFor(response,row),response.checks);
  for (const change of [{variation_id:'unknown'}, {schema:'fms-exercise-sources/2'}, {checks:[checked,checked]},
    {checks:[checked]}, {capability_sha256:'d'.repeat(64)}, {checks:[checked,{...cold,input_count:1}]}])
    assert.throws(() => sourceChecksFor({...response,...change},row));
  for (const change of [{state:'PASS'}, {engineering:'PASS'}, {input_count:true}, {input_count:0},
    {inputs_sha256:[checked.inputs_sha256]}, {inputs_sha256:null}, {inputs_sha256:'x'.repeat(64)}])
    assert.throws(() => sourceChecksFor({...response,checks:[{...checked,...change},cold]},row));
  for (const action of ['planned','review_only']) assert.throws(() => sourceChecksFor(response,{...row,action}));
  const carry = {...row,variation_id:'farmers-carry-two-dumbbells',parameters:{}};
  assert.throws(() => sourceChecksFor({...response,variation_id:carry.variation_id,checks:[{...cold,arm_path:null}]},carry));
});

test('timed ZIP comparison keeps every parent input and excludes only the derived pair', async () => {
  for (const [arm,motion] of [['low-arm','squat-contact.json'],['counterbalance','squat-counterbalance.json']]) {
    const review = {...row,parameters:{arm_path:arm},members:{recipe:{sha256:'1'.repeat(64)}}};
    const map = {'studio/input.py':'a'.repeat(64),'parent/recipe.json':'b'.repeat(64),
      [motion]:'c'.repeat(64),'recipe.json':review.members.recipe.sha256};
    const actual = await recordedInputs(review,{input_sha256:map});
    const expected = {...checked,arm_path:arm,inputs_sha256:hash({'parent/recipe.json':map['parent/recipe.json'],
      'studio/input.py':map['studio/input.py']})};
    assert.ok(inputsMatch(expected,actual));
    assert.equal(Object.keys(map).length,4);
    for (const edit of [{input_count:1}, {state:'unavailable'}, {arm_path:null}, {inputs_sha256:'a'.repeat(64)}])
      assert.equal(inputsMatch({...expected,...edit},actual),false);
    const changed = await recordedInputs(review,{input_sha256:{...map,'parent/recipe.json':'f'.repeat(64)}});
    assert.equal(inputsMatch(expected,changed),false);
    assert.equal(await recordedInputs(review,{input_sha256:{...map,'recipe.json':'f'.repeat(64)}}),null);
  }
});

test('carry requires the ordered inputs and never borrows a local verdict from a ZIP', async () => {
  const review = {variation_id:'farmers-carry-two-dumbbells',parameters:{duration_s:2}};
  const inputs = [{path:'motion',sha256:'c'.repeat(64)},{path:'grip',sha256:'f'.repeat(64)}];
  const local = {...checked,arm_path:null,inputs_sha256:hash(inputs)};
  const source = {inputs:inputs.map(({path,sha256}) => ({sha256,path}))};
  assert.ok(inputsMatch(local,await recordedInputs(review,source)));
  assert.equal(inputsMatch(local,await recordedInputs(review,{inputs:inputs.reverse()})),false);
  assert.equal(inputsMatch(local,await recordedInputs(review,local)),false);
  assert.equal(inputsMatch(undefined,await recordedInputs(review,source)),false);
});
