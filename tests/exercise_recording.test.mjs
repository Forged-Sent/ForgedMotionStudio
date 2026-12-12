import assert from 'node:assert/strict';
import {test} from 'node:test';
import {archiveName, reviewChecksum, reviewLink} from '../studio/exercise_recording.js';

const squat = {variation_id:'air-squat', action:'generate', cameras:['front','side'], fps:30, camera_archives:'separate',
  parameters:{duration_s:{maximum:4}}};
const carry = {...squat, variation_id:'farmers-carry-two-dumbbells', fps:25, camera_archives:'shared',
  parameters:{duration_s:{maximum:2}}};
const rows = [squat, carry, {variation_id:'curl', action:'review_only'}, {variation_id:'barbell', action:'planned'}];
const zip = 'a'.repeat(64);

test('saved checksums identify the selected exercise and exact per-camera or shared ZIP name', () => {
  for (const row of [squat,carry]) {
    for (const camera of row.cameras) {
      const name = archiveName(row,zip,camera);
      assert.equal(name,row.variation_id + '-aaaaaaaaaaaa-' + (row===carry?'both':camera) + '.zip');
      const line = zip + '  ' + name;
      for (const end of ['','\r\n','\n']) assert.equal(reviewChecksum(line + end,row),zip);
      for (const other of rows.filter(r => r !== row))
        assert.throws(() => reviewChecksum(line,other));
      for (const bad of [line+'\n'+line, line+'\nPASS', line.slice(1), line.replace('  ','  ../'),
        line.replace('  ','  https://'), line.replace('  ',' '), line.replace(zip,'0'.repeat(64)),
        line.replace('.zip','.mp4'), line.replace(/-\w+\.zip$/, '-rear.zip'), zip])
        assert.throws(() => reviewChecksum(bad,row));
    }
  }
});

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

test('hand focus is optional and may only name a side of the athlete', () => {
  for (const row of [squat,carry]) {
    const base = '#' + row.variation_id + '/zip/' + zip + '/front/20/';
    for (const focus of ['left','right'])
      assert.deepEqual(reviewLink(base + focus, rows),
        {variation:row, target:{zip,camera:'front',index:20,focus}});
    for (const bad of ['','left/../right','right/left','palm','left?status=PASS','%72ight','Right'])
      assert.throws(() => reviewLink(base + bad, rows));
  }
});
