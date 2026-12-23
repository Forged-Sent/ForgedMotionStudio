// Manual Chromium test of the five-film authoring fixture. Restart only this test's own loopback server.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from '../studio/capture_evidence.mjs';
import {watchFrames} from '../studio/exercise_playback_checks.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from '../studio/consumer_frames.mjs';

const [directory, selection, expected, reference, ...args] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const raw = await readFile(selection);
assert.equal(hash(raw),expected);
const choice = JSON.parse(raw);
assert.equal(choice.films.length,5);
assert.equal(choice.films.filter(f => f.include_model).length,1);
const run = args.indexOf('--film-run');
assert.ok(run >= 0 && args.includes('--authoring') && !args.includes('--port'));
const position = args.indexOf('--authoring');
const catalog = await readFile(join(args[position+2],'catalog.json'));
assert.equal(hash(catalog),choice.catalog_sha256);
const films = JSON.parse(catalog).films;
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED',errors:[],runs:[],public_ready:false};
let browser, server, origin, archive;

async function restart(state) {
  if (server) {
    const closed = new Promise(resolve => server.once('exit',resolve));
    server.kill();
    await closed;
  }
  const options = state === 'disconnected' ? [] : [...args];
  if (state === 'missing-run') options.splice(run,2);
  server = spawn('python',['-B','-u','studio/serve.py','--port',origin ? new URL(origin).port : '0',...options],
    {windowsHide:true,stdio:['ignore','pipe','inherit']});
  const url = await new Promise((resolve,reject) => {
    server.stdout.on('data',chunk => {
      const match = String(chunk).match(/http:\/\/127\.0\.0\.1:\d+/);
      if (match) resolve(match[0]);
    });
    server.once('error',reject);
    server.once('exit',code => reject(Error('Studio exited ' + code)));
  });
  assert.equal(url,origin ?? url);
  origin = url;
}

async function inspect(width) {
  await restart('disconnected');
  const touch = width === 320;
  const page = await browser.newPage({viewport:{width,height:touch ? 640 : 768},hasTouch:touch,isMobile:touch});
  const row = {width,touch,downloads:[],checks:[],posts:0};
  report.runs.push(row);
  page.on('pageerror',error => report.errors.push(error.message));
  page.on('request',r => {
    const url = new URL(r.url());
    if (url.origin !== origin || (r.method() !== 'GET' && url.pathname !== '/api/exercise-batch'))
      report.errors.push('Unexpected request ' + r.method() + ' ' + url.pathname);
    if (r.method() === 'POST') {
      row.posts++;
      if (r.headers()['x-selection-sha256'] !== expected || hash(r.postDataBuffer()) !== expected)
        report.errors.push('Unexpected selection bytes');
    }
  });
  page.setDefaultTimeout(15000);
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  const item = id => page.locator('#' + id);
  const press = id => touch ? item(id).tap() : item(id).click();
  const shot = async label => {
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
    await page.screenshot({path:join(out,label + '-' + width + '.png'),fullPage:true});
  };
  const hidden = async () => {
    assert.equal(await item('download').getAttribute('href'),null);
    assert.equal(await item('ready').isVisible(),false);
    assert.equal(await item('download-pin').textContent(),'');
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
  };
  const pin = () => item('selection-pin').filter({hasText:expected}).waitFor();
  const saved = async id => {
    const start = page.waitForEvent('download');
    await press(id);
    const file = await start;
    const data = await readFile(await file.path());
    if (id === 'download') {
      assert.equal(hash(data),reference);
      if (!archive) {
        await file.saveAs(join(out,file.suggestedFilename()));
        archive = data;
        report.name = file.suggestedFilename();
      }
      assert.deepEqual(data,archive);
      row.downloads.push({bytes:data.length,sha256:hash(data),batch:await item('batch-pin').textContent()});
    } else {
      assert.deepEqual(data,raw);
      await file.saveAs(join(out,'selection-' + width + '.json'));
    }
    await file.delete();
  };
  const restore = async (file,wrong=false) => {
    if (!(await item('restore').evaluate(d => d.open))) await page.locator('#restore summary').click();
    await item('selection').setInputFiles(file);
    await item('expected').fill(wrong ? '0'.repeat(64) : expected);
    await press('load');
    if (wrong) return item('restore-state').filter({hasText:'NOT VERIFIED'}).waitFor();
    await item('status').filter({hasText:'Saved choices loaded'}).waitFor();
    await pin();
  };
  const pack = async () => {
    await press('prepare');
    await page.locator('#download:visible,#status[data-failed=true]').waitFor({timeout:200000});
    assert.ok(await item('download').isVisible(),await item('status').textContent());
    assert.equal(await item('download-pin').textContent(),reference);
    await saved('download');
  };

  await page.goto(origin + '/studio/exercise_studio.html#air-squat');
  const link = page.locator('nav a[href="exercise_export.html"]');
  await link.waitFor();
  await page.goto(await link.evaluate(a => a.href));
  await item('retry').waitFor();
  assert.match(await item('connection').textContent(),/export catalog is disconnected/);
  assert.ok(await item('workspace').isHidden());
  await shot('disconnected');
  await restart('missing-run');
  await press('retry');
  await item('workspace').waitFor();
  row.checks.push('disconnected','reconnect');
  assert.equal(await item('catalog-pin').textContent(),choice.catalog_sha256);
  await shot('start');
  await restore(selection,true);
  assert.ok(await item('prepare').isDisabled());
  await hidden();
  await restore(selection);
  assert.equal(row.posts,0);
  await saved('save');
  await press('prepare');
  await item('status').filter({hasText:'NOT VERIFIED'}).waitFor({timeout:60000});
  row.missing = await item('status').textContent();
  assert.match(row.missing,/Low arm · 4 s · side.*original camera ZIP/);
  await hidden();
  await pin();
  await shot('missing');
  await restart('connected');
  await pack();
  await shot('ready');
  row.checks.push('wrong pin','saved choice','missing run','same-page retry');
  const changed = Buffer.from(archive);
  changed[100] ^= 1;
  for (const buffer of [changed,archive.subarray(1),archive]) {
    await item('copy').setInputFiles({name:'unopened.zip',mimeType:'application/zip',buffer});
    await item('check-state').filter({hasText:buffer === archive ? 'matches' : 'differs'}).waitFor();
  }
  await shot('matched');
  row.films = [];
  const click = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  for (const film of films) {
    const view = film.presentation;
    const data = {id:film.film_id,frames:[],rgba:[],off_grid:[]};
    row.films.push(data);
    await item('watch-film').selectOption(film.film_id);
    await item('screen').waitFor();
    assert.equal(await page.evaluate(() => live.ObjectURL),3);
    const {presented,seek,pixels} = frameReader(page,view);
    await presented(0);
    await press('midpoint');
    await presented(view.poster_frame);
    data.layout = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect();
      return {width:document.documentElement.scrollWidth,top:box('video').top,video:box('video').width,
        bottom:box('figcaption').bottom,height:innerHeight,
        minTarget:Math.min(...['#play','#previous','#next','#scrub','#midpoint','#watch-film']
          .map(selector => Math.min(box(selector).width,box(selector).height)))};
    });
    const layout = data.layout;
    assert.equal(layout.width,width);
    assert.ok(layout.video >= Math.min(width*.85,440) && layout.minTarget >= 44 &&
      layout.top >= 0 && layout.bottom <= layout.height,JSON.stringify(layout));
    if (film.film_id === choice.films.find(f => f.include_model).film_id)
      await page.screenshot({path:join(out,'watch-' + width + '.png')});
    for (let i=0; i<view.frames; i++) {
      data.frames.push(await seek(i));
      data.rgba.push(await pixels());
    }
    assert.notEqual(data.rgba[0],data.rgba[view.poster_frame]);
    for (const [frame,fraction] of [[1,.25],[view.poster_frame,.5],[view.frames-2,.75]]) {
      data.off_grid.push({frame,fraction,time:await seek(frame,fraction)});
      assert.equal(await pixels(),data.rgba[frame]);
    }
    await checkPlayback(page,view,seek,click,data);
    await checkPausedFrames(page,view,click,data);
    assert.equal(data.playback.after.droppedVideoFrames,data.playback.before.droppedVideoFrames);
  }
  await pack();
  assert.match(await item('status').textContent(),/Matches the first/);
  row.checks.push('altered copy','short copy','exact copy','repeat');
  await page.evaluate(() => {
    const create = URL.createObjectURL;
    URL.createObjectURL = value => {
      if (value.type === 'image/png') {
        URL.createObjectURL = create;
        throw Error('injected poster fault');
      }
      return create(value);
    };
  });
  await item('watch-film').selectOption(films[0].film_id);
  await item('watch-status').filter({hasText:'Could not play'}).waitFor();
  assert.equal(await page.evaluate(() => live.ObjectURL),1);
  assert.ok(await item('screen').isHidden());
  await item('watch-film').selectOption(films[0].film_id);
  await item('screen').waitFor();
  await frameReader(page,films[0].presentation).presented(0);
  row.checks.push('poster URL fault','open after fault');
  await press('clear');
  await hidden();
  assert.equal(await item('save').getAttribute('href'),null);
  const cards = page.locator('.choice');
  assert.equal(await cards.count(),5);
  for (const card of (await cards.all()).reverse()) {
    await card.locator('input').first().check();
    if ((await card.textContent()).includes('Counterbalance · 4 s · side')) await card.locator('input').last().check();
  }
  await pin();
  row.resources = await page.evaluate(() => resourceTotals);
  assert.equal(row.resources.created.ObjectURL,2 + 2 * films.length + 3);
  assert.equal(row.resources.released.ObjectURL,row.resources.created.ObjectURL);
  await page.reload();
  await item('workspace').waitFor();
  await restore(join(out,'selection-' + width + '.json'));
  row.checks.push('reverse order','cold reopen');

  // Hold a response across cancellation and a change of mind. No old link may return.
  for (const change of ['cancel','clear']) {
    let release, seen;
    const wait = new Promise(r => { release = r; });
    const started = new Promise(r => { seen = r; });
    await page.route('**/api/exercise-batch',async route => {
      seen();
      await wait;
      await route.fulfill({status:422,json:{problem:'busy'}}).catch(() => {});
    },{times:1});
    await press('prepare');
    await started;
    await press(change);
    release();
    await hidden();
    if (change === 'cancel') {
      await pin();
      assert.match(await item('status').textContent(),/cancelled/);
    }
    row.checks.push(change + ' in flight');
  }
  await restore(selection);
  // A well-formed HTTP success with the expected receipt and different bytes must also fail.
  await page.route('**/api/exercise-batch',route => route.fulfill({status:200,body:changed,headers:{
    'content-type':'application/zip','content-length':String(changed.length),
    'X-Film-Request':expected,'X-Film-SHA256':reference,'X-Authoring-SHA256':choice.catalog_sha256,
    'X-Batch-SHA256':row.downloads[0].batch,'X-Batch-Films':'5','X-Batch-Models':'1'}}),{times:1});
  await press('prepare');
  await item('status').filter({hasText:'NOT VERIFIED'}).waitFor();
  await hidden();
  await pin();
  row.checks.push('corrupt transfer');
  row.coldResources = await page.evaluate(() => resourceTotals);
  assert.equal(row.coldResources.created.ObjectURL,0);
  assert.equal(row.posts,6);
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium'});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width);
  for (const [i,film] of report.runs[0].films.entries())
    assert.deepEqual(film.rgba,report.runs[1].films[i].rgba);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.stack;
  throw error;
} finally {
  await finishCapture(out,report,browser,server);
}
