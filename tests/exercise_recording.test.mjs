import assert from 'node:assert/strict';
import {test} from 'node:test';
import {reviewLink} from '../studio/exercise_recording.js';

const squat = {variation_id:'air-squat', action:'generate', cameras:['front','side'], fps:30,
  parameters:{duration_s:{maximum:4}}};
const carry = {...squat, variation_id:'farmers-carry-two-dumbbells', fps:25, parameters:{duration_s:{maximum:2}}};
const rows = [squat, carry, {variation_id:'curl', action:'review_only'}, {variation_id:'barbell', action:'planned'}];
const zip = 'a'.repeat(64);

test('a local link requests a variation or an exact frame from a separately selected ZIP', () => {
  assert.deepEqual(reviewLink('',rows),{variation:squat});
  for (const variation of rows) assert.deepEqual(reviewLink('#'+variation.variation_id,rows),{variation});
  for (const [variation, index] of [[squat,0],[squat,119],[carry,49]]) {
    for (const camera of variation.cameras)
      assert.deepEqual(reviewLink('#'+[variation.variation_id,'zip',zip,camera,index].join('/'),rows),
        {variation,target:{zip,camera,index}});
  }
});

test('a frame link cannot introduce a route, verdict, unsupported action, camera or invalid frame', () => {
  for (const id of ['curl','barbell','unknown','../work','farmers-carry-two-dumbbells'])
    assert.throws(() => reviewLink('#'+id+'/zip/'+zip+'/side/50',rows));
  for (const tail of ['side/120','side/-1','rear/40','side/12.1','side/00','side/1?status=PASS',
    'side/4/../../../outputs','front/2&camera=side','side/','front/4#curl'])
    assert.throws(() => reviewLink('#air-squat/zip/'+zip+'/'+tail,rows));
  for (const bad of ['',zip.slice(1),zip+'0','z'.repeat(64),'https://example.invalid'])
    assert.throws(() => reviewLink('#air-squat/zip/'+bad+'/side/0',rows));
});
