// Reopen the actual portable curl diagnostic through Studio's file picker.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {chromium} from 'playwright';

const [zip, expected, out, localOrigin] = process.argv.slice(2);
if (!zip || !/^[a-f0-9]{64}$/.test(expected ?? '') || !out) {
  throw Error('Usage: node studio/curl_review_smoke.mjs <review.zip> <expected SHA-256> <evidence directory> [local origin]');
}
if (localOrigin && !/^http:\/\/127\.0\.0\.1:[0-9]+$/.test(localOrigin)) throw Error('Use a loopback Studio origin');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
assert.equal(hash(await readFile(zip)), expected);
await mkdir(out, {recursive:true});
const server = localOrigin ? null : spawn('python', ['-B', '-u', 'studio/serve.py', '--port', '0'], {
  windowsHide:true, stdio:['ignore','pipe','inherit'],
});
let browser;
const report = {status:'NOT VERIFIED', archive_sha256:expected, views:[], frames:[], refused:[], page_errors:[], live_bundle_requests:[]};

try {
  const origin = localOrigin ?? await new Promise((resolve, reject) => {
    server.stdout.on('data', data => {
      const match = String(data).match(/127\.0\.0\.1:(\d+)/);
      if (match) resolve('http://127.0.0.1:' + match[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Studio exited ' + code)));
  });
  const url = origin + '/studio/curl_review.html';
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  report.browser = browser.version();

  async function newPage(width) {
    const page = await browser.newPage({viewport:{width, height:900}, acceptDownloads:true});
    page.on('pageerror', error => report.page_errors.push(error.message));
    page.on('request', request => {
      if (request.url().startsWith(origin + '/outputs/')) report.live_bundle_requests.push(request.url());
    });
    await page.goto(url);
    assert.match(await page.locator('header').innerText(), /generation is blocked/);
    return page;
  }

  async function open(page, path, sha256) {
    await page.locator('#review-file').setInputFiles(path);
    await page.locator('#review-sha').fill(sha256);
    await page.getByRole('button',{name:'Open package'}).click();
    await page.waitForFunction(() => window.curlReview ||
      document.querySelector('#status').textContent.startsWith('NOT VERIFIED'));
    return page.locator('#status').innerText();
  }

  async function frame(page, index) {
    await page.locator('#frames').evaluate((input, value) => {
      input.value = value;
      input.dispatchEvent(new Event('input',{bubbles:true}));
    }, index);
    return page.waitForFunction(frame => {
      const video = document.querySelector('video'), state = window.curlReview.snapshot();
      const time = frame/24;
      if (state.pose && video.readyState >= 2 && !video.seeking &&
          Math.abs(state.presentedTime-time) < .001 && Math.abs(state.pose.time-time) < .00001) return state;
    }, index).then(handle => handle.jsonValue());
  }

  for (const width of [960,320]) {
    const page = await newPage(width);
    assert.match(await open(page, zip, ''), /NOT VERIFIED.*SHA-256/);
    assert.equal(await page.locator('#result').isVisible(), false);
    report.refused.push({width, case:'missing expected SHA-256'});
    assert.match(await open(page, zip, '0'.repeat(64)), /NOT VERIFIED.*fingerprint differs/);
    assert.equal(await page.locator('#result').isVisible(), false);
    report.refused.push({width, case:'different expected SHA-256'});
    assert.match(await open(page, zip, expected), /integrity PASS.*Engineering BLOCKED/);
    assert.match(await page.locator('#result h2').innerText(), /right-arm dumbbell curl/);
    assert.match(await page.locator('#preview-warning').innerText(), /REJECTED ARM GEOMETRY/);
    assert.match(await page.locator('#checks').innerText(), /Six right-hand shaft patches · PASS/);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    assert.equal(await page.locator('video').getAttribute('poster'), null);
    const media = await page.evaluate(async () => {
      const video = document.querySelector('video');
      const geometry = await (await fetch(document.querySelector('#report').href)).json();
      return {duration:video.duration, width:video.videoWidth, height:video.videoHeight,
        samples:geometry.measurements.filter(row => [0,.5,1,1.5,2].includes(row.time_s))
          .map(row => [row.time_s, row.dumbbell_m])};
    });
    assert.deepEqual([media.duration, media.width, media.height], [2,320,320]);
    await page.screenshot({path:out + '/reopened-' + width + '.png', fullPage:true});
    for (const index of [12,0,24,36,47]) {
      const state = await frame(page, index);
      const witness = media.samples.find(([time]) => time === (index === 47 ? 2 : index/24))[1];
      const error = Math.hypot(...witness.map((value,i) => value - state.pose.dumbbell[i]));
      assert(error < 1e-5, `Dumbbell drift at frame ${index}: ${error}`);
      assert.equal(state.archiveSha256, expected);
      report.frames.push({width, index, media_time_s:state.presentedTime, glb_time_s:state.pose.time, error_m:error});
    }
    await frame(page, 24);
    for (const view of ['right','oblique','palm','wrist']) {
      await page.locator('#curl-view').selectOption(view);
      assert.equal(await page.evaluate(() => window.curlReview.snapshot().camera), view);
      await page.locator('#preview-panel').screenshot({path:`${out}/${view}-peak-${width}.png`});
    }
    report.views.push({width, duration_s:media.duration, mp4_pixels:media.width});
    if (width === 320) {
      const downloading = page.waitForEvent('download');
      await page.locator('#archive').click();
      const download = await downloading;
      const copy = out + '/' + download.suggestedFilename();
      await download.saveAs(copy);
      assert.equal(hash(await readFile(copy)), expected);
      const reopen = await newPage(width);
      assert.match(await open(reopen, copy, expected), /Engineering BLOCKED/);
      const again = await frame(reopen, 24);
      assert.equal(again.archiveSha256, expected);
      report.download = {file:copy, sha256:expected, reopened_time_s:again.presentedTime};
      assert.match(await open(reopen, copy, '0'.repeat(64)), /NOT VERIFIED/);
      assert.equal(await reopen.locator('#result').isVisible(), false);
      assert.equal(await reopen.evaluate(() => typeof window.curlReview), 'undefined');
      report.refused.push({width, case:'failed re-open clears the prior result'});
      const blocked = await reopen.evaluate(async () => {
        const response = await fetch('/api/animation-builds', {method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({variation:'standing-single-arm-dumbbell-supinated-biceps-curl', duration_s:2})});
        return {status:response.status, reply:await response.json()};
      });
      assert.equal(blocked.status,400);
      assert.equal(blocked.reply.run, undefined);
      assert.match(blocked.reply.error, /Curl generation is blocked/);
      report.refused.push({width, case:'curl generation request', error:blocked.reply.error});
      await reopen.close();
    }
    await page.close();
  }
  assert.deepEqual(report.live_bundle_requests, []);
  assert.deepEqual(report.page_errors, []);
  report.status = 'PASS';
  console.log(`PASS · Chromium ${report.browser} · ${report.frames.length} synchronized frames · ${report.refused.length} rejected opens`);
} finally {
  await browser?.close();
  server?.kill();
  await writeFile(out + '/journey.json', JSON.stringify(report,null,2) + '\n');
}
