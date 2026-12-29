// Private, offline check. Each SHA-256 comes from the trusted local preparation.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from '../studio/capture_evidence.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from '../studio/consumer_frames.mjs';
import {checkedTimeline, checkObservation, readPlanes} from '../studio/consumer_planes.mjs';
import {watchFrames} from '../studio/exercise_playback_checks.mjs';

const [html, pagePin, archive, receiptPath, timelinePin, destination, mode='stock', faults, ...extra] =
  process.argv.slice(2);
assert.ok(destination && ['stock','no-gpu'].includes(mode) && !extra.length &&
  (faults === undefined || faults === 'faults'),
  'Supply page, trusted page SHA, ZIP, probed receive receipt, trusted timeline SHA, new directory, mode and optional faults');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
assert.equal(hash(await readFile(html)), pagePin);
const receipt = JSON.parse(await readFile(receiptPath));
const {film} = receipt, {presentation:view} = film;
const table = checkedTimeline(receipt, timelinePin, film);
const bytes = await readFile(archive);
assert.equal(hash(bytes), film.bundle.sha256);
const report = {status:'NOT VERIFIED', public_ready:false, mode, inspection_sha256:pagePin,
  bundle_sha256:film.bundle.sha256, timeline_sha256:timelinePin, film_id:film.film_id,
  failures:[], runs:[]};
const out = await beginCapture(destination);
let browser;

async function review(width) {
  const touch = width === 320;
  const height = touch ? 640 : 768;
  const page = await browser.newPage({offline:true, viewport:{width,height}, isMobile:touch, hasTouch:touch});
  const el = id => page.locator('#'+id);
  const press = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  page.on('pageerror', e => report.failures.push(e.message));
  page.on('request', r => { if (!/^(file|blob):/.test(r.url())) report.failures.push('External request'); });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  await page.goto(pathToFileURL(resolve(html)).href);
  const run = {width, height, fractional:[], refused:[]};
  report.runs.push(run);
  const {seek, presented} = frameReader(page,view);
  async function open() {
    await el('zip').setInputFiles(resolve(archive));
    await page.locator('#status[data-state=verified]').waitFor({timeout:15000});
    await presented(0);
    assert.equal(await page.evaluate(() => live.ObjectURL), 2);
    assert.ok(await el('saveTiming').isHidden());
  }
  async function download(name) {
    const event = page.waitForEvent('download', {timeout:5000});
    await press('#saveTiming');
    const file = await event;
    assert.equal(file.suggestedFilename(), 'inspection-' + film.film_id.slice(0,12) + '.json');
    const path = join(out, name + '-' + width + '.json');
    await file.saveAs(path);
    const actual = JSON.parse(await readFile(path));
    assert.equal(actual.schema,'fms-consumer-inspection/1');
    assert.equal(actual.public_ready,false);
    assert.equal(actual.development_only,true);
    assert.equal(actual.film_id,film.film_id);
    assert.equal(actual.status,'TECHNICAL_PREVIEW');
    assert.deepEqual(actual.binding,film.binding);
    assert.deepEqual(actual.review,receipt.review);
    assert.deepEqual(actual.files_sha256,{...Object.fromEntries(receipt.files.map(r => [r.path,r.sha256])),
      'manifest.json':film.manifest_sha256});
    assert.equal(actual.bundle_sha256,film.bundle.sha256);
    assert.equal(actual.manifest_sha256,film.manifest_sha256);
    assert.equal(actual.video_sha256,table.video_sha256);
    assert.equal(actual.timeline_sha256,timelinePin);
    assert.deepEqual(actual.presentation,view);
    assert.equal(actual.tolerance_us_exclusive,10);
    return actual;
  }
  const finished = () => page.waitForFunction(() =>
    ['exact','incomplete'].includes(document.getElementById('comparison').dataset.state), null, {timeout:30000});
  await open();
  await press('#midpoint');
  await presented(view.poster_frame);
  await page.screenshot({path:join(out,'poster-'+width+'.png'),fullPage:true});
  for (const [index, fraction] of [[1,.25], [view.poster_frame,.5], [view.frames-2,.75]]) {
    const time = await seek(index,fraction);
    const sample = await page.evaluate(readPlanes, view);
    checkObservation(sample, index, time, view.fps, table);
    run.fractional.push({index, fraction, time, ...sample});
  }
  try {
    await checkPlayback(page, view, seek, press, run);
  } catch (error) {
    if (!(error instanceof assert.AssertionError)) throw error;
    run.playFailure = error.message;
  }
  const {playback, comparison} = await download('play');
  assert.equal(comparison,null);
  assert.deepEqual(playback.callbacks.map(c => c.mediaTime),run.played);
  assert.deepEqual(playback.callbacks.map(c => c.presentedFrames),run.playback.submissions.map(s => s[1]));
  assert.deepEqual(playback.viewport_css_px,[width,height]);
  assert.equal(playback.exact,!run.playFailure);
  assert.equal(playback.initial.mediaTime,0);
  assert.equal(playback.initial.quality.dropped,run.playback.before.droppedVideoFrames);
  assert.equal(playback.final.dropped,run.playback.after.droppedVideoFrames);
  const dropped = run.playback.after.droppedVideoFrames - run.playback.before.droppedVideoFrames;
  const counters = [playback.initial.presentedFrames, ...run.playback.submissions.map(s => s[1])];
  const gaps = counters.slice(1).reduce((total,n,i) => total + n - counters[i] - 1, 0);
  assert.equal(playback.dropped,dropped);
  assert.equal(playback.gaps,gaps);
  assert.equal(playback.result,run.playFailure || dropped || gaps ? 'FAIL' : 'PASS');
  if (playback.result !== 'PASS') report.failures.push({width, gaps, dropped, observed:playback.observed});
  assert.ok(playback.callbacks.every(row => Number.isFinite(row.observed_ms) &&
    Number.isFinite(row.expectedDisplayTime) && Number.isFinite(row.presentationTime) && row.quality));
  const times = playback.animation_ms;
  assert.ok(times.length > 1 && times.every((t,i) => !i || t > times[i-1]));
  run.animation_hz = 1000*(times.length-1)/(times.at(-1)-times[0]);
  await checkPausedFrames(page,view,press,run);
  await page.evaluate(() => {
    const video = document.querySelector('video');
    window.fresh = [];
    const collect = (_,frame) => {
      fresh.push([frame.mediaTime, frame.presentedFrames, video.paused]);
      window.compareHandle = video.requestVideoFrameCallback(collect);
    };
    window.compareHandle = video.requestVideoFrameCallback(collect);
  });
  await press('#pixels');
  await finished();
  const independent = await page.evaluate(() => {
    document.querySelector('video').cancelVideoFrameCallback(compareHandle);
    return fresh;
  });
  assert.equal(await el('comparison').getAttribute('data-state'),'exact',await el('comparison').innerText());
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.screenshot({path:join(out,'checked-'+width+'.png'),fullPage:true});
  const combined = await download('checked');
  assert.deepEqual(combined.playback,playback);
  const {samples,state} = combined.comparison;
  assert.equal(state,'exact');
  assert.equal(independent.length,view.frames);
  assert.equal(samples.length,view.frames);
  for (const [i,sample] of samples.entries()) {
    assert.equal(sample.index,i);
    assert.deepEqual(independent[i],[sample.mediaTime,sample.presentedFrames,true]);
    checkObservation(sample,i,sample.mediaTime,view.fps,table);
  }
  run.comparison = state;
  if (faults) {
    // Change one byte after the browser copied the native frame. The ZIP,
    // presentation times and the separate paused check remain untouched.
    await page.evaluate(pts => {
      const original = VideoFrame.prototype.copyTo;
      VideoFrame.prototype.copyTo = async function(buffer, options) {
        const layout = await original.call(this,buffer,options);
        if (this.timestamp === pts) buffer[0] ^= 1;
        return layout;
      };
      window.restore = () => { VideoFrame.prototype.copyTo = original; };
    }, samples[view.poster_frame].timestamp_us);
    await press('#pixels');
    await finished();
    assert.equal(await el('comparison').getAttribute('data-state'),'incomplete');
    assert.equal(await el('scan').getAttribute('data-state'),'exact');
    const bad = await download('corrupt');
    const wrong = bad.comparison.samples.at(-1);
    assert.equal(wrong.index,view.poster_frame);
    assert.equal(wrong.timestamp_us,samples[wrong.index].timestamp_us);
    assert.notEqual(wrong.sha256,samples[wrong.index].sha256);
    assert.deepEqual(bad.playback,playback);
    run.refused.push(bad.comparison.text);
    await page.screenshot({path:join(out,'mismatch-'+width+'.png'),fullPage:true});
    // Retain the actual bytes and compositor time. Move only the independently
    // reported decoder time onto the exclusive 10 µs boundary at frame zero.
    await page.evaluate(() => {
      restore();
      const {get} = Object.getOwnPropertyDescriptor(VideoFrame.prototype,'timestamp');
      const Native = VideoFrame;
      window.VideoFrame = class extends Native {
        get timestamp() { return get.call(this) + 10; }
      };
      window.restore = () => { window.VideoFrame = Native; };
    });
    await press('#pixels');
    await finished();
    const boundary = await download('boundary');
    assert.equal(boundary.comparison.state,'incomplete');
    assert.equal(boundary.comparison.samples.length,1);
    assert.equal(boundary.comparison.samples[0].sha256,samples[0].sha256);
    assert.equal(boundary.comparison.samples[0].timestamp_us,10);
    assert.equal(boundary.comparison.samples[0].mediaTime,0);
    run.refused.push(boundary.comparison.text);
    await page.evaluate(() => {
      restore();
      const original = VideoFrame.prototype.copyTo, close = VideoFrame.prototype.close;
      window.pending = null;
      window.closedCount = 0;
      VideoFrame.prototype.copyTo = async function(...args) {
        const result = await original.apply(this,args);
        await new Promise(resolve => { window.pending = resolve; });
        return result;
      };
      VideoFrame.prototype.close = function() { closedCount++; close.call(this); };
      window.restore = () => { VideoFrame.prototype.copyTo = original; VideoFrame.prototype.close = close; };
    });
    for (const action of ['pixels','close']) {
      await press('#pixels');
      await page.waitForFunction(() => !!window.pending);
      await press('#'+action);
      const closed = await page.evaluate(() => { pending(); window.pending = null; return closedCount; });
      assert.equal(closed,action === 'pixels' ? 1 : 2);
      if (action === 'pixels') assert.equal((await download('cancelled')).comparison.state,'partial');
      run.refused.push('pending copy on '+action);
    }
    await page.evaluate(() => restore());
    assert.ok(await el('saveTiming').isHidden());
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
    const changed = Buffer.from(bytes);
    changed[Math.floor(bytes.length/2)] ^= 1;
    await el('zip').setInputFiles({name:film.bundle.path,mimeType:'application/zip',buffer:changed});
    await page.locator('#status[data-state=error]').waitFor();
    assert.ok(await el('screen').isHidden());
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
    run.refused.push('altered ZIP');
    await page.evaluate(() => {
      const Native = VideoFrame;
      window.VideoFrame = undefined;
      window.restore = () => { window.VideoFrame = Native; };
    });
    await open();
    assert.ok(await el('pixels').isDisabled());
    assert.equal(await el('comparison').getAttribute('data-state'),'unavailable');
    run.refused.push('missing native API');
    await press('#close');
    await page.evaluate(() => restore());
    await open();
    assert.ok(await el('pixels').isEnabled());
  }
  await press('#close');
  assert.ok(await el('saveTiming').isHidden());
  run.urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL,live.ObjectURL]);
  assert.equal(run.urls[0],run.urls[1]);
  assert.equal(run.urls[2],0);
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium',args:mode === 'no-gpu' ? ['--disable-gpu'] : []});
  report.chromium = browser.version();
  for (const width of [320,960]) await review(width);
  assert.deepEqual(report.failures,[]);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.stack;
  if (error instanceof assert.AssertionError) report.status = 'FAIL';
  throw error;
} finally {
  await finishCapture(out,report,browser);
}
