// Manual stress check, separate from ordinary offline playback. All faults
// are injected only after the unmodified page has presented its first frame.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from '../studio/capture_evidence.mjs';
import {watchFrames} from '../studio/exercise_playback_checks.mjs';
import {frameReader} from '../studio/consumer_frames.mjs';
import {checkedTimeline, readPlanes, checkObservation} from '../studio/consumer_planes.mjs';
import {interruptions} from '../studio/consumer_recovery.mjs';

const [folder, pin, probeFile, timeline, directory] = process.argv.slice(2);
if (!directory) throw Error('Supply session folder, receipt pin, probed video-only receipt, timeline pin and fresh evidence folder.');
const hash = data => createHash('sha256').update(data).digest('hex');
const raw = await readFile(join(folder,'receipt.json'));
assert.equal(hash(raw),pin);
const {page_sha256,film,decision,public_ready,members} = JSON.parse(raw);
assert.equal(decision,'TECHNICAL_PREVIEW');
assert.equal(public_ready,false);
const html = resolve(folder,'session.html');
assert.equal(hash(await readFile(html)),page_sha256);
const source = pathToFileURL(html).href;
const table = checkedTimeline(JSON.parse(await readFile(probeFile)),timeline,film);
const view = film.presentation;
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED',receipt_sha256:pin,page_sha256,timeline,public_ready:false,runs:[],errors:[]};
let browser;

async function inspect(width) {
  const result = {width,restores:[],races:[],failures:[],visits:[]};
  report.runs.push(result);
  const page = await browser.newPage({offline:true,viewport:{width,height:width === 320 ? 640 : 768},
    hasTouch:width === 320,isMobile:width === 320});
  page.setDefaultTimeout(8000);
  page.on('pageerror', e => report.errors.push(e.message));
  page.on('request', r => {
    if (r.url() !== source && !r.url().startsWith('blob:')) report.errors.push('Unexpected request');
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  const {seek,presented} = frameReader(page,view);
  const click = id => page.evaluate(id => document.getElementById(id).click(),id);
  const wait = state => page.locator('#status[data-state="'+state+'"]').waitFor();
  const verified = async index => {
    await wait('verified');
    const time = await presented(index);
    assert.equal(await page.evaluate(() => live.ObjectURL),2);
    return time;
  };
  const fresh = async () => {
    await page.goto(source);
    await verified(0);
    await page.locator('#draft').fill('unchanged draft');
  };
  const cleared = async reason => {
    await wait(reason);
    const observed = await page.evaluate(() => {
      const el = id => document.getElementById(id);
      const video = document.querySelector('video');
      return {live:live.ObjectURL,paused:video.paused,source:video.hasAttribute('src') || el('poster').hasAttribute('src'),
        hidden:['screen','midpoint','timing','close','credits','checks'].every(id => el(id).hidden),
        residue:['continuous','scan','checks','frame','notices'].map(id => el(id).textContent).join(''),
        archive:!!el('archive'),resume:!el('resume').hidden,draft:el('draft').value};
    });
    assert.deepEqual(observed,{live:0,paused:true,source:false,hidden:true,residue:'',
      archive:reason !== 'withdrawn',resume:reason !== 'withdrawn',draft:'unchanged draft'});
  };
  const account = async () => {
    const counts = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
    assert.equal(counts[0],counts[1]);
    result.visits.push(counts);
  };
  await fresh();
  // No altered timestamps for this sweep. Every restore gets a new source.
  for (let i=0; i<view.frames; i++) {
    await seek(i);
    const first = await page.locator('video').getAttribute('src');
    await click('close');
    await cleared('closed');
    await click('resume');
    const time = await verified(i);
    assert.notEqual(await page.locator('video').getAttribute('src'),first);
    const sample = await page.evaluate(readPlanes,view);
    checkObservation(sample,i,time,view.fps,table);
    const seek_time_s = await page.locator('video').evaluate(video => video.currentTime);
    assert.equal(Math.floor(seek_time_s * view.fps + 1e-6),i);
    result.restores.push({index:i,time,seek_time_s,...sample});
  }
  await click('close');
  await account();

  // Refuse a staled ZIP and failures after digest verification. A suppressed
  // seek completion or shifted callback must expire in the restore window.
  await fresh();
  await seek(view.poster_frame);
  await click('close');
  await page.evaluate(interruptions);
  for (const stage of ['archive','image/png','video/mp4','restore-time','restore-seeked']) {
    await page.evaluate(stage => {
      if (stage === 'archive') {
        const el = document.getElementById('archive');
        probe.archive = el.textContent;
        el.textContent = 'A' + el.textContent.slice(1);
      }
      probe.next = stage;
      probe.start = performance.now();
    },stage);
    await click('resume');
    await cleared('error');
    const ms = await page.evaluate(() => {
      if (probe.archive) document.getElementById('archive').textContent = probe.archive;
      probe.next = null;
      return performance.now()-probe.start;
    });
    result.failures.push({stage,ms});
    await click('resume');
    await verified(view.poster_frame);
    await click('close');
  }
  await account();
  for (const stage of ['digest','poster','video']) {
    for (const action of ['replace','withdraw']) {
      await fresh();
      await click('close');
      await page.evaluate(interruptions);
      await page.evaluate(({stage,count}) => {
        probe.next = stage;
        probe.atHash = count + 1; // Whole archive and the final member.
      },{stage,count:members.length});
      await click('resume');
      await page.waitForFunction(stage => probe.waiting === stage,stage);
      const pending = await page.evaluate(() => [live.ObjectURL,document.getElementById('status').dataset.state,
        document.getElementById('screen').hidden]);
      assert.deepEqual(pending,[{digest:0,poster:1,video:2}[stage],'checking',true]);
      if (action === 'withdraw') await click('withdraw');
      else {
        await click('close');
        await cleared('closed');
        await click('resume');
        await verified(0);
      }
      const late = await page.evaluate(async () => {
        const movie = document.querySelector('video');
        const before = probe.hashes, src = movie.getAttribute('src');
        probe.release?.();
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        return [probe.hashes-before,movie.getAttribute('src') !== src];
      });
      assert.deepEqual(late,[0,false]);
      if (action === 'replace') {
        await verified(0);
        await click('withdraw');
      }
      await click('resume');
      await cleared('withdrawn');
      result.races.push({stage,action,pending,late});
      await account();
    }
  }
  for (const when of ['playing','scanning','closed']) {
    await fresh();
    if (when === 'playing') {
      await click('play');
      await page.waitForFunction(() => document.querySelector('video').currentTime > .15);
    } else if (when === 'scanning') {
      await click('checkFrames');
      await page.waitForFunction(() => document.getElementById('scan').dataset.state === 'running');
    } else await click('close');
    await click('withdraw');
    await click('resume');
    await cleared('withdrawn');
    result.races.push({stage:when,action:'withdraw'});
    await account();
  }
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium'});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  if (error instanceof assert.AssertionError) report.status = 'FAIL';
  report.failure = error.stack || error.message;
  throw error;
} finally {
  await finishCapture(out,report,browser);
}
