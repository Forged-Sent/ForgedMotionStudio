// Reopen two actual downloaded reviews repeatedly on a single page and renderer.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown, holdImage} from './preview_lifecycle_checks.mjs';

const [outDir, squatZip, carryZip, option] = process.argv.slice(2);
if (option && option !== '--saved-checksums') throw Error('Unknown option');
const packages = new Map([['air-squat',squatZip],['farmers-carry-two-dumbbells',carryZip]]);
const checksums = new Map();
for (const [id,path] of packages) checksums.set(id,createHash('sha256').update(await readFile(path)).digest('hex'));

async function submitReview(page, id, path) {
  await page.locator('#variations button[value="' + id + '"]').click();
  assert.ok(await page.locator('#result').isHidden());
  assert.equal(await page.evaluate(() => live.ObjectURL), 0);
  await page.locator('#import summary').click();
  await page.locator('#file').setInputFiles(path);
  if (option) {
    await page.locator('#checksum-file').setInputFiles(path+'.sha256');
    await page.locator('#status').filter({hasText:'Expected checksum loaded'}).waitFor();
    assert.equal(await page.locator('#hash').inputValue(),checksums.get(id));
  } else await page.locator('#hash').fill(checksums.get(id));
  await page.locator('#receiver button').click();
}

async function openReview(page, id, path, expectedFailure) {
  await submitReview(page, id, path);
  await page.waitForFunction(() => window.exerciseReview || document.querySelector('#status').textContent.startsWith('NOT VERIFIED'));
  const state = await page.evaluate(() => window.exerciseReview?.snapshot());
  if (expectedFailure) {
    assert.equal(state, undefined);
    assert.match(await page.locator('#status').innerText(),expectedFailure);
    assert.ok(await page.locator('#result').isHidden());
    assert.equal(await page.locator('#result a[download][href]').count(),0);
    return;
  }
  assert.equal(state?.variation,id,await page.locator('#status').textContent());
  assert.equal(state.archive,checksums.get(id));
}

// Exercise real OrbitControls and the presented frame clock across loop wrap.
// The hand moves through world space while the user's offset stays constant.
async function trackHand(page, focus) {
  const canvas = page.locator('canvas');
  await canvas.scrollIntoViewIfNeeded();
  const box = await canvas.boundingBox();
  const x = box.x + box.width/2, y = box.y + box.height/2;
  const before = await page.evaluate(() => exerciseReview.snapshot().pose.camera);
  await page.mouse.move(x,y);
  await page.mouse.down();
  await page.mouse.move(x+32,y+12,{steps:6});
  await page.mouse.up();
  const loop = await page.evaluate(async focus => {
    const video = document.querySelector('video');
    const start = exerciseReview.snapshot().pose;
    const offset = start.camera.map((v,k) => v - start.target[k]);
    const joint = 'finger3-1.' + (focus === 'left' ? 'L' : 'R');
    const times = [];
    let anchor = 0, drift = 0, clock = 0;
    video.playbackRate = .5;
    return await new Promise((resolve,reject) => {
      const deadline = setTimeout(() => reject(Error('Playback did not loop')),20000);
      function observe(_, {mediaTime}) {
        const pose = exerciseReview.snapshot().pose;
        if (pose.focus !== focus) return reject(Error('Lost hand focus during playback'));
        anchor = Math.max(anchor,Math.hypot(...pose.target.map((v,i) => v-pose.joints[joint][i])));
        drift = Math.max(drift,Math.hypot(...pose.camera.map((v,i) => v-pose.target[i]-offset[i])));
        clock = Math.max(clock,Math.abs(pose.time-mediaTime));
        const wrapped = times.length && mediaTime < times.at(-1);
        times.push(mediaTime);
        if (!wrapped) return video.requestVideoFrameCallback(observe);
        clearTimeout(deadline);
        video.pause();
        video.playbackRate = 1;
        resolve({focus,times,anchor,drift,clock,orbit:start.camera});
      }
      video.requestVideoFrameCallback(observe);
      video.play().catch(reject);
    });
  },focus);
  assert.notDeepEqual(loop.orbit,before);
  assert.ok(loop.times.length > 2 && loop.clock < 1e-5 && loop.anchor < 1e-8 && loop.drift < 1e-8,
    JSON.stringify(loop));
  return loop;
}

// Seek away from the first frame, then compare the decoded pixels and the
// actual presentation clock across the 3D and recording-only review paths.
async function presentedFrames(page) {
  // A poster can mask frame zero even when the decoder and 3D clock agree.
  // Exclude the browser's fading native controls from the screenshot.
  const video = page.locator('video');
  await video.evaluate(v => { v.controls = false; });
  const visible = async () => createHash('sha256').update(await video.screenshot()).digest('hex');
  const initial = await visible();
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
  assert.equal(await visible(),initial,'Opening image differs from the actual first recording frame');
  await video.evaluate(v => { v.controls = true; });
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
  report.checksums = Object.fromEntries(checksums);
  report.savedChecksums = !!option;
  const noBuild = req => {
    if (/^\/(outputs\/|api\/exercise-runs)/.test(new URL(req.url()).pathname))
      report.errors.push('Portable replay requested a local build or output ' + req.url());
  };
  for (const width of [320,960]) {
    const page = await browser.newPage({viewport:{width,height:920}});
    page.on('request',noBuild);
    page.on('pageerror', error => report.errors.push(error.message));
    await page.addInitScript(trackResources);
    await page.goto(origin + '/studio/exercise_studio.html');
    let canvas;
    const results = {width, cycles:[], frames:{}, recordingOnly:{}, loops:{}};
    report.views.push(results);
    for (let i=0; i<4; ++i) {
      const cycle = {};
      results.cycles.push(cycle);
      for (const [id,path] of packages) {
        await openReview(page,id,path);
        assert.match(await page.locator('#status').textContent(), /files verified/);
        canvas ??= await page.locator('canvas').elementHandle();
        assert.ok(await canvas.evaluate(c => c.isConnected && c.width > 50));
        const baseline = await page.evaluate(() => ({...live}));
        assert.equal(await page.evaluate(() => exerciseReview.snapshot().pose.focus),'body');
        for (const focus of ['left','right']) {
          await page.locator('#focus [value="'+focus+'"]').click();
          assert.equal(await page.evaluate(() => exerciseReview.snapshot().pose.focus),focus);
        }
        if (i === 0) {
          results.frames[id] = await presentedFrames(page);
          const focus = width===320 ? 'left' : 'right';
          await page.locator('#focus [value="'+focus+'"]').click();
          results.loops[id] = await trackHand(page,focus);
          await page.locator('canvas').screenshot({path:join(out,id+'-orbit-'+width+'.png')});
        }
        assert.deepEqual(await page.evaluate(() => ({...live})),baseline);
        if (path === carryZip) {
          await switchCameras(page, i === 0 ? (results.cameras = {}) : null);
          assert.deepEqual(results.cameras.side,results.frames[id]);
        } else assert.ok(await page.locator('#cameras').isHidden());
        cycle[id] = await page.evaluate(() => ({...live}));
        assert.ok(cycle[id].Buffer && cycle[id].Texture && cycle[id].VertexArray);
        assert.equal(cycle[id].ImageBitmap, path === carryZip ? 2 : 0);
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
    assert.equal(results.afterClear.ImageBitmap,0);
    assert.ok(await page.locator('#result').isHidden());
    await page.evaluate(() => {
      const create = window.createImageBitmap;
      window.createImageBitmap = async () => {
        window.createImageBitmap = create;
        throw Error('interrupted embedded carry texture');
      };
    });
    await openReview(page,carry,carryZip,/NOT VERIFIED.*skin textures/);
    results.afterTextureFailure = await page.evaluate(() => ({...live}));
    assert.deepEqual(results.afterTextureFailure,results.afterClear);
    await openReview(page,carry,carryZip);
    assert.ok(await canvas.evaluate(c => c.isConnected));
    results.afterTextureRecovery = await page.evaluate(() => ({...live}));
    assert.deepEqual(results.afterTextureRecovery,results.cycles[0][carry]);
    results.totals = await page.evaluate(() => resourceTotals);
    const resume = await holdImage(page, () => submitReview(page,carry,carryZip));
    results.teardown = await checkTeardown(page,resume);
    assert.equal(await page.locator('canvas').count(),0);
    await page.close();

    const plain = await browser.newPage({viewport:{width,height:920}});
    plain.on('request',noBuild);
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
