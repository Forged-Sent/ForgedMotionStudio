import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {test} from 'node:test';
import {mkdir, mkdtemp, readFile, readdir, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';
import {beginCapture, finishCapture, publishJourney, uniqueCapture} from '../studio/capture_evidence.mjs';

async function folder() {
  const root = process.env.FMS_EVIDENCE_ROOT || 'outputs';
  await mkdir(root, {recursive:true});
  return mkdtemp(join(root, 'evidence-test-'));
}

test('a failed rerun cannot reuse a folder or replace a passing journey', async () => {
  const out = await folder();
  const path = join(out, 'journey.json');
  await writeFile(path, '{"status":"PASS"}', {flag:'wx'});
  await assert.rejects(beginCapture(out), {code:'EEXIST'});
  await assert.rejects(publishJourney(out, {status:'NOT VERIFIED'}), {code:'EEXIST'});
  assert.equal(await readFile(path, 'utf8'), '{"status":"PASS"}');
});

test('the first complete writer wins a publication race', async () => {
  const out = await folder();
  const reports = [1, 2].map(id => ({id, rows:Array(4096).fill(id)}));
  const writes = await Promise.allSettled(reports.map(r => publishJourney(out, r)));
  assert.equal(writes.filter(w => w.status === 'fulfilled').length, 1);
  assert.deepEqual(JSON.parse(await readFile(join(out, 'journey.json'))),
    reports[writes.findIndex(w => w.status === 'fulfilled')]);
  assert.deepEqual(await readdir(out), ['journey.json']);
});

test('legacy smoke names are exclusive, and simultaneous runs get distinct folders', async () => {
  const parent = await folder();
  const [one,two] = await Promise.all([uniqueCapture(parent,'athlete'),uniqueCapture(parent,'athlete')]);
  assert.notEqual(one,two);
  await publishJourney(one,{status:'IN PROGRESS'},'progress-low-arm-4.json');
  await finishCapture(one,{status:'PASS'},null,null,'report.json');
  await assert.rejects(finishCapture(one,{status:'NOT VERIFIED'},null,null,'report.json'), {code:'EEXIST'});
  await assert.rejects(publishJourney(two,{},'../report.json'),/filename/);
  assert.equal(JSON.parse(await readFile(join(one,'report.json'))).status,'PASS');
  assert.deepEqual((await readdir(one)).sort(),['progress-low-arm-4.json','report.json']);
  assert.deepEqual(await readdir(two),[]);
});

test('an unserializable report cannot publish a partial receipt', async () => {
  const out = await folder();
  await assert.rejects(publishJourney(out,{status:'PASS',value:1n}), TypeError);
  assert.deepEqual(await readdir(out),[]);
});

test('a failed browser shutdown still stops the local server and records failure', async () => {
  const out = await folder();
  let stopped = false;
  const browser = {close:async () => {throw Error('test shutdown');}};
  await assert.rejects(finishCapture(out, {status:'PASS'}, browser, {kill:() => {stopped=true;}}), /test shutdown/);
  assert.equal(stopped, true);
  assert.equal(JSON.parse(await readFile(join(out, 'journey.json'))).status, 'NOT VERIFIED');
});

test('squat capture refuses even a partial prior run before starting a server or browser', async () => {
  const capture = fileURLToPath(new URL('../studio/capture.mjs', import.meta.url));
  const run = '1'.repeat(32);
  for (const [name,args] of [
    ['preview.json', ['--timed',run]],
    ['side-bottom.png', ['--timed',run]],
    ['frames-three/0000.png', ['--timed',run]],
    ['frames-front/0001.png', ['--timed',run,'front']],
    ['hold-check-side/0000.png', ['--timed-hold-check',run,'side','0']],
    ['comparison/frames.json', ['--staged-contact',run]],
  ]) {
    const cwd = await folder();
    const stage = join(cwd,'work','squat-builds',run);
    const previous = join(stage,name);
    await mkdir(join(previous,'..'),{recursive:true});
    await writeFile(previous,'preserved',{flag:'wx'});
    const before = await readdir(stage,{recursive:true});
    await assert.rejects(promisify(execFile)(process.execPath,[capture,...args],
      {cwd,windowsHide:true,timeout:15000}), /Capture evidence already exists/);
    assert.deepEqual(await readdir(stage,{recursive:true}),before);
    assert.equal(await readFile(previous,'utf8'),'preserved');
  }
});
