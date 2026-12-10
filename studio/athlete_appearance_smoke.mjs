// Exercise the local Studio controls and record the exact exported athlete GLB.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync, spawn} from 'node:child_process';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {chromium} from 'playwright';

const root = 'output/playwright/studio-review';
await mkdir(root, {recursive:true});
const output = await mkdtemp(path.join(root, 'athlete-'));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const model = 'outputs/realistic-athlete/v1/athlete.glb';
const provenance = JSON.parse(await readFile('outputs/realistic-athlete/v1/provenance.json'));
const skinBytes = await readFile(model);
const hashes = {skin:digest(skinBytes), original:digest(await readFile(provenance.source))};
const route = '/studio/?fixture=athlete-appearance&appearance=skin';
const report = {status:'FAIL', route, hashes, screenshots:[], errors:[], failedRequests:[]};
report.viewerSha256 = Object.fromEntries(await Promise.all([
  'studio/index.html', 'studio/viewer.js', 'studio/athlete_appearance.js',
].map(async file => [file, digest(await readFile(file))])));
const server = spawn('python', ['-u', 'studio/serve.py', '--port', '0'],
  {stdio:['ignore','pipe','ignore'], windowsHide:true});
let browser;

function watch(page) {
  page.on('pageerror', error => report.errors.push(error.message));
  page.on('requestfailed', request => report.failedRequests.push(`${request.url()} ${request.failure()?.errorText}`));
}

async function ready(page, appearance) {
  await page.waitForFunction(name => window.fms?.error || (window.fms?.ready && window.fms.appearance === name), appearance);
  const result = await page.evaluate(() => ({duration:fms.duration, error:fms.error, hash:fms.modelSha256}));
  assert.equal(result.error, undefined);
  assert.equal(result.hash, hashes[appearance]);
  assert.equal(result.duration, 4);
}

async function screenshot(page, name, viewport, appearance, camera, seconds, fullPage = false) {
  const file = path.join(output, name + '.png');
  const bytes = fullPage ? await page.screenshot({path:file, fullPage:true}) :
    await page.locator('canvas').screenshot({path:file});
  report.screenshots.push({file, viewport, appearance, camera, seconds, sha256:digest(bytes)});
  return digest(bytes);
}

try {
  assert.equal(hashes.skin, provenance.model_sha256);
  assert.equal(hashes.original, provenance.source_sha256);
  const origin = await new Promise((resolve, reject) => {
    server.stdout.on('data', chunk => {
      const url = String(chunk).match(/http:\/\/127\.0\.0\.1:\d+/);
      if (url) resolve(url[0]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error(`Studio server exited ${code}.`)));
  });
  report.testedUrl = origin + route;
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  report.chromium = browser.version();
  const page = await browser.newPage({viewport:{width:1280,height:1024}});
  watch(page);
  await page.goto(origin + '/studio/');
  await page.waitForFunction(() => window.fms?.ready);
  assert.equal(await page.getByRole('button', {name:'Athlete skin'}).isVisible(), false);
  await page.getByRole('link', {name:'Compare athlete skin'}).click();
  await page.getByRole('button', {name:'Athlete skin', exact:true}).click();
  await ready(page, 'skin');
  await page.getByRole('button', {name:'Pause', exact:true}).click();
  assert.match(await page.locator('header small').textContent(), /Movement and anatomy unapproved/);

  const phases = [['Front','front',0], ['Side','side',2], ['Three-quarter','three',1.4]];
  const joints = new Map();
  report.browserParity = {maximum_m:0, jointComparisons:0, poses:[]};
  for (const width of [1280,320]) {
    await page.setViewportSize({width, height:width === 320 ? 920 : 1024});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    const canvas = await page.locator('canvas').boundingBox();
    assert.equal(canvas.width, canvas.height);
    assert.ok(canvas.width <= width && canvas.width > width * .5);
    for (const [label, view, seconds] of phases) {
      await page.getByRole('button', {name:label, exact:true}).click();
      await page.evaluate(t => window.fms.seek(t), seconds);
      const pictures = [];
      for (const [appearance, name] of [['original','Muscle overlay'],['skin','Athlete skin']]) {
        await page.getByRole('button', {name, exact:true}).click();
        await ready(page, appearance);
        assert.equal(await page.getByRole('button', {name:label, exact:true}).getAttribute('aria-pressed'), 'true');
        const state = await page.evaluate(() => ({times:fms.trackTimes(), joints:fms.positions()}));
        assert.ok(state.times.length && state.times.every(time => Math.abs(time - seconds) < 1e-6));
        assert.equal(Object.keys(state.joints).length, provenance.rig_joints);
        const key = `${width}-${view}`;
        if (appearance === 'original') joints.set(key, state.joints);
        else {
          let maximum_m = 0;
          for (const [bone, parent] of Object.entries(joints.get(key))) {
            const delta = Math.hypot(...state.joints[bone].map((value, i) => value - parent[i]));
            maximum_m = Math.max(maximum_m, delta);
            report.browserParity.jointComparisons++;
          }
          assert.ok(maximum_m < 1e-5, `Joint parity changed by ${maximum_m} m.`);
          report.browserParity.maximum_m = Math.max(report.browserParity.maximum_m, maximum_m);
          report.browserParity.poses.push({width, view, seconds, maximum_m});
        }
        pictures.push(await screenshot(page, `${key}-${appearance}`, width, appearance, view, seconds));
      }
      assert.notEqual(...pictures);
    }
    await screenshot(page, `${width}-viewer`, width, 'skin', 'three', 1.4, true);
  }

  const pendingDownload = page.waitForEvent('download');
  await page.getByRole('link', {name:'Download displayed GLB'}).click();
  const download = await pendingDownload;
  report.download = {filename:download.suggestedFilename(), sha256:digest(await readFile(await download.path()))};
  assert.equal(report.download.sha256, hashes.skin);

  // Observe regular playback cross the seam before recording at fixed timestamps.
  await page.evaluate(() => fms.seek(3.7));
  await page.getByRole('button', {name:'Play', exact:true}).click();
  await page.waitForFunction(() => fms.trackTimes()[0] < 1);
  report.wrappedAt = await page.evaluate(() => fms.trackTimes()[0]);
  await page.getByRole('button', {name:'Pause', exact:true}).click();

  const capture = await browser.newPage({viewport:{width:512,height:512}});
  watch(capture);
  await capture.goto(origin + route + '&capture');
  await ready(capture, 'skin');
  const frames = path.join(output, 'frames');
  await mkdir(frames);
  const fps = 24, frameHashes = [];
  for (let frame = 0; frame < 4 * fps; frame++) {
    const png = await capture.evaluate(seconds => {
      fms.seek(seconds);
      return document.querySelector('canvas').toDataURL('image/png').split(',')[1];
    }, frame / fps);
    const bytes = Buffer.from(png, 'base64');
    frameHashes.push(digest(bytes));
    await writeFile(path.join(frames, String(frame).padStart(3, '0') + '.png'), bytes);
  }
  assert.ok(new Set(frameHashes).size > fps, 'Recording did not show a moving character.');
  const loop = path.join(output, 'air-squat-athlete.mp4');
  execFileSync('ffmpeg', ['-loglevel','error','-framerate',String(fps),'-i',path.join(frames,'%03d.png'),
    '-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',loop], {windowsHide:true});
  const metadata = JSON.parse(execFileSync('ffprobe', ['-v','error','-count_frames','-select_streams','v:0',
    '-show_entries','stream=width,height,duration,nb_read_frames','-of','json',loop], {windowsHide:true,encoding:'utf8'}));
  const [stream] = metadata.streams;
  assert.equal(Number(stream.nb_read_frames), 4 * fps);
  assert.equal(Number(stream.duration), 4);
  assert.equal(stream.width, 512);
  assert.equal(stream.height, 512);
  report.loop = {file:loop, sha256:digest(await readFile(loop)), fps, ...stream, frameHashes};

  const bad = await browser.newPage({viewport:{width:320,height:920}});
  watch(bad);
  const changed = Buffer.from(skinBytes);
  changed[changed.length - 1] ^= 1;
  const skinUrl = `${origin}/${model}`;
  await bad.route(skinUrl, request => request.fulfill({body:changed, contentType:'model/gltf-binary'}));
  await bad.goto(origin + route);
  await bad.waitForFunction(() => window.fms?.error);
  const rejected = await bad.locator('#status').textContent();
  assert.match(rejected, /does not match this benchmark's SHA-256/);
  assert.equal(await bad.getByRole('link', {name:'Download displayed GLB'}).isVisible(), false);
  await bad.getByRole('button', {name:'Muscle overlay'}).click();
  await ready(bad, 'original');
  await bad.unroute(skinUrl);
  await bad.getByRole('button', {name:'Athlete skin'}).click();
  await ready(bad, 'skin');
  report.integrityControl = {changedSha256:digest(changed), rejected, recoveredSha256:hashes.skin};

  assert.deepEqual(report.errors, []);
  assert.deepEqual(report.failedRequests, []);
  report.status = 'PASS';
} catch (error) {
  report.errors.push(error.stack);
  process.exitCode = 1;
} finally {
  await browser?.close();
  server.kill();
  await writeFile(path.join(output,'report.json'), JSON.stringify(report,null,2) + '\n');
  console.log(output, report.status, report.errors);
}
