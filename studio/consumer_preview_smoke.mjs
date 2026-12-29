// Manual proof for a single workout page. No library, app checkout or server at playback.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from './capture_evidence.mjs';
import {watchFrames} from './exercise_playback_checks.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from './consumer_frames.mjs';

const [receipt, pin, html, directory, mode='stock'] = process.argv.slice(2);
if (!directory || !['stock','no-gpu'].includes(mode))
  throw Error('Supply the select receipt, its SHA-256, HTML page, fresh evidence directory and optional no-gpu.');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const raw = await readFile(receipt);
assert.equal(hash(raw), pin, 'Unverified selection receipt');
const {preview, selection, film, integrity} = JSON.parse(raw);
assert.equal(integrity, 'PASS');
assert.equal(preview.schema, 'fms-consumer-preview/1');
assert.equal(preview.development_only, true);
assert.equal(preview.public_ready, false);
assert.deepEqual(preview.selection, selection);
assert.equal(selection.film_id, film.film_id);
assert.deepEqual(selection.binding, film.binding);
assert.equal(film.status, 'TECHNICAL_PREVIEW');
assert.equal(film.public_ready, false);
assert.equal(hash(await readFile(html)), preview.player_sha256, 'Unverified HTML');
const source = pathToFileURL(resolve(html)).href;
const view = film.presentation;
const media = role => preview.members.find(m => m.role === role);
assert.equal(media('model'), undefined);
const report = {status:'NOT VERIFIED', mode, selection, receipt_sha256:pin,
  player_sha256:preview.player_sha256, public_ready:false, errors:[], runs:[]};
const out = await beginCapture(directory);
let browser;

async function inspect(width) {
  const touch = width === 320;
  const page = await browser.newPage({viewport:{width,height:touch ? 640 : 768},
    isMobile:touch,hasTouch:touch,offline:true});
  const row = {width, touch, frames:[], rgba:[], off_grid:[], replay:{}, refused:[]};
  report.runs.push(row);
  const el = id => page.locator('#' + id);
  const press = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  const shot = name => page.screenshot({path:join(out,name + '-' + width + '.png')});
  page.setDefaultTimeout(9000);
  page.on('pageerror', e => report.errors.push(e.message));
  page.on('request', r => {
    if (r.url() !== source && !r.url().startsWith('blob:')) report.errors.push('Unexpected request');
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  await page.addInitScript(() => {
    const create = URL.createObjectURL.bind(URL);
    window.blobs = [];
    URL.createObjectURL = blob => {
      blobs.push(blob.arrayBuffer().then(async b => [blob.type, blob.size,
        Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)),
          n => n.toString(16).padStart(2,'0')).join('')]));
      return create(blob);
    };
  });
  await page.goto(source);
  await el('status[data-state=verified]').waitFor();
  const {presented, seek, pixels} = frameReader(page, view);
  await presented(0);
  assert.equal(await el('name').innerText(), selection.binding.displayName);
  assert.equal(await el('setup').textContent(), selection.binding.equipment);
  assert.equal(await el('movement').innerText(), selection.binding.movementId);
  assert.equal(await el('position').textContent(), 'Day ' + selection.day + ' · #' + selection.slot);
  assert.equal(await el('filmId').textContent(), selection.film_id);
  assert.equal(await el('libraryId').textContent(), selection.library_sha256);
  assert.match(await el('context').innerText(), new RegExp('Fourth day ' + (selection.fourth_day ? 'on' : 'off')));
  assert.equal(await page.locator('select,input[type=file]:visible').count(), 0);
  assert.ok(await el('zip').isDisabled() && await el('saveTiming').isHidden());
  row.media = await page.evaluate(() => Promise.all(blobs.splice(0)));
  assert.deepEqual(row.media, [media('poster'),media('video')].map(m => [m.mime,m.bytes,m.sha256]));
  row.video = await page.locator('video').evaluate(v =>
    [v.videoWidth,v.videoHeight,v.duration,v.paused,v.loop,v.playbackRate]);
  assert.deepEqual(row.video,[view.width,view.height,view.duration_s,true,false,1]);
  const layout = () => page.evaluate(() => {
    const rect = id => document.querySelector(id).getBoundingClientRect();
    const visible = ['video','figcaption','#close','#caution','#position','#status'].map(rect);
    return {width:innerWidth, height:innerHeight, scroll:document.documentElement.scrollWidth,
      top:Math.min(...visible.map(r => r.top)), bottom:Math.max(...visible.map(r => r.bottom)),
      video:rect('video').width, target:Math.min(...['#scrub','#close','#play','#previous','#next',
        '#midpoint','#checkFrames'].map(rect).map(r => Math.min(r.width,r.height)))};
  });
  row.layout = await layout();
  assert.equal(row.layout.scroll,width);
  assert.ok(row.layout.top >= 0 && row.layout.bottom <= row.layout.height && row.layout.target >= 44);
  assert.ok(row.layout.video >= Math.min(width * .85,440));
  await shot('open');
  await press('#next');
  await presented(1);
  await press('#previous');
  await presented(0);
  await press('#midpoint');
  await presented(view.poster_frame);
  row.poster = await pixels();
  await page.evaluate(() => scrollTo(0,0));
  await shot('review');
  if (touch) {
    await page.setViewportSize({width:640,height:320});
    row.landscape = await layout();
    assert.ok(row.landscape.scroll === 640 && row.landscape.top >= 0 &&
      row.landscape.bottom <= 320 && row.landscape.video >= 250);
    assert.equal(await pixels(),row.poster);
    await shot('landscape');
    await page.setViewportSize({width,height:640});
  }
  await el('scrub').press('End');
  await presented(view.frames-1);
  await el('scrub').press('Home');
  await presented(0);
  for (let index=0; index<view.frames; index++) {
    row.frames.push(await seek(index));
    row.rgba.push(await pixels());
  }
  assert.equal(row.rgba[view.poster_frame],row.poster);
  assert.notEqual(row.rgba[0],row.poster);
  for (const [index,fraction] of [[1,.25],[17,.413],[view.poster_frame,.5],[view.frames-2,.75]]) {
    const time = await seek(index,fraction);
    assert.equal(await pixels(),row.rgba[index]);
    row.off_grid.push({index,fraction,time});
  }
  for (const [name,run] of [['play',row],['replay',row.replay]]) {
    const replay = name === 'replay';
    try {
      await checkPlayback(page,view,seek,press,run,{replay});
    } catch (e) {
      if (!(e instanceof assert.AssertionError)) throw e;
      run.playFailure = e.message;
      report.errors.push({width,name,message:e.message});
    }
    await el('saveTiming').waitFor();
    const expected = run.playFailure ? 'incomplete' : 'exact';
    assert.equal(await el('continuous').getAttribute('data-state'),expected);
    assert.equal(await el('timingBrief').getAttribute('data-state'),expected);
    await page.evaluate(() => scrollTo(0,0));
    await shot(name);
    const event = page.waitForEvent('download');
    await press('#saveTiming');
    const download = await event;
    assert.equal(download.suggestedFilename(),'playback-timing.json');
    const path = join(out,name + '-' + width + '.json');
    await download.saveAs(path);
    const bytes = await readFile(path);
    const timing = JSON.parse(bytes);
    run.download_sha256 = hash(bytes);
    assert.equal(timing.schema,'fms-consumer-timing/1');
    assert.deepEqual(timing.selection,selection);
    assert.equal(timing.public_ready,false);
    assert.equal(timing.video_sha256,media('video').sha256);
    assert.equal(timing.bundle_sha256,preview.bundle.sha256);
    assert.equal(timing.continuous,run.playFailure ? 'FAIL' : 'PASS');
    assert.equal(timing.initial_media_time_s,0);
    assert.deepEqual(timing.callbacks.map(c => c.mediaTime),run.played.slice(replay ? 1 : 0));
    assert.deepEqual(timing.callbacks.map(c => c.presentedFrames),
      run.playback.submissions.slice(replay ? 1 : 0).map(s => s[1]));
    run.observed = new Set([0,...run.played.map(t => Math.round(t*view.fps))]).size;
    assert.equal(timing.observed,run.observed);
    assert.deepEqual(await page.evaluate(() => Promise.all(blobs.splice(0))),
      [['application/json',bytes.length,run.download_sha256]]);
    await page.evaluate(() => scrollTo(0,0));
  }
  await checkPausedFrames(page,view,press,row.replay);
  assert.ok(await el('saveTiming').isVisible());
  await press('#credits > summary');
  await press('#notices details:first-child > summary');
  assert.deepEqual(await page.locator('#notices summary').allTextContents(),
    preview.members.filter(m => ['license','attribution'].includes(m.role)).map(m => m.path));
  assert.ok(await page.locator('#notices pre').first().innerText());
  assert.equal(await page.locator('#notices pre *').count(),0);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
  await press('#close');
  const closed = async () => {
    assert.ok(await el('screen').isHidden() && await el('saveTiming').isHidden());
    assert.equal(await el('saveTiming').getAttribute('href'),null);
    assert.equal(await page.locator('#notices details').count(),0);
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
  };
  await closed();
  // Replace one byte in each member of the in-memory, non-executable archive.
  // No damaged input may create even a provisional object URL.
  const flip = member => el('archive').evaluate((el,index) => {
    const bytes = atob(el.textContent);
    el.textContent = btoa(bytes.slice(0,index) + String.fromCharCode(bytes.charCodeAt(index)^1) + bytes.slice(index+1));
  }, member.start + Math.floor(member.bytes/2));
  for (const member of preview.members) {
    await flip(member);
    await press('#reopen');
    await el('status[data-state=error]').waitFor();
    await closed();
    assert.equal(await page.evaluate(() => blobs.length),0);
    row.refused.push(member.path);
    await flip(member);
  }
  await press('#reopen');
  await presented(0);
  assert.equal(await pixels(),row.rgba[0]);
  await press('#play');
  await page.waitForFunction(() => document.querySelector('video').currentTime > .2);
  await page.evaluate(() => dispatchEvent(new Event('pagehide')));
  await closed();
  row.urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
  assert.equal(row.urls[0],row.urls[1]);
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium', args:mode === 'no-gpu' ? ['--disable-gpu'] : []});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width);
  assert.deepEqual(report.runs[0].rgba,report.runs[1].rgba);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (e) {
  if (e instanceof assert.AssertionError) report.status = 'FAIL';
  report.failure = e.stack || e.message;
  throw e;
} finally {
  await finishCapture(out,report,browser);
}
