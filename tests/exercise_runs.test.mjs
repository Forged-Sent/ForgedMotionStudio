import assert from 'node:assert/strict';
import {test} from 'node:test';
import {tabRuns} from '../studio/exercise_runs.js';

const squat = {action:'generate',variation_id:'air-squat',capability_sha256:'a'.repeat(64),
  camera_archives:'separate',parameters:{arm_path:{choices:['low-arm','counterbalance']},
    duration_s:{choices:[3,4]}}};
const carry = {action:'generate',variation_id:'farmers-carry-two-dumbbells',capability_sha256:'b'.repeat(64),
  camera_archives:'shared',parameters:{duration_s:{choices:[1.6,2]}}};
const rows = [squat,carry,{action:'planned',capability_sha256:'c'.repeat(64),parameters:{}},
  {action:'review_only',capability_sha256:'d'.repeat(64),parameters:{}}];
const base = {run:'0'.repeat(32),parameters:{arm_path:'low-arm',duration_s:3},
  capability:squat.capability_sha256,archive:'1'.repeat(64),alternate:'2'.repeat(64)};
const stride = {...base,run:'1'.repeat(32),parameters:{duration_s:2},capability:carry.capability_sha256,
  alternate:base.archive};

test('a pending retry and a different setting leave the last completed build reachable', () => {
  const pending = {...base,run:'2'.repeat(32),archive:null,alternate:null};
  const other = {...base,run:'3'.repeat(32),parameters:{duration_s:3,arm_path:'counterbalance'}};
  const jobs = [pending,other,stride,base];
  const read = entries => tabRuns({jobs:entries},rows).map(x => x.saved);
  assert.deepEqual(read(jobs),jobs);
  assert.deepEqual(read([{...pending,run:'a'.repeat(32)},...jobs]).slice(1),jobs.slice(1));
  const replaced = {...base,run:pending.run,parameters:{duration_s:3,arm_path:'low-arm'}};
  assert.deepEqual(read([replaced,...jobs]),[replaced,other,stride]);
  assert.deepEqual(read(jobs.slice(1)),[other,stride,base]);
  assert.deepEqual(tabRuns({runs:{'air-squat':base}},rows),[{row:squat,saved:base}]);
});

test('history is a bounded set of hints for exact capabilities with no extra fields or actions', () => {
  const entries = [];
  for (const arm_path of ['low-arm','counterbalance'])
    for (const duration_s of [3,4]) entries.push({...base,parameters:{arm_path,duration_s}});
  for (const duration_s of [1.6,2]) entries.push({...stride,parameters:{duration_s}});
  const jobs = Array.from({length:60},(_,i) => ({...entries[i%6],run:i.toString(16).padStart(32,'0')}));
  assert.deepEqual(tabRuns({jobs},rows).map(x => x.saved),jobs.slice(0,6));
  for (const bad of [null,{}, {...stride,alternate:base.alternate}, ...[
    {archive:[base.archive]}, {alternate:base.archive}, {alternate:null}, {archive:null},
    {archive:null,alternate:''}, {run:'../local'}, {capability:'f'.repeat(64)}, {approved:true},
    {path:'outputs/file'}, {parameters:{arm_path:'low-arm',duration_s:'3'}},
    {parameters:{...base.parameters,public_ready:true}}, {parameters:stride.parameters},
    {capability:rows[2].capability_sha256,parameters:{}}, {capability:rows[3].capability_sha256,parameters:{}}
  ].map(change => ({...base,...change}))])
    assert.deepEqual(tabRuns({jobs:[bad]},rows),[]);
});
