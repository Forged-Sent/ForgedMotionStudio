import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {matchDownloads, groupDownloads} from '../studio/exercise_downloads.js';
import {archiveName} from '../studio/exercise_recording.js';

const squat = {action:'generate',variation_id:'air-squat',cameras:['side','front'],camera_archives:'separate',
  parameters:{arm_path:{},duration_s:{}}};
const carry = {...squat,variation_id:'farmers-carry-two-dumbbells',camera_archives:'shared',parameters:{duration_s:{}}};
const rows = [squat,carry,{variation_id:'curl',action:'review_only'},{variation_id:'barbell',action:'planned'}];
const pin = text => new File([text],'download (1).sha256');
function fixture(row,camera,bytes) {
  const file = new File([bytes],'renamed (2).zip');
  const sha = createHash('sha256').update(bytes).digest('hex');
  const checksum = pin(sha + '  ' + archiveName(row,sha,camera) + '\n');
  const common = {sha256:'1'.repeat(64)};
  const review = {variation_id:row.variation_id,camera,archive_sha256:sha,shared_files_sha256:'2'.repeat(64),
    members:{glb:common,recipe:common,provenance:common,evidence:common,video:{sha256:sha}},
    parameters:{arm_path:'low-arm',duration_s:3}};
  return {file,sha,row,camera,checksum,review};
}
const side = fixture(squat,'side','side bytes'), front = fixture(squat,'front','front bytes');
const both = fixture(carry,'side','shared bytes');

test('a shuffled selection uses full ZIP digests and keeps the carry independent of both squat cameras', async () => {
  const matched = await matchDownloads([front.checksum,side.file,both.checksum,front.file,both.file,side.checksum],rows);
  assert.deepEqual(matched,[side,front,both].map(({row,camera,sha,file}) => ({row,camera,sha,file})));
  const grouped = groupDownloads([both,front,side],rows);
  assert.equal(grouped.length,2);
  assert.equal(grouped[1],both);
  assert.equal(grouped[0].file,side.file);
  assert.equal(grouped[0].alternate,front.file);
  assert.deepEqual(grouped[0].review.alternate,
    {archive_sha256:front.sha,camera:'front',video:front.review.members.video});
  assert.ok(!('alternate' in side.review));
  assert.deepEqual(groupDownloads([front],rows),[front]);
});

test('unmatched, duplicate, oversized and non-builder selections fail before review', async () => {
  const other = fixture(squat,'side','different ZIP');
  const line = await side.checksum.text();
  for (const files of [
    [],[side.file],[side.file,front.checksum],[side.file,side.checksum,other.file,other.checksum],
    [side.file,side.checksum,side.file,front.checksum],[side.file,side.checksum,front.file,side.checksum],
    [side.file,side.checksum,both.file,both.checksum,front.file,front.checksum,other.file,other.checksum],
    [side.file,pin(line.replace('air-squat','curl'))],[side.file,pin(line.replace('air-squat','barbell'))],
    [side.file,pin(line.replace('air-squat','../air-squat'))],[side.file,pin(line+line)],
    [side.file,pin(line.padEnd(257))],[{size:32*1024*1024+1,name:'file.zip'},side.checksum],
    [new File([],'empty.zip'),side.checksum],[side.file,side.checksum,new File(['txt'],'extra.txt')]
  ]) await assert.rejects(matchDownloads(files,rows));
});

test('squat camera pairing refuses mixed evidence, claims, model bytes, paths, clocks and reversed labels', () => {
  const b = front.review;
  for (const change of [
    {shared_files_sha256:undefined},{shared_files_sha256:'3'.repeat(64)},
    {archive_sha256:side.sha},{variation_id:carry.variation_id},{camera:'side'},{alternate:{}},
    {parameters:{...b.parameters,arm_path:'counterbalance'}},{parameters:{...b.parameters,duration_s:4}},
    {members:{...b.members,video:side.review.members.video}},
    ...['glb','recipe','provenance','evidence'].map(key => ({members:{...b.members,[key]:{sha256:'a'.repeat(64)}}}))
  ]) assert.throws(() => groupDownloads([side,{...front,review:{...b,...change}}],rows));
  assert.throws(() => groupDownloads([both,both],rows));
  assert.throws(() => groupDownloads([{...side,camera:'front'}],rows));
});
