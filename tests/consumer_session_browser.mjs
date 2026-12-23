// Manual offline exercise of a checked session and its independently checked
// text-only counterpart. No app, build tools, site storage or server.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from '../studio/capture_evidence.mjs';
import {watchFrames} from '../studio/exercise_playback_checks.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from '../studio/consumer_frames.mjs';
import {checkedTimeline, readPlanes, checkObservation} from '../studio/consumer_planes.mjs';

const [folder, receiptPin, fallbackPin, probe, timelinePin, directory, mode='stock'] = process.argv.slice(2);
if (!directory || !['stock','no-gpu'].includes(mode))
  throw Error('Supply folder, receipt and withdrawn page pins, probed video-only receipt, timeline pin, fresh evidence folder and optional no-gpu.');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
async function checked(name, pin) {
  const bytes = await readFile(join(folder,name));
  assert.equal(hash(bytes),pin,name);
  return bytes;
}
const receipt = JSON.parse(await checked('receipt.json',receiptPin));
const {film, selection, members} = receipt;
assert.equal(receipt.integrity,'PASS');
assert.equal(receipt.decision,'TECHNICAL_PREVIEW');
assert.equal(receipt.public_ready,false);
assert.equal(receipt.development_only,true);
assert.equal(selection.film_id,film.film_id);
assert.deepEqual(selection.binding,film.binding);
assert.ok(!members.some(m => m.role === 'model'));
assert.equal(members.length,9);
const saved = JSON.parse(await checked('session.json',receipt.session_sha256));
assert.equal(saved.film_id,film.film_id);
assert.equal(saved.row.equipment,film.binding.equipment);
assert.equal(saved.row.movementId,film.binding.movementId);
assert.equal(saved.row.position + 1,selection.slot);
assert.equal(saved.row.day,selection.day);
assert.equal(saved.row.fourthDay,selection.fourth_day);
const table = checkedTimeline(JSON.parse(await readFile(probe)),timelinePin,film);
assert.equal(table.video_sha256,members.find(m => m.role === 'video').sha256);
await checked('session.html',receipt.page_sha256);
const fallback = await checked('withdrawn.html',fallbackPin);
assert.doesNotMatch(fallback.toString(),/id="archive"|createObjectURL|preview\.mp4/);
const url = name => pathToFileURL(resolve(folder,name)).href;
const source = url('session.html'), text = url('withdrawn.html');
const view = film.presentation;
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED', mode, session_sha256:receipt.session_sha256, receiptPin, fallbackPin,
  timelinePin, selection, runs:[], errors:[], public_ready:false};
let browser;

async function inspect(width) {
  const touch = width === 320;
  const page = await browser.newPage({viewport:{width,height:touch ? 640 : 768},
    isMobile:touch,hasTouch:touch,offline:true});
  const row = {width,touch,frames:[],planes:[],off_grid:[],restored:[],replay:{},navigation:[]};
  report.runs.push(row);
  const el = id => page.locator('#'+id);
  const press = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  const shot = async name => {
    await page.evaluate(() => scrollTo(0,0));
    await page.screenshot({path:join(out,name+'-'+width+'.png')});
  };
  const ready = () => el('status[data-state=verified]').waitFor();
  const draft = 'Set 1 · draft';
  page.setDefaultTimeout(9000);
  page.on('pageerror', e => report.errors.push(e.message));
  page.on('request', r => {
    if (![source,text].includes(r.url()) && !r.url().startsWith('blob:')) report.errors.push('Unexpected request');
  });
  page.on('console', message => {
    if (message.text().startsWith('leaving ')) row.navigation.push(JSON.parse(message.text().slice(8)));
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  await page.addInitScript(() => {
    const create = URL.createObjectURL.bind(URL);
    window.blobs = [];
    URL.createObjectURL = blob => {
      blobs.push(blob.arrayBuffer().then(async bytes => [blob.type,blob.size,
        Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
          n => n.toString(16).padStart(2,'0')).join('')]));
      return create(blob);
    };
  });
  const layout = async () => {
    const result = await page.evaluate(() => {
      const rect = selector => document.querySelector(selector).getBoundingClientRect();
      const visible = ['video','figcaption','#close','#status','h1','#prescription'].map(rect);
      return {width:innerWidth,height:innerHeight,scroll:document.documentElement.scrollWidth,
        top:Math.min(...visible.map(r => r.top)), bottom:Math.max(...visible.map(r => r.bottom)),
        movie:[rect('video').width,rect('video').height],
        target:Math.min(...['#scrub','#previous','#next','#play','#close','#midpoint']
          .map(rect).map(r => Math.min(r.width,r.height)))};
    });
    assert.equal(result.width,result.scroll);
    assert.ok(result.top >= 0 && result.bottom <= result.height && result.target >= 44,JSON.stringify(result));
    assert.equal(result.movie[0],result.movie[1]);
    assert.ok(result.movie[0] >= (result.width === 640 ? 250 : Math.min(width*.85,440)));
    return result;
  };
  const {presented,seek,pixels} = frameReader(page,view);
  const closed = async () => {
    assert.ok(await el('screen').isHidden() && await el('midpoint').isHidden());
    assert.equal(await page.locator('video').getAttribute('src'),null);
    assert.equal(await el('poster').getAttribute('src'),null);
    assert.equal(await el('frame').textContent(),'');
    assert.equal(await page.locator('#notices details').count(),0);
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
    assert.equal(await el('draft').inputValue(),draft);
    assert.equal(await el('prescription').textContent(),saved.prescription);
  };
  const checkRow = async () => {
    assert.equal(await page.locator('h1').textContent(),saved.displayName);
    assert.equal(await page.locator('.tag').textContent(),saved.row.equipment);
    assert.equal(await el('prescription').textContent(),saved.prescription);
    assert.equal(await page.locator('nav small').textContent(),'Day '+saved.row.day+' · #'+selection.slot);
    assert.equal(await page.locator('select,input[type=file]').count(),0);
    assert.ok(await el('draft').isEditable());
  };
  await page.goto(source);
  await ready();
  await presented(0);
  await checkRow();
  row.layout = await layout();
  row.video = await page.locator('video').evaluate(v =>
    [v.videoWidth,v.videoHeight,v.duration,v.paused,v.loop,v.playbackRate]);
  assert.deepEqual(row.video,[view.width,view.height,view.duration_s,true,false,1]);
  await shot('open');
  await press('#next');
  await presented(1);
  await press('#previous');
  await presented(0);
  await press('#midpoint');
  await presented(view.poster_frame);
  await shot('review');
  const poster = await pixels();
  if (touch) {
    await page.setViewportSize({width:640,height:320});
    row.landscape = await layout();
    assert.equal(await pixels(),poster);
    await shot('landscape');
    await page.setViewportSize({width,height:640});
  }
  await el('draft').fill(draft);
  await el('draft').blur();
  await press('#credits > summary');
  const names = members.filter(m => ['license','attribution'].includes(m.role)).map(m => m.path);
  assert.deepEqual(await page.locator('#notices summary').allTextContents(),names);
  assert.equal(names.length,6);
  assert.equal(await page.locator('#notices pre *').count(),0);
  await press('#credits > summary');
  // Headless Chromium does not consistently hide an occluded tab. Inject the
  // visibility change for deterministic suspension. Exercise real navigation too.
  const hide = () => page.evaluate(() => {
    Object.defineProperty(document,'hidden',{configurable:true,value:true});
    document.dispatchEvent(new Event('visibilitychange'));
    delete document.hidden;
    document.dispatchEvent(new Event('visibilitychange'));
  });
  for (const index of [view.poster_frame,0,view.frames-1,17]) {
    const time = await seek(index);
    const previous = await page.locator('video').getAttribute('src');
    if (index === 0) await press('#close');
    else await hide();
    await closed();
    await press('#resume');
    await ready();
    assert.notEqual(await page.locator('video').getAttribute('src'),previous);
    const restored = await presented(index);
    assert.equal(restored,time);
    const sample = await page.evaluate(readPlanes,view);
    checkObservation(sample,index,restored,view.fps,table);
    row.restored.push({index,restored,...sample});
    assert.equal(await el('draft').inputValue(),draft);
  }
  for (let index=0; index<view.frames; index++) {
    const time = await seek(index);
    const sample = await page.evaluate(readPlanes,view);
    checkObservation(sample,index,time,view.fps,table);
    row.frames.push(time);
    row.planes.push(sample);
  }
  for (const [index,fraction] of [[1,.25],[17,.413],[view.poster_frame,.5],[view.frames-2,.75]]) {
    const time = await seek(index,fraction);
    const sample = await page.evaluate(readPlanes,view);
    checkObservation(sample,index,time,view.fps,table);
    row.off_grid.push({index,fraction,time,...sample});
  }
  await press('#timing > summary');
  for (const [name,run] of [['play',row],['replay',row.replay]]) {
    try {
      await checkPlayback(page,view,seek,press,run,{replay:name === 'replay'});
    } catch (error) {
      if (!(error instanceof assert.AssertionError)) throw error;
      run.playFailure = error.message;
      report.errors.push({width,name,message:error.message});
    }
    const verdict = run.playFailure ? 'incomplete' : 'exact';
    assert.equal(await el('continuous').getAttribute('data-state'),verdict);
    assert.equal(run.playback.before.droppedVideoFrames,run.playback.after.droppedVideoFrames);
  }
  await checkPausedFrames(page,view,press,row.replay);
  await seek(0);
  await press('#play');
  await page.waitForFunction(() => document.querySelector('video').currentTime > .2);
  await hide();
  await closed();
  await press('#resume');
  await ready();
  const resumed = Number(await el('scrub').inputValue());
  assert.ok(resumed > 0 && resumed < view.frames-1);
  row.interrupted = {index:resumed,time:await presented(resumed)};
  checkObservation(await page.evaluate(readPlanes,view),resumed,row.interrupted.time,view.fps,table);
  assert.equal(await el('continuous').getAttribute('data-state'),'idle');
  await press('#access > summary');
  await press('#withdraw');
  await closed();
  assert.equal(await el('status').getAttribute('data-state'),'withdrawn');
  await shot('withdrawn');
  await el('resume').evaluate(button => button.click());
  await hide();
  await closed();
  assert.ok(await el('resume').isHidden());
  await el('draft').fill('Set 2 · draft');
  row.media = await page.evaluate(() => Promise.all(blobs));
  const pair = ['poster','video'].map(role => members.find(m => m.role === role)).map(m => [m.mime,m.bytes,m.sha256]);
  assert.deepEqual(row.media,Array.from({length:6},() => pair).flat());
  row.urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
  assert.deepEqual(row.urls,[12,12]);

  // Reloading a file starts a new visit. Do not use a prior HTML copy as
  // proof of current permission. Verify pagehide teardown on a live player.
  await page.reload();
  await ready();
  await page.evaluate(() => addEventListener('pagehide', () =>
    console.log('leaving '+JSON.stringify([live.ObjectURL,document.querySelector('video').hasAttribute('src')]))));
  await page.goto(text);
  assert.deepEqual(row.navigation,[[0,false]]);
  await checkRow();
  assert.equal(await page.locator('#archive').count(),0);
  assert.equal(await page.evaluate(() => resourceTotals.created.ObjectURL),0);
  await el('draft').fill(draft);
  await closed();
  await shot('text');
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium',args:mode === 'no-gpu' ? ['--disable-gpu'] : []});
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
