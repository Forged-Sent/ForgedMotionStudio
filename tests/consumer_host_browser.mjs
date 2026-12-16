// Private manual check. Only disposable hosts created inside this capture
// receive a withdrawal. Both the installed cache and app inputs stay read-only.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from '../studio/capture_evidence.mjs';
import {watchFrames} from '../studio/exercise_playback_checks.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from '../studio/consumer_frames.mjs';
import {checkedTimeline, readPlanes, checkObservation} from '../studio/consumer_planes.mjs';

const [directory, folder, pin, workouts, rowPath, filmId, probePath, mode='stock'] = process.argv.slice(2);
if (!probePath || !['stock','no-gpu'].includes(mode))
  throw Error('Supply fresh evidence folder, cache, cache pin, workouts, row, film ID, video probe and optional no-gpu.');
const read = async path => JSON.parse(await readFile(path));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const index = await readFile(join(folder,'cache.json'));
assert.equal(hash(index),pin);
const film = JSON.parse(index).films.find(f => f.film_id === filmId);
const probe = await read(probePath);
assert.equal(probe.film.film_id,filmId);
const table = checkedTimeline(probe,film.decoded_sha256,probe.film);
assert.equal(table.video_sha256,film.files.find(m => m.role === 'video').sha256);
const row = await read(rowPath);
const [movement,prescription] = (await read(workouts))[row.day-1].exercises[row.position];
assert.equal(row.movementId,movement);
const view = film.presentation;
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED',mode,cache_sha256:pin,film_id:filmId,timeline_sha256:film.decoded_sha256,
  row,public_ready:false,runs:[],errors:[]};
const workers = new Set();
let browser;

async function cli(...args) {
  const worker = spawn('python',['-B','-S','-u','studio/consumer_host.py',...args],
    {windowsHide:true,stdio:['ignore','pipe','inherit']});
  workers.add(worker);
  const running = args[0] === 'serve';
  const exit = new Promise(resolve => worker.once('exit',code => { workers.delete(worker); resolve(code); }));
  const start = new Promise((resolve,reject) => {
    let text = '';
    worker.stdout.on('data',chunk => {
      text += String(chunk);
      if (text.includes('\n')) resolve(text);
    });
    worker.once('error',reject);
    worker.once('exit',code => reject(Error('Host exited ' + code)));
  });
  const result = JSON.parse(await start);
  if (!running) assert.equal(await exit,0);
  assert.equal(result.public_ready,false);
  assert.equal(result.development_only,true);
  assert.equal(result.film_id,filmId);
  assert.deepEqual(result.row,row);
  if (running) assert.match(result.url,/^http:\/\/127\.0\.0\.1:\d+\/$/);
  return {result,stop:async () => { worker.kill(); await exit; }};
}

async function run(width) {
  const touch = width === 320, height = touch ? 640 : 768;
  const target = join(out,'host-' + width);
  const {result} = await cli('prepare',folder,'--cache-sha256',pin,'--workouts',workouts,
    '--row',rowPath,'--film-id',filmId,'--out',target);
  assert.equal(result.decision,'TECHNICAL_PREVIEW');
  assert.deepEqual(result.review,probe.review);
  assert.deepEqual(result.selection.binding,film.binding);
  assert.equal(result.selection.slot,row.position+1);
  const evidence = {width,height,host_sha256:result.host_sha256,session_sha256:result.session_sha256,
    launches:[],frames:[],fractional:[],requests:[],released:[]};
  report.runs.push(evidence);
  async function start(withdrawn=false) {
    const state = await cli('serve',target,'--host-sha256',result.host_sha256,'--cache',folder);
    const {url,...decision} = state.result;
    evidence.launches.push(decision.decision);
    if (!withdrawn) assert.deepEqual(decision,result);
    else {
      assert.equal(decision.reason,'WITHDRAWN');
      assert.equal(decision.decision,'TEXT_ONLY');
      assert.ok(!decision.selection);
    }
    return {url,stop:state.stop};
  }
  const launch = async () => {
    await browser?.close();
    browser = await chromium.launch({channel:'chromium',args:mode === 'no-gpu' ? ['--disable-gpu'] : []});
    report.chromium = browser.version();
  };
  const draft = 'Test draft ' + width;
  const status = (page,state) => page.locator('#status[data-state="'+state+'"]').waitFor();
  async function closed(page, text=draft) {
    assert.equal(await page.locator('video').getAttribute('src'),null);
    assert.equal(await page.locator('#poster').getAttribute('src'),null);
    assert.ok(await page.locator('#screen').isHidden());
    assert.equal(await page.locator('#notices details').count(),0);
    assert.equal(await page.locator('#frame').textContent(),'');
    assert.equal(await page.locator('#prescription').textContent(),prescription);
    assert.equal(await page.locator('#draft').inputValue(),text);
    assert.ok(await page.locator('#draft').isEditable());
    const urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
    evidence.released.push(urls);
    assert.equal(urls[0],urls[1]);
  }
  const shot = async (page,name) => {
    await page.evaluate(() => scrollTo(0,0));
    await page.screenshot({path:join(out,name+'-'+width+'.png')});
  };
  async function open(url, text=false) {
    const page = await browser.newPage({viewport:{width,height},isMobile:touch,hasTouch:touch});
    page.setDefaultTimeout(10000);
    page.on('pageerror',e => report.errors.push(e.message));
    await page.addInitScript(trackResources);
    await page.addInitScript(watchFrames);
    await page.route('**/*',route => {
      const request = route.request(), path = request.url();
      if (path.startsWith('blob:'+url)) return route.continue();
      if (!path.startsWith(url) || !['','current','film','withdraw'].includes(path.slice(url.length))) {
        report.errors.push('Unexpected request');
        return route.abort();
      }
      evidence.requests.push(path.slice(url.length));
      return route.continue();
    });
    const response = await page.goto(url);
    assert.equal(response.headers()['cache-control'],'no-store');
    assert.doesNotMatch(await response.text(),/id="archive"|unsafe-inline/);
    assert.equal(await page.locator('.tag').textContent(),row.equipment);
    assert.equal(await page.locator('h1').textContent(),film.binding.displayName);
    assert.equal(await page.locator('nav small').textContent(),'Day '+row.day+' · #'+(row.position+1));
    assert.equal(await page.locator('#prescription').textContent(),prescription);
    if (!text) {
      await status(page,'verified');
      await frameReader(page,view).presented(0);
    }
    await page.locator('#draft').fill(draft);
    await page.locator('#draft').blur();
    return page;
  }

  // Losing the host is different from a confirmed withdrawal. A legitimate
  // cold start must still work and needs both a new host and a new browser.
  await launch();
  const first = await start();
  const lost = await open(first.url);
  await first.stop();
  await status(lost,'error');
  await closed(lost);
  assert.match(await lost.locator('#status').textContent(),/Cannot verify/);
  await launch();
  const active = await start();
  const page = await open(active.url);
  const press = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  const {presented,seek} = frameReader(page,view);
  await press('#midpoint');
  await presented(view.poster_frame);
  await shot(page,'review');
  evidence.layout = await page.evaluate(() => {
    const rect = selector => document.querySelector(selector).getBoundingClientRect();
    return {scroll:document.documentElement.scrollWidth,top:rect('video').top,bottom:rect('figcaption').bottom,
      target:Math.min(...['#scrub','#play','#next','#previous','#close']
        .map(s => Math.min(rect(s).width,rect(s).height)))};
  });
  assert.equal(evidence.layout.scroll,width);
  assert.ok(evidence.layout.top >= 0 && evidence.layout.bottom <= height && evidence.layout.target >= 44);
  await press('#close');
  await closed(page);
  await press('#resume');
  await status(page,'verified');
  await presented(view.poster_frame);
  for (let i=0;i<view.frames;i++) {
    const time = await seek(i), sample = await page.evaluate(readPlanes,view);
    checkObservation(sample,i,time,view.fps,table);
    evidence.frames.push({time,...sample});
  }
  for (const [index,fraction] of [[1,.25],[17,.413],[view.poster_frame,.5],[view.frames-2,.75]]) {
    const time = await seek(index,fraction), sample = await page.evaluate(readPlanes,view);
    checkObservation(sample,index,time,view.fps,table);
    evidence.fractional.push({index,fraction,time,...sample});
  }
  await press('#timing > summary');
  // Record animation callbacks separately. They are useful for diagnosing
  // timing gaps, never a substitute for missing video presentation callbacks.
  await page.evaluate(() => {
    window.animationTimes = [];
    const tick = t => {
      animationTimes.push(t);
      window.animationRequest = requestAnimationFrame(tick);
    };
    window.animationRequest = requestAnimationFrame(tick);
  });
  try {
    await checkPlayback(page,view,seek,press,evidence);
  } catch (error) {
    if (!(error instanceof assert.AssertionError)) throw error;
    evidence.playFailure = error.message;
    report.errors.push({width,message:error.message});
  } finally {
    evidence.animationTimes = await page.evaluate(() => {
      cancelAnimationFrame(animationRequest);
      return animationTimes;
    });
  }
  await checkPausedFrames(page,view,press,evidence);
  assert.equal(evidence.playback.before.droppedVideoFrames,evidence.playback.after.droppedVideoFrames);

  const peer = await start();
  const other = await open(peer.url);
  await press('#access > summary');
  await page.locator('#withdraw').scrollIntoViewIfNeeded();
  const button = await page.locator('#withdraw').boundingBox();
  assert.ok(button.height >= 44 && button.width >= 44 && button.x >= 0 && button.x+button.width <= width);
  await page.screenshot({path:join(out,'access-'+width+'.png')});
  const began = Date.now();
  await press('#withdraw');
  await Promise.all([page,other].map(p => status(p,'withdrawn')));
  evidence.both_closed_ms = Date.now()-began;
  for (const current of [page,other]) {
    await closed(current);
    assert.ok(await current.locator('#resume').isHidden());
  }
  await shot(page,'withdrawn');
  const count = evidence.requests.length;
  await page.reload();
  await closed(page,'');
  assert.match(await page.locator('#status').textContent(),/was withdrawn/);
  await active.stop();
  await peer.stop();
  await launch();
  const cold = await start(true);
  const denied = await open(cold.url,true);
  await closed(denied);
  assert.match(await denied.locator('#status').textContent(),/was withdrawn/);
  assert.doesNotMatch(await denied.content(),/createObjectURL|connect-src|preview\.mp4/);
  evidence.after = evidence.requests.slice(count);
  assert.deepEqual(evidence.after,['','']);
  await shot(denied,'cold');
  await cold.stop();
}

try {
  for (const width of [320,960]) await run(width);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  if (error instanceof assert.AssertionError) report.status = 'FAIL';
  report.failure = error.stack || error.message;
  throw error;
} finally {
  for (const worker of workers) worker.kill();
  await finishCapture(out,report,browser);
}
