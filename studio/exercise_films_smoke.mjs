// Run against a configured local authoring server. Save only the first copy of each distinct download.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from './capture_evidence.mjs';
import {atFrame, snapshot, watchFrames} from './exercise_playback_checks.mjs';

const [origin, directory, recipesPath, pin, prior] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
const raw = await readFile(recipesPath);
assert.equal(hash(raw),pin);
const {recipes} = JSON.parse(raw);
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED', errors:[], recipes_sha256:pin, runs:[], deliveries:{}, public_ready:false};
if (prior) {
  const bytes = await readFile(join(prior,'journey.json'));
  const earlier = JSON.parse(bytes);
  assert.equal(earlier.status,'PASS');
  assert.equal(earlier.recipes_sha256,pin);
  report.previous_sha256 = hash(bytes);
}
const endpoint = origin + '/api/exercise-films';
let browser;

async function inspect(width) {
  const touch = width === 320;
  const page = await browser.newPage({viewport:{width,height:touch ? 640 : 768},
    hasTouch:touch,isMobile:touch,acceptDownloads:true});
  page.on('pageerror',error => report.errors.push(error.message));
  page.on('request',req => {
    const url = new URL(req.url());
    if (url.origin !== origin || url.pathname.startsWith('/api/exercise-runs'))
      report.errors.push('Unexpected external request or generation ' + url.pathname);
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  await page.goto(origin + '/studio/exercise_studio.html#air-squat');
  const click = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  const shot = name => page.screenshot({path:join(out,name + '-' + width + '.png')});
  const fits = async () => assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
  const empty = async () => {
    assert.equal(await page.locator('#film-save').getAttribute('href'),null);
    assert.ok(await page.locator('#film-ready').isHidden());
    assert.equal(await page.locator('#film-copy-status').textContent(),'');
  };
  const pack = async () => {
    await click('#film-pack');
    await page.locator('#film-save:visible,#film-result[data-failed=true]').waitFor();
    assert.ok(await page.locator('#film-save').isVisible(),await page.locator('#film-result').innerText());
    await fits();
    return page.locator('#film-hashes code').allTextContents();
  };
  const run = {width,touch,films:[],faults:[]};
  report.runs.push(run);
  await click('#film-library > summary');
  const menu = page.locator('#film-choice');
  await page.waitForFunction(() => !document.getElementById('film-choice').disabled);
  assert.equal(await menu.inputValue(),'');
  assert.equal(await page.locator('#film-choice option').count(),recipes.length + 1);
  assert.ok(await page.locator('#film-open').isDisabled());

  for (const {film_id,source,binding} of recipes) {
    const {camera,frames,fps} = source.presentation;
    assert.equal(binding.movementId,'Goblet Squat');
    assert.equal(binding.equipment,'Bodyweight Only');
    await menu.selectOption(film_id);
    await empty();
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
    const first = !run.films.length;
    if (first) {
      await page.route(endpoint,route => route.fulfill({status:422,json:{problem:'recipes'}}),{times:1});
      await click('#film-refresh');
      await page.locator('#film-status[data-failed=true]').waitFor();
      assert.ok(await page.locator('#film-open').isDisabled());
      await click('#film-refresh');
      await page.locator('#film-open:enabled').waitFor();
      assert.equal(await menu.inputValue(),film_id);
      run.catalog_recovery = film_id;
      await page.locator('#film-library').evaluate(el => el.scrollIntoView({block:'center'}));
      await shot('library');
    }
    await click('#film-open');
    await page.locator('#result:visible,#status[data-failed=true]').waitFor();
    assert.ok(await page.locator('#result').isVisible(),await page.locator('#status').innerText());
    await page.locator('#source-match:not([data-state=pending])').waitFor();
    const item = {film_id,camera,review:source.review_sha256,source_state:await page.locator('#source-match').innerText(),
      samples:[], downloads:[]};
    run.films.push(item);
    assert.equal(await page.locator('#hash').inputValue(),source.review_sha256);
    assert.equal(await page.locator('#film-model').isChecked(),false);
    assert.equal(await page.locator('video').getAttribute('poster'),null);
    assert.match(await page.locator('#film-label').innerText(),new RegExp(camera,'i'));
    const baseline = await page.evaluate(() => live.ObjectURL);
    for (const [index,offset] of [[0,0],[frames/2,0],[frames-1,0],[17,.375]]) {
      if (offset) await page.locator('video').evaluate((v,t) => { v.currentTime = t; },(index+offset)/fps);
      else await snapshot(page,index);
      const state = await atFrame(page,camera,index,fps);
      assert.equal(state.video,source.files_sha256['preview.mp4']);
      assert.equal(state.archive,source.review_sha256);
      item.samples.push({index,offset,...state});
    }
    assert.equal(new Set(item.samples.map(s => s.rgba)).size,item.samples.length);
    if (!touch) assert.deepEqual(item.samples,report.runs[0].films.find(r => r.film_id === film_id).samples);
    await click('#film-jump');
    item.copies = [];
    for (const model of [false,true]) {
      if (model) await click('#film-model');
      await empty();
      assert.equal(await page.evaluate(() => live.ObjectURL),baseline);
      const sums = await pack();
      assert.equal(sums.length,4);
      assert.equal(await page.evaluate(() => live.ObjectURL),baseline+1);
      const key = film_id + (model ? '-model' : '-video');
      const pending = page.waitForEvent('download');
      await click('#film-save');
      const file = await pending;
      const bytes = await readFile(await file.path());
      const name = file.suggestedFilename();
      assert.match(name,/^private-air-squat-(counterbalance|low-arm)-[34]s-(front|side)-(video|model)-[a-f0-9]{12}\.zip$/);
      assert.equal(hash(bytes),sums[0]);
      const entry = {name,bytes:bytes.length,sha256:sums[0],bundle:sums[1],catalog:sums[2],player:sums[3]};
      if (report.deliveries[key]) assert.deepEqual(entry,report.deliveries[key]);
      else {
        if (prior) assert.deepEqual(bytes,await readFile(join(prior,name)));
        else await file.saveAs(join(out,name));
        report.deliveries[key] = entry;
      }
      item.downloads.push(key);
      const input = page.locator('#film-copy');
      const damaged = Buffer.from(bytes);
      const player = damaged.indexOf(Buffer.from('<!doctype html>'));
      assert.ok(player > 0);
      damaged[player] ^= 1;
      await input.setInputFiles({name,mimeType:'application/zip',buffer:damaged});
      await page.locator('#film-copy-status[data-failed=true]').waitFor();
      await input.setInputFiles(join(prior || out,name));
      await page.locator('#film-copy-status').filter({hasText:'saved copy matches'}).waitFor();
      item.copies.push({changed_player:'refused',verified:entry.sha256});
      if (first && !model) {
        await page.locator('#film-export').evaluate(el => el.scrollIntoView({block:'center'}));
        await shot('delivery');
      }
      assert.deepEqual(await pack(),sums);
      assert.equal(await page.locator('#film-copy-status').textContent(),'');
      assert.equal(await page.evaluate(() => live.ObjectURL),baseline+1);
      assert.deepEqual(await atFrame(page,camera,17,fps),stripSample(item.samples.at(-1)));
    }
    if (first) {
      // Exercise a valid response held until after cancellation, a damaged transfer
      // and a response for a different selection. No new verification can reuse it.
      for (const fault of ['cancel','changed','stale','poster-missing']) {
        const intercept = async route => {
          if (route.request().method() !== 'POST') return route.continue();
          if (fault === 'poster-missing') return route.fulfill({status:422,json:{problem:fault}});
          const response = await route.fetch();
          assert.equal(response.status(),200);
          const body = await response.body(), headers = response.headers();
          if (fault === 'changed') body[42] ^= 1;
          if (fault === 'stale') headers['x-film-request'] = '0'.repeat(64);
          await route.fulfill({response,body,headers});
        };
        if (fault === 'cancel') await page.evaluate(() => {
          const digest = crypto.subtle.digest.bind(crypto.subtle);
          crypto.subtle.digest = async (...args) => {
            const value = await digest(...args);
            if (args[1].byteLength > 1024 * 1024) {
              crypto.subtle.digest = digest;
              await new Promise(resolve => { window.releaseCheck = resolve; });
            }
            return value;
          };
        });
        else await page.route(endpoint,intercept);
        await click('#film-pack');
        if (fault === 'cancel') {
          await page.waitForFunction(() => window.releaseCheck);
          await click('#film-cancel');
          await page.evaluate(() => { window.releaseCheck(); delete window.releaseCheck; });
        } else await page.locator('#film-result[data-failed=true]').waitFor();
        if (fault !== 'cancel') await page.unroute(endpoint,intercept);
        await empty();
        const message = await page.locator('#film-result').innerText();
        assert.match(message,fault === 'cancel' ? /Cancelled/ : /NOT VERIFIED/);
        assert.equal(await page.evaluate(() => live.ObjectURL),baseline);
        run.faults.push({fault,message});
        assert.equal((await pack())[0],report.deliveries[item.downloads.at(-1)].sha256);
        assert.deepEqual(await atFrame(page,camera,17,fps),stripSample(item.samples.at(-1)));
      }
    }
  }
  for (const id of ['farmers-carry-two-dumbbells','high-bar-barbell-back-squat',
    'standing-single-arm-dumbbell-supinated-biceps-curl']) {
    await click('#variations button[value="' + id + '"]');
    await empty();
    assert.ok(await page.locator('#film-library').isHidden());
    assert.ok(await page.locator('#film-export').isHidden());
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
  }
  run.urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
  assert.equal(run.urls[0],run.urls[1]);
  await page.close();
}

function stripSample({index,offset,...state}) { return state; }

try {
  browser = await chromium.launch({channel:'chromium',args:['--use-angle=d3d11']});
  report.chromium = browser.version();
  await inspect(320);
  await inspect(960);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.stack;
  throw error;
} finally {
  await finishCapture(out,report,browser);
}
console.log('PASS · ' + join(out,'journey.json'));
