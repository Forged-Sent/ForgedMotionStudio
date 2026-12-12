// Reopen two actual downloaded reviews repeatedly on a single page and renderer.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';

const [outDir, squatZip, carryZip] = process.argv.slice(2);
const packages = new Map([['air-squat',squatZip],['farmers-carry-two-dumbbells',carryZip]]);
const checksums = new Map();
for (const [id,path] of packages) checksums.set(id,createHash('sha256').update(await readFile(path)).digest('hex'));

async function openReview(page, id, path) {
  await page.locator('#variations button[value="' + id + '"]').click();
  assert.ok(await page.locator('#result').isHidden());
  assert.equal(await page.evaluate(() => live.ObjectURL), 0);
  await page.locator('#import summary').click();
  await page.locator('#file').setInputFiles(path);
  await page.locator('#hash').fill(checksums.get(id));
  await page.locator('#receiver button').click();
  await page.waitForFunction(() => window.exerciseReview || document.querySelector('#status').textContent.startsWith('NOT VERIFIED'));
  const state = await page.evaluate(() => window.exerciseReview?.snapshot());
  assert.equal(state?.variation,id,await page.locator('#status').textContent());
  assert.equal(state.archive,checksums.get(id));
}

// Seek away from the first frame, then compare the decoded pixels and the
// actual presentation clock across the 3D and recording-only review paths.
async function presentedFrames(page) {
  const frames = await page.evaluate(async () => {
    const video = document.querySelector('video'), input = document.querySelector('#scrub');
    const canvas = document.createElement('canvas');
    const w = canvas.width = video.videoWidth, h = canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d', {willReadFrequently:true});
    const readings = [];
    const count = Number(input.max) + 1;
    for (const index of [count / 2, count - 1, 0]) {
      const time = index * exerciseReview.snapshot().parameters.duration_s / count;
      const actual = await new Promise((resolve,reject) => {
        const timer = setTimeout(() => reject(Error('Frame never presented at ' + time)), 10000);
        function check(_, meta) {
          if (Math.abs(meta.mediaTime - time) > 1e-5) return video.requestVideoFrameCallback(check);
          clearTimeout(timer);
          resolve(meta.mediaTime);
        }
        video.requestVideoFrameCallback(check);
        input.value = index;
        input.dispatchEvent(new Event('input',{bubbles:true}));
      });
      ctx.drawImage(video,0,0);
      const bytes = ctx.getImageData(0,0,w,h).data;
      const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
      const state = exerciseReview.snapshot();
      if (state.pose && Math.abs(state.pose.time - actual) > 1e-5) throw Error('Presented video and GLB differ');
      readings.push({index, time:actual, pixels:[w,h], sha256:Array.from(hash, b=>b.toString(16).padStart(2,'0')).join('')});
    }
    return readings;
  });
  assert.equal(new Set(frames.map(f => f.sha256)).size, 3);
  return frames;
}

// Switching a verified carry never needs another model, ZIP or network request.
async function switchCameras(page, shots) {
  const baseline = await page.evaluate(() => ({...live}));
  for (const camera of ['front','side']) {
    await page.locator('#cameras button[value="' + camera + '"]').click();
    await page.locator('#cameras button[value="' + camera + '"][aria-pressed="true"]').waitFor();
    assert.deepEqual(await page.evaluate(() => ({...live})),baseline);
    if (shots) shots[camera] = await presentedFrames(page);
  }
  if (shots) assert.notDeepEqual(shots.front, shots.side);
}

await studioJourney(outDir, async ({origin,browser,report,out}) => {
  report.views = [];
  for (const width of [320,960]) {
    const page = await browser.newPage({viewport:{width,height:920}});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.addInitScript(trackResources);
    await page.goto(origin + '/studio/exercise_studio.html');
    let canvas;
    const results = {width, cycles:[], frames:{}, recordingOnly:{}};
    report.views.push(results);
    for (let i=0; i<4; ++i) {
      const cycle = {};
      results.cycles.push(cycle);
      for (const [id,path] of packages) {
        await openReview(page,id,path);
        assert.match(await page.locator('#status').textContent(), /files verified/);
        canvas ??= await page.locator('canvas').elementHandle();
        assert.ok(await canvas.evaluate(c => c.isConnected && c.width > 50));
        if (i === 0) results.frames[id] = await presentedFrames(page);
        if (path === carryZip) {
          await switchCameras(page, i === 0 ? (results.cameras = {}) : null);
          assert.deepEqual(results.cameras.side,results.frames[id]);
        } else assert.ok(await page.locator('#cameras').isHidden());
        cycle[id] = await page.evaluate(() => ({...live}));
        assert.ok(cycle[id].Buffer && cycle[id].Texture && cycle[id].VertexArray);
        assert.deepEqual(cycle[id],results.cycles[0][id]);
      }
    }
    // A decoder failure after the GLB is already live must clear both
    // downloads, release the model and allow recovery without reloading.
    const carry = 'farmers-carry-two-dumbbells';
    await page.locator('video').evaluate(video => {
      video.addEventListener('loadstart', () => video.dispatchEvent(new Event('error')), {once:true});
    });
    await page.locator('#cameras button[value="front"]').click();
    await page.locator('#status').filter({hasText:'NOT VERIFIED. Recording cannot be decoded'}).waitFor();
    results.afterFailure = await page.evaluate(() => ({...live}));
    assert.equal(results.afterFailure.ObjectURL,0);
    assert.equal(await page.locator('#archive').getAttribute('href'),null);
    assert.equal(await page.locator('#video').getAttribute('href'),null);
    assert.ok(await page.locator('#result').isHidden());
    await openReview(page,carry,carryZip);
    assert.ok(await canvas.evaluate(c => c.isConnected));
    results.recovered = await page.evaluate(() => ({...live}));
    assert.deepEqual(results.recovered,results.cycles[0][carry]);
    await page.locator('#variations button[value="high-bar-barbell-back-squat"]').click();
    results.afterClear = await page.evaluate(() => ({...live}));
    assert.deepEqual(results.afterClear,results.afterFailure);
    assert.equal(results.afterClear.ObjectURL,0);
    assert.ok(await page.locator('#result').isHidden());
    await page.close();

    const plain = await browser.newPage({viewport:{width,height:920}});
    plain.on('pageerror', error => report.errors.push(error.message));
    await plain.addInitScript(trackResources);
    await plain.route('**/node_modules/three/build/three.module.js', route => route.fulfill({status:404}));
    await plain.goto(origin + '/studio/exercise_studio.html');
    for (const [id,path] of packages) {
      await openReview(plain,id,path);
      assert.match(await plain.locator('#status').textContent(),/Interactive 3D unavailable/);
      assert.ok(await plain.locator('#interactive').isHidden());
      assert.equal(await plain.evaluate(() => exerciseReview.snapshot().pose),null);
      results.recordingOnly[id] = await presentedFrames(plain);
      assert.deepEqual(results.recordingOnly[id],results.frames[id]);
      if (path === carryZip) {
        results.recordingCameras = {};
        await switchCameras(plain,results.recordingCameras);
        assert.deepEqual(results.recordingCameras,results.cameras);
      }
      const event = plain.waitForEvent('download');
      await plain.locator('#archive').click();
      const file = await (await event).path();
      assert.equal(createHash('sha256').update(await readFile(file)).digest('hex'),checksums.get(id));
      await plain.locator('#frame-link').waitFor();
      await plain.screenshot({path:join(out,id + '-recording-' + width + '.png'),fullPage:true});
    }
    await plain.close();
  }
});
