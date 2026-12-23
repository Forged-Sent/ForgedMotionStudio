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

const [directory, folder, pin, workouts, rowPath, filmId, probePath, mode='stock', scope='row'] = process.argv.slice(2);
if (!probePath || !['stock','no-gpu'].includes(mode) || !['day','row'].includes(scope))
  throw Error('Supply fresh evidence folder, cache, pin, workouts, row, film ID, probe, [stock|no-gpu] [row|day].');
const read = async path => JSON.parse(await readFile(path));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const index = await readFile(join(folder,'cache.json'));
assert.equal(hash(index),pin);
const cache = JSON.parse(index), film = cache.films.find(f => f.film_id === filmId);
const probe = await read(probePath);
assert.equal(probe.film.film_id,filmId);
const table = checkedTimeline(probe,film.decoded_sha256,probe.film);
assert.equal(table.video_sha256,film.files.find(m => m.role === 'video').sha256);
const row = await read(rowPath);
const day = scope === 'day', plan = (await read(workouts))[row.day-1];
const [movement,prescription] = plan.exercises[row.position];
assert.equal(row.movementId,movement);
const view = film.presentation;
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED',mode,scope,cache_sha256:pin,film_id:filmId,timeline_sha256:film.decoded_sha256,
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
    '--row',rowPath,'--film-id',filmId,'--out',target,...(day ? ['--include-day'] : []));
  assert.equal(result.decision,'TECHNICAL_PREVIEW');
  assert.deepEqual(result.review,probe.review);
  assert.deepEqual(result.selection.binding,film.binding);
  assert.equal(result.selection.slot,row.position+1);
  const evidence = {width,height,host_sha256:result.host_sha256,session_sha256:result.session_sha256,
    launches:[],frames:[],fractional:[],requests:[],released:[]};
  if (day) {
    assert.equal(result.schema,'fms-consumer-day-host/1');
    assert.equal(result.exercises,plan.exercises.length);
    evidence.day_sha256 = result.day_sha256;
    evidence.idle = [];
  }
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
  const item = day ? '#set-' + row.position : '#draft';
  const message = day ? '#availability' : '#status';
  const status = (page,state) => page.locator((state === 'verified' ? '#status' : message) +
    '[data-state="'+state+'"]').waitFor();
  const tap = (page, selector) => touch ? page.locator(selector).tap() : page.locator(selector).click();
  async function overview(page, text) {
    assert.equal(await page.locator('#workout h1').innerText(),'Day ' + row.day);
    assert.deepEqual(await page.locator('.exercise h2').allTextContents(),
      plan.exercises.map(([key]) => cache.lookup.movements[key][row.equipment][0]));
    assert.deepEqual(await page.locator('.exercise p').allTextContents(),plan.exercises.map(([,line]) => line));
    assert.equal(await page.locator('li textarea').count(),plan.exercises.length);
    const actions = await page.locator('li').evaluateAll(rows => rows.flatMap((li,i) =>
      li.querySelector('#showFilm:not([hidden])') ? [i] : []));
    assert.deepEqual(actions,text ? [] : [row.position]);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
    assert.ok(await page.locator('#viewer').isHidden());
  }
  async function closed(page, text=draft) {
    assert.equal(await page.locator('video[src],#poster[src]').count(),0);
    assert.ok(await page.locator('#screen').isHidden());
    assert.equal(await page.locator('#notices details').count(),0);
    if (day) {
      await overview(page,await page.locator('#showFilm').isHidden());
      assert.deepEqual(await page.locator('li textarea').evaluateAll(areas => areas.map(a => a.value)),
        plan.exercises.map((_,i) => !text || i === row.position ? text : 'Other ' + i));
    }
    if (!day || await page.locator('video').count()) {
      assert.equal(await page.locator('#frame').textContent(),'');
      assert.equal(await page.locator('#prescription').textContent(),prescription);
    }
    assert.equal(await page.locator(item).inputValue(),text);
    assert.ok(await page.locator(item).isEditable());
    const urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
    evidence.released.push(urls);
    assert.equal(urls[0],urls[1]);
  }
  const shot = async (page,name) => {
    await page.evaluate(() => {
      scrollTo(0,0);
      document.getElementById('viewer')?.scrollTo(0,0);
    });
    await page.screenshot({path:join(out,name+'-'+width+'.png')});
  };
  async function open(url, text=false, idleOnly=false) {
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
    const initial = evidence.requests.length;
    const response = await page.goto(url);
    assert.equal(response.headers()['cache-control'],'no-store');
    const html = await response.text();
    assert.doesNotMatch(html,/id="archive"|unsafe-inline/);
    if (day) {
      for (const f of cache.films) if (f !== film) assert.ok(!html.includes(f.film_id));
      await overview(page,text);
      if (!text && evidence.idle.length === 1) await shot(page,'day');
      for (let i=0;i<plan.exercises.length;i++) {
        const toggle = 'li:nth-child(' + (i+1) + ') summary';
        await tap(page,toggle);
        const input = page.locator('#set-' + i);
        await input.fill(i === row.position ? draft : 'Other ' + i);
        await input.blur();
        await tap(page,toggle);
      }
      const idle = {rows:plan.exercises.length,text,requests:evidence.requests.slice(initial).filter(p => p === 'film'),
        urls:await page.evaluate(() => resourceTotals.created.ObjectURL)};
      evidence.idle.push(idle);
      assert.deepEqual(idle.requests,[]);
      assert.equal(idle.urls,0);
      if (idleOnly) return page;
      if (!text) {
        const box = await page.locator('#showFilm').boundingBox();
        assert.ok(box.width >= 44 && box.height >= 44 && box.x >= 0 && box.x+box.width <= width);
        await tap(page,'#showFilm');
        assert.equal(await page.locator('#viewer textarea').inputValue(),draft);
      }
    } else {
      assert.equal(await page.locator('nav small').textContent(),'Day '+row.day+' · #'+(row.position+1));
      await page.locator('#draft').fill(draft);
      await page.locator('#draft').blur();
    }
    if (!day || !text) {
      assert.equal(await page.locator('.heading .tag').textContent(),row.equipment);
      assert.equal(await page.locator('.heading h1').textContent(),film.binding.displayName);
      assert.equal(await page.locator('#prescription').textContent(),prescription);
    }
    if (!text) {
      await status(page,'verified');
      await frameReader(page,view).presented(0);
    }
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
  assert.match(await lost.locator(message).textContent(),/Cannot verify/);
  await launch();
  const active = await start();
  const page = await open(active.url);
  const press = selector => tap(page,selector);
  const {presented,seek} = frameReader(page,view);
  await press('#midpoint');
  await presented(view.poster_frame);
  await shot(page,'review');
  evidence.layout = await page.evaluate(() => {
    const rect = selector => document.querySelector(selector).getBoundingClientRect();
    return {scroll:document.documentElement.scrollWidth,top:rect('video').top,bottom:rect('figcaption').bottom,
      target:Math.min(...['#scrub','#play','#next','#previous',document.getElementById('back') ? '#back' : '#close']
        .map(s => Math.min(rect(s).width,rect(s).height)))};
  });
  assert.equal(evidence.layout.scroll,width);
  assert.ok(evidence.layout.top >= 0 && evidence.layout.bottom <= height && evidence.layout.target >= 44);
  await press(day ? '#back' : '#close');
  await closed(page);
  if (day) {
    assert.equal(await page.evaluate(() => document.activeElement.id),'showFilm');
    // A direct dialog close can bypass the Back and Escape handlers. Delay
    // the actual checked response until after the close, then reopen.
    let release, seen, deadline;
    const waiting = new Promise(resolve => { release = resolve; });
    const arrived = new Promise((resolve,reject) => {
      seen = resolve;
      deadline = setTimeout(() => reject(Error('No delayed body')),10000);
    });
    const before = await page.evaluate(() => resourceTotals.created.ObjectURL);
    await page.route(active.url+'film', async route => {
      const response = await route.fetch();
      assert.equal(response.status(),200);
      seen();
      await waiting;
      await route.fulfill({response});
    },{times:1});
    try {
      await press('#showFilm');
      await arrived;
      await page.locator('#viewer').evaluate(dialog => dialog.close());
      await page.waitForFunction(() => !!document.querySelector('#workout #access'));
    } finally {
      clearTimeout(deadline);
      release();
    }
    await closed(page);
    assert.equal(await page.evaluate(() => resourceTotals.created.ObjectURL),before);
    await press('#showFilm');
    await status(page,'verified');
    await presented(view.poster_frame);
    await press('#play');
    await page.waitForFunction(() => {
      const movie = document.querySelector('video');
      return !movie.paused && movie.currentTime > movie.duration/2 + .05;
    });
    await page.locator('#viewer').evaluate(dialog => dialog.close());
    await page.waitForFunction(() => !!document.querySelector('#workout #access'));
    await closed(page);
    await press('#showFilm');
    await status(page,'verified');
    await press('#midpoint');
    await presented(view.poster_frame);
    await page.evaluate(() => {
      document.getElementById('viewer').close();
      document.getElementById('showFilm').click();
    });
    await status(page,'verified');
    await presented(view.poster_frame);
    await page.locator(item).fill(draft + ' edited');
    await page.keyboard.press('Escape');
    await closed(page,draft + ' edited');
    await press('#showFilm');
    await status(page,'verified');
    await presented(view.poster_frame);
    assert.equal(await page.locator(item).inputValue(),draft + ' edited');
    await page.locator(item).fill(draft);
    await page.evaluate(() => {
      Object.defineProperty(document,'hidden',{configurable:true,value:true});
      document.dispatchEvent(new Event('visibilitychange'));
      delete document.hidden;
    });
    await closed(page);
    evidence.interruptions = ['direct-pending','direct-playing','rapid-reopen','escape','simulated-hidden'];
  }
  await press(day ? '#showFilm' : '#resume');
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
    // checkPlayback seeks from the final fractional witness back to zero.
    // Include that confirmed first submission in the gap calculation.
    const movie = document.querySelector('video');
    movie.requestVideoFrameCallback((_, {mediaTime,presentedFrames}) => {
      window.pausedStart = {mediaTime,presentedFrames,paused:movie.paused};
    });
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
  evidence.start = await page.evaluate(() => pausedStart);
  assert.ok(evidence.start.paused && Math.abs(evidence.start.mediaTime) < 1e-5);
  const counts = [evidence.start.presentedFrames,...evidence.playback.submissions.map(([,n]) => n)];
  evidence.submissionGaps = counts.slice(1).map((n,i) => n-counts[i]-1).filter(n => n !== 0);
  evidence.drops = evidence.playback.after.droppedVideoFrames - evidence.playback.before.droppedVideoFrames;
  if (day) {
    evidence.dropNotice = await page.locator('#reportedDrops').innerText();
    assert.equal(evidence.dropNotice,'Browser reported ' + evidence.drops +
      ' dropped ' + (evidence.drops === 1 ? 'frame.' : 'frames.'));
    assert.equal(await page.locator('aside > #reportedDrops').count(),evidence.drops > 0 ? 1 : 0);
  }
  // Retain the failure and still run withdrawal, restart and the other width.
  if (evidence.drops !== 0 || evidence.submissionGaps.length ||
      !counts.every(n => Number.isSafeInteger(n) && n > 0))
    report.errors.push({width,message:'Missing compositor submission or reported drop'});

  const peer = await start();
  const other = await open(peer.url);
  const idle = day && await open(active.url,false,true);
  await press('#access > summary');
  await page.locator('#withdraw').scrollIntoViewIfNeeded();
  const button = await page.locator('#withdraw').boundingBox();
  assert.ok(button.height >= 44 && button.width >= 44 && button.x >= 0 && button.x+button.width <= width);
  await page.screenshot({path:join(out,'access-'+width+'.png')});
  const began = Date.now();
  await press('#withdraw');
  const visits = idle ? [page,other,idle] : [page,other];
  await Promise.all(visits.map(p => status(p,'withdrawn')));
  evidence.both_closed_ms = Date.now()-began;
  for (const current of visits) {
    await closed(current);
    assert.ok(await current.locator('#resume').isHidden());
  }
  await shot(page,'withdrawn');
  const count = evidence.requests.length;
  await page.reload();
  await closed(page,'');
  assert.match(await page.locator(message).textContent(),/was withdrawn/);
  await active.stop();
  await peer.stop();
  await launch();
  const cold = await start(true);
  const denied = await open(cold.url,true);
  await closed(denied);
  assert.match(await denied.locator(message).textContent(),/was withdrawn/);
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
