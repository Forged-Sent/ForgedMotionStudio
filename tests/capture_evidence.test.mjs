import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {beginCapture, finishCapture, publishJourney} from '../studio/capture_evidence.mjs';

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
});

test('a failed browser shutdown still stops the local server and records failure', async () => {
  const out = await folder();
  let stopped = false;
  const browser = {close:async () => {throw Error('test shutdown');}};
  await assert.rejects(finishCapture(out, {status:'PASS'}, browser, {kill:() => {stopped=true;}}), /test shutdown/);
  assert.equal(stopped, true);
  assert.equal(JSON.parse(await readFile(join(out, 'journey.json'))).status, 'NOT VERIFIED');
});
