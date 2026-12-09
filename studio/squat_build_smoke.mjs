// --expect-recovery starts in a prepared disposable checkout with the contact GLB missing.
import assert from 'node:assert/strict';
import {execFileSync, spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {access, copyFile, mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {dirname, resolve} from 'node:path';
import {chromium} from 'playwright';

const options = process.argv.slice(2);
const counterbalance = options.includes('--counterbalance');
if (counterbalance) options.splice(options.indexOf('--counterbalance'), 1);
const armPath = counterbalance ? 'counterbalance' : 'low-arm';
assert(options.length <= 1 && options.every(x =>
  ['--expect-cold', '--expect-warm', '--expect-recovery', '--expect-bootstrap', '--expect-source'].includes(x)), 'Unknown smoke mode');
const fromSource = options[0] === '--expect-source';
const bootstrap = fromSource || options[0] === '--expect-bootstrap';
const recovering = bootstrap || options[0] === '--expect-recovery';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const json = async file => JSON.parse(await readFile(file, 'utf8'));
const timeout = 45 * 60_000;
const phases = [0, .0625, .125, .25, .375, .5, .625, .75, .875, .9375, 1];
const root = 'work/squat-build-smoke';
await mkdir(root, {recursive: true});
const out = await mkdtemp(root + '/run-');
const report = {
  status: 'FAIL', head: execFileSync('git', ['rev-parse', 'HEAD'], {encoding: 'utf8'}).trim(),
  started: new Date().toISOString(), arm_path: armPath, builds: [], downloads: [], blocked: [], errors: [],
};

// Open the ZIP Chromium downloaded. Neither a matching filename nor a copy of
// the output directory proves which GLB, recipe or recording the reviewer got.
const inspectArchive = `
import hashlib, json, sys, zipfile
archive, build_id, seconds, camera, model_sha, preview_sha, arm_path, parent = sys.argv[1:]
with zipfile.ZipFile(archive) as z:
    names = z.namelist()
    assert len(set(names)) == len(names)
    m = json.loads(z.read("manifest.json"))
    assert set(names) == {"manifest.json", *m["files"]}
    for name, entry in m["files"].items():
        data = z.read(name)
        assert hashlib.sha256(data).hexdigest() == entry["sha256"] and len(data) == entry["bytes"], name
    identity = m["identity"]
    assert identity["variation"] == "air-squat" and identity["build_id"] == build_id
    assert identity["duration_s"] == int(seconds) and identity["model_sha256"] == model_sha
    assert m["schema"] == "fms-squat-review/2" and identity["arm_path"] == arm_path
    assert identity["parent_glb_sha256"] == parent == json.loads(z.read("recipe.json"))["source_glb_sha256"]
    assert m["motion"] == ("squat-counterbalance.json" if arm_path == "counterbalance" else "squat-contact.json")
    assert m["files"][m["model"]]["sha256"] == model_sha
    assert m["presentation"]["camera"] == camera
    assert m["files"][m["presentation"]["preview"]]["sha256"] == preview_sha
    assert m["approval"]["technical"] == "PASS" and m["approval"]["public_ready"] is False
    assert m["approval"]["movement"] == m["approval"]["anatomy"] == "unapproved"
    assert m["approval"]["redistribution"] == "unreviewed"
    b = json.loads(z.read("build.json"))
    assert b["build_id"] == build_id and b["duration_s"] == int(seconds) and b["glb_sha256"] == model_sha
    print(json.dumps(dict(asset_id=m["asset_id"], members=len(names))))
`;

const server = spawn('python', ['-u', 'studio/serve.py', '--port', '0'], {
  windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'],
});
let stderr = '';
server.stderr.on('data', bytes => { stderr = (stderr + bytes).slice(-4096); });
let browser;

async function openStudy(page, origin, missing = false) {
  await page.goto(origin + '/');
  await page.waitForURL('**/studio/review/');
  if (fromSource && missing) {
    await page.getByRole('link', {name: 'Build a timed air squat', exact: true}).click();
  } else {
    await page.getByRole('link', {name: 'Bodyweight squat', exact: true}).click();
    await page.getByRole('link', {name: 'Build a timed squat', exact: true}).click();
  }
  assert.equal(new URL(page.url()).searchParams.get('fixture'), 'bodyweight-contact');
  await page.locator('#build-start').waitFor();
  if (missing) {
    await page.waitForFunction(() => window.fms?.error);
    assert.match(await page.evaluate(() => window.fms.error), /HTTP 404/);
    assert.match(await page.locator('#status').textContent(), /build to load/i);
    assert(await page.locator('#archive-save').isHidden());
  } else {
    await page.waitForFunction(() => window.fms?.ready);
  }
}

async function samplePoses(page, start) {
  return page.evaluate(({start, phases}) => {
    const f = window.fms;
    f.pause();
    return phases.map(phase => {
      f.seek(start + (f.duration - start) * phase);
      return f.positions();
    });
  }, {start, phases});
}

function comparePoses(expected, actual) {
  let max_m = 0, joints = 0, excursion_m = 0;
  for (let i = 0; i < phases.length; i++) {
    const names = Object.keys(expected[i]).sort();
    assert.deepEqual(Object.keys(actual[i]).sort(), names);
    for (const name of names) {
      const position = actual[i][name];
      const distance = ref => Math.hypot(...position.map((v, axis) => v - ref[axis]));
      max_m = Math.max(max_m, distance(expected[i][name]));
      excursion_m = Math.max(excursion_m, distance(actual[0][name]));
      joints++;
    }
  }
  assert(joints > 100 && excursion_m > .1, 'Expected an articulated MPFB repetition');
  assert(max_m < 1e-5, 'Phase-matched joint discrepancy in metres: ' + max_m);
  return {phases, joint_comparisons: joints, max_m, excursion_m};
}

async function build(page, origin, duration, expectCached) {
  const entry = {duration, stages: [], stage_codes: [], started: new Date().toISOString()};
  report.builds.push(entry);
  const api = origin + '/api/squat-builds';
  const select = page.locator('#build-duration');
  await page.locator('#build-arm-path').selectOption(armPath);
  await select.selectOption(String(duration));
  const started = page.waitForResponse(r => r.url() === api && r.request().method() === 'POST');
  const polling = page.waitForRequest(r => r.method() === 'GET' && r.url().startsWith(api + '/'));
  const [submitted, firstPoll] = await Promise.all([started, polling, page.locator('#build-start').click()]);
  assert.deepEqual(submitted.request().postDataJSON(), {variation: 'air-squat', duration_s: duration, arm_path: armPath});
  if (fromSource && report.builds.length === 1) {
    const id = firstPoll.url().split('/').at(-1);
    assert.equal(new URL(page.url()).searchParams.get('pending'), id);
    let submissions = 0;
    const observe = request => { if (request.method() === 'POST') submissions++; };
    page.on('request', observe);
    await page.reload();
    await page.waitForFunction(() => ['queued', 'building'].includes(document.querySelector('#build-status').dataset.state));
    page.off('request', observe);
    assert.equal(submissions, 0);
    assert(await page.locator('#build-start').isDisabled());
    assert.equal(await select.inputValue(), String(duration));
    assert.equal(await page.locator('#build-arm-path').inputValue(), armPath);
    assert.equal(new URL(page.url()).searchParams.get('pending'), id);
    report.reconnected = {id, posts_after_reload: submissions, stage: await page.locator('#build-status').textContent()};
    await page.screenshot({path: out + '/resumed-build.png', fullPage: true});
  }
  const deadline = Date.now() + timeout;
  let job;
  // The UI navigates immediately on a cache hit. Read status independently
  // from its actual polling URL so navigation cannot discard the response body.
  while (Date.now() < deadline) {
    const response = await page.request.get(firstPoll.url());
    assert(response.ok(), 'Build poll failed: HTTP ' + response.status());
    job = await response.json();
    assert.equal(job.duration_s, duration);
    assert.equal(job.arm_path, armPath);
    if (!entry.stage_codes.includes(job.stage_code)) entry.stage_codes.push(job.stage_code);
    if (entry.stages.at(-1) !== job.stage) {
      entry.stages.push(job.stage);
      console.log(duration + 's · ' + job.stage);
    }
    if (['ready', 'failed'].includes(job.state)) break;
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  assert.equal(job.state, 'ready', JSON.stringify(job));
  assert.match(job.id, /^[a-f0-9]{64}$/);
  assert.equal(typeof job.cached, 'boolean', 'Missing cache disposition');
  if (expectCached !== undefined) assert.equal(job.cached, expectCached, 'Unexpected build cache state');
  // Observe the actual navigation, then the decoded GLB. An unrelated media
  // load event can lag both milestones while other Blender/Chromium runs render.
  try {
    await page.waitForURL(url => url.pathname === '/studio/' &&
      url.searchParams.get('fixture') === 'bodyweight-timed' && url.searchParams.get('build') === job.id,
      {waitUntil: 'commit', timeout: 120_000});
    await page.waitForFunction(() => window.fms?.ready || window.fms?.error, null, {timeout: 120_000});
  } catch (error) {
    entry.last_view = {url: page.url(), status: await page.locator('#status').textContent(),
      build_status: await page.locator('#build-status').textContent()};
    throw error;
  }
  const timing = await page.evaluate(() => ({duration: window.fms.duration, error: window.fms.error}));
  assert.equal(timing.error, undefined);
  assert.equal(timing.duration, duration);
  const base = 'outputs/squat-builds/' + job.id + '/';
  const model = base + 'squat-technical.glb';
  const linkedHash = await page.locator('[data-file="squat-technical.glb"]').evaluate(async link => {
    const bytes = await (await fetch(link.href)).arrayBuffer();
    const hash = await crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, '0')).join('');
  });
  assert.equal(linkedHash, job.glb_sha256);
  const buildRecord = await json(base + 'build.json');
  assert.equal(buildRecord.arm_path, armPath);
  assert.equal(buildRecord.duration_s, duration);
  assert.equal(buildRecord.build_id, job.id);
  assert.equal(buildRecord.glb_sha256, digest(await readFile(model)));
  Object.assign(entry, {cached: job.cached, id: job.id, model_sha256: buildRecord.glb_sha256,
    completed: new Date().toISOString(), url: page.url()});
  return {duration, base, id: job.id, parent: buildRecord.parent_glb_sha256, modelHash: buildRecord.glb_sha256};
}

async function download(page, build, camera) {
  const selector = page.locator('#archive-camera');
  if (await selector.inputValue() !== camera) await selector.selectOption(camera);
  await page.waitForFunction(() => {
    const video = document.querySelector('video');
    return !document.querySelector('#archive-save').disabled && video.currentSrc.startsWith('blob:') && video.readyState >= 2;
  });
  const preview = await page.locator('video').evaluate(async video => {
    const bytes = await (await fetch(video.currentSrc)).arrayBuffer();
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    return {sha256: Array.from(hash, b => b.toString(16).padStart(2, '0')).join(''), duration: video.duration};
  });
  assert(Math.abs(preview.duration - build.duration) < 1 / 30);
  const index = await json(build.base + 'review-archives.json');
  assert.equal(index.glb_sha256, build.modelHash);
  const expected = index.archives[camera];
  assert.equal(preview.sha256, expected.preview_sha256);
  const [archive] = await Promise.all([page.waitForEvent('download'), page.locator('#archive-save').click()]);
  assert.equal(archive.suggestedFilename(), expected.file);
  const file = out + '/' + expected.file;
  await archive.saveAs(file);
  await page.waitForFunction(hash => document.querySelector('#archive-status').textContent.includes(hash), expected.sha256);
  assert.equal(digest(await readFile(file)), expected.sha256);
  assert.equal(digest(await readFile(build.base + expected.file)), expected.sha256);
  const audited = JSON.parse(execFileSync('python', ['-c', inspectArchive, file, build.id,
    String(build.duration), camera, build.modelHash, preview.sha256, armPath, build.parent], {encoding: 'utf8', windowsHide: true}));
  report.downloads.push({duration: build.duration, camera, file: expected.file, sha256: expected.sha256,
    preview, ...audited});
  return audited.asset_id;
}

async function observePlayback(page) {
  const result = await page.evaluate(async () => {
    const f = window.fms;
    f.seek(f.duration - .2);
    let last = f.trackTimes()[0];
    const start = performance.now();
    while (performance.now() - start < 10_000) {
      await new Promise(requestAnimationFrame);
      const next = f.trackTimes()[0];
      if (last > f.duration / 2 && next < f.duration / 2) return {from: last, to: next};
      last = next;
    }
    throw Error('No rendered playback seam crossing within 10 seconds');
  });
  return result;
}

async function inspectRecordedFrame(page, seconds, camera) {
  const video = page.locator('video');
  await video.scrollIntoViewIfNeeded();
  const presented = await video.evaluate(async (v, time) => {
    v.pause();
    const shown = new Promise((resolve, reject) => {
      let last;
      const timeout = setTimeout(() => reject(Error(
        `Requested frame ${time} s, last presented ${last} s, media clock ${v.currentTime} s, readyState ${v.readyState}.`)), 30000);
      function observe(_, frame) {
        last = frame.mediaTime;
        if (Math.abs(frame.mediaTime - time) < .00001) {
          clearTimeout(timeout);
          resolve(frame.mediaTime);
        } else {
          v.requestVideoFrameCallback(observe);
        }
      }
      v.requestVideoFrameCallback(observe);
    });
    const sought = new Promise(resolve => v.addEventListener('seeked', resolve, {once:true}));
    v.currentTime = time + .008;
    const [timestamp] = await Promise.all([shown, sought]);
    return timestamp;
  }, seconds);
  assert(Math.abs(presented - seconds) < .00001);
  await page.getByRole('button', {name:'Inspect this frame in 3D'}).click();
  const state = await page.evaluate(() => ({
    paused:document.querySelector('video').paused && document.querySelector('#play').textContent === 'Play',
    clip_times:window.fms.trackTimes(),
    status:document.querySelector('#frame-status').textContent,
  }));
  assert(state.paused && state.clip_times.every(t => Math.abs(t - presented) < .00001));
  assert(state.status.includes(camera) && state.status.includes(presented.toFixed(3)));
  return {camera, presented_s:presented, ...state};
}

async function reopenDownload(download, expected, pickFile = false) {
  // Simulate a receiver with the small viewer, standard Python and Three.
  // No parent model, outputs, generator, NumPy, Blender or capture folders.
  const receiver = resolve(out, 'receiver');
  const runtime = [
    'studio/serve.py', 'studio/squat_portable.py', 'studio/squat_timing.py',
    'index.html', 'studio/index.html', 'studio/viewer.js', 'studio/open_review.js', 'studio/squat_pose_review.js', 'studio/review/index.html',
    'studio/review/review.js', 'studio/review/style.css', 'studio/review/packet.js', 'studio/review/catalog.js',
    'node_modules/three/build/three.module.js', 'node_modules/three/LICENSE',
    ...['controls/OrbitControls.js','loaders/GLTFLoader.js','utils/BufferGeometryUtils.js']
      .map(file => 'node_modules/three/examples/jsm/' + file),
  ];
  for (const file of runtime) {
    const dest = resolve(receiver, file);
    await mkdir(dirname(dest), {recursive: true});
    await copyFile(file, dest);
  }
  const archive = resolve(out, download.file);
  const args = pickFile ? ['--port', '0'] : ['--review-zip', archive, '--sha256', download.sha256];
  const reader = spawn('python', ['-S', '-u', 'studio/serve.py', ...args],
    {cwd: receiver, windowsHide: true, stdio: ['ignore','pipe','pipe']});
  const page = await browser.newPage({viewport: {width: 800, height: 800}});
  let stderr = '';
  reader.stderr.on('data', bytes => { stderr = (stderr + bytes).slice(-4096); });
  page.on('pageerror', error => report.errors.push(error.message));
  try {
    const url = await new Promise((ok, fail) => {
      let output = '';
      reader.stdout.on('data', bytes => {
        output += bytes;
        const match = output.match(/http:\/\/127\.0\.0\.1:\d+\/\S*/);
        if (match) ok(match[0]);
      });
      reader.once('error', fail);
      reader.once('exit', code => fail(Error('Portable viewer exited ' + code + '\n' + stderr)));
    });
    if (!pickFile) {
      const clip = download.camera + '.mp4';
      const bytes = await readFile(expected.base + clip);
      const mediaUrl = new URL('/portable-review/' + clip, url).href;
      for (const [range, start, stop] of [['bytes=17-63',17,64], ['bytes=-17',bytes.length-17,bytes.length],
        [`bytes=${bytes.length-6}-`,bytes.length-6,bytes.length]]) {
        const part = await page.request.get(mediaUrl, {headers:{Range:range}});
        assert.equal(part.status(), 206);
        assert.equal(part.headers()['content-range'], `bytes ${start}-${stop-1}/${bytes.length}`);
        assert.deepEqual(await part.body(), bytes.subarray(start, stop));
      }
      const pastEnd = await page.request.get(mediaUrl, {headers:{Range:`bytes=${bytes.length}-`}});
      assert.equal(pastEnd.status(), 416);
      assert.equal(pastEnd.headers()['content-range'], `bytes */${bytes.length}`);
    }
    await page.goto(url);
    if (pickFile) {
      await page.getByRole('link', {name: 'Open a timed review ZIP'}).click();
      const source = page.locator('#open-review').getByLabel('Review ZIP', {exact: true});
      const submit = page.getByRole('button', {name: 'Open package'});
      await source.setInputFiles({name: 'incomplete.zip', mimeType: 'application/zip', buffer: Buffer.from('incomplete')});
      await submit.click();
      await page.waitForFunction(() => document.querySelector('#review-feedback').textContent.includes('Invalid timed review'));
      assert(await page.locator('#asset-files').isHidden());
      report.blocked.push(await page.locator('#review-feedback').textContent());
      await source.setInputFiles(archive);
      await page.getByText('Match a sender’s SHA-256').click();
      await page.getByLabel('Expected ZIP SHA-256').fill('0'.repeat(64));
      await submit.click();
      await page.waitForFunction(() => document.querySelector('#review-feedback').textContent.includes('supplied SHA-256'));
      assert(await page.locator('#asset-files').isHidden());
      report.blocked.push(await page.locator('#review-feedback').textContent());
      await page.getByLabel('Expected ZIP SHA-256').fill(download.sha256);
      await submit.click();
    }
    await page.waitForFunction(() => window.fms?.ready || window.fms?.error);
    assert.equal(await page.evaluate(() => window.fms.duration), expected.duration);
    assert((await page.locator('#status').textContent()).includes(download.sha256));
    assert((await page.locator('#status').textContent()).includes(armPath));
    assert(await page.locator('#build-start').isHidden());
    await page.waitForFunction(() => document.querySelector('video').readyState >= 2);
    assert.equal(await page.locator('video').evaluate(v => v.duration), expected.duration);
    const hashes = await page.evaluate(async () => {
      async function fingerprint(url) {
        const response = await fetch(url);
        const bytes = await crypto.subtle.digest('SHA-256', await response.arrayBuffer());
        return Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2, '0')).join('');
      }
      return {model: await fingerprint(document.querySelector('[data-file="squat-technical.glb"]').href),
        recording: await fingerprint(document.querySelector('video').currentSrc)};
    });
    assert.equal(hashes.model, expected.modelHash);
    assert.equal(hashes.recording, download.preview.sha256);
    assert.equal((await page.request.get(new URL('/outputs/bodyweight-contact/squat-technical.glb', url).href)).status(), 404);
    const wrap = await observePlayback(page);
    const inspected = await inspectRecordedFrame(page, expected.duration / 2, download.camera);
    const label = pickFile ? 'opened-file' : 'received';
    await page.screenshot({path: out + '/' + label + '-side.png', fullPage: true});
    await page.setViewportSize({width: 320, height: 640});
    await page.waitForFunction(() => {
      const wrap = document.querySelector('#canvas-wrap'), canvas = wrap.querySelector('canvas');
      return document.documentElement.scrollWidth <= innerWidth && wrap.clientWidth === 280 &&
        wrap.clientHeight === 280 && canvas.width === 280 && canvas.height === 280 &&
        !document.querySelector('#label').getClientRects().length && document.querySelector('header small').getClientRects().length > 0;
    });
    await page.screenshot({path: out + '/' + label + '-320.png', fullPage: true});
    report[pickFile ? 'file_open' : 'portable'] = {zip: download.file, sha256: download.sha256, model: expected.modelHash,
      recording_sha256: hashes.recording,
      duration: expected.duration, camera: download.camera, wrap, inspected, mobile_canvas_px: [280,280], runtime};
  } finally {
    await page.close();
    reader.kill();
  }
}

try {
  const origin = await new Promise((resolve, reject) => {
    let buffer = '';
    server.stdout.on('data', bytes => {
      buffer = (buffer + bytes).slice(-1024);
      const match = buffer.match(/http:\/\/127\.0\.0\.1:\d+(?=\/)/);
      if (match) resolve(match[0]);
    });
    server.once('error', reject);
    server.once('exit', code => reject(Error('Local Studio exited ' + code + '\n' + stderr)));
  });
  browser = await chromium.launch();
  report.browser = browser.version();
  const page = await browser.newPage({viewport: {width: 1080, height: 900}});
  page.on('pageerror', error => report.errors.push(error.message));
  let downloads = 0;
  page.on('download', () => downloads++);
  if (recovering) {
    const model = '/outputs/bodyweight-contact/squat-technical.glb';
    if (fromSource) await assert.rejects(access('outputs'), {code: 'ENOENT'});
    if (bootstrap) await assert.rejects(access('outputs/bodyweight-contact'), {code: 'ENOENT'});
    assert.equal((await page.request.get(origin + model)).status(), 404);
    await openStudy(page, origin, true);
    if (fromSource) {
      const expired = new URL(page.url());
      expired.searchParams.set('pending', '0'.repeat(64));
      await page.goto(expired.href);
      await page.waitForFunction(() => document.querySelector('#build-status').dataset.state === 'failed');
      assert.match(await page.locator('#build-status').textContent(), /Build request not found/);
      assert(await page.locator('#build-start').isEnabled());
      assert.equal(new URL(page.url()).searchParams.has('pending'), false);
      report.blocked.push(await page.locator('#build-status').textContent());
    }
    const result = await build(page, origin, 3, false);
    const restored = await page.request.get(origin + model);
    assert.equal(restored.status(), 200);
    const parentHash = digest(await restored.body());
    assert.equal(parentHash, 'f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97');
    report.recovery = {parent_sha256: parentHash, recovered_build: result.id, initial_http_status: 404,
      source: fromSource ? 'source-only checkout with installed dependencies' :
        bootstrap ? 'prepared MPFB control' : 'contact review ZIP'};
    if (fromSource) {
      const dir = 'outputs/bodyweight/';
      const glb = digest(await readFile(dir + 'squat-technical.glb'));
      const side = digest(await readFile(dir + 'side.mp4'));
      assert.equal(glb, 'd5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7');
      assert.equal(side, 'd50d3e97ea4fa7db3885ad030d2921309d9496582980b6c901239a8da88da803');
      assert.equal((await json(dir + 'validation.json')).technical_pass, true);
      const tests = await readFile(dir + 'tests.log', 'utf8');
      assert.match(tests, /^OK(?: \(skipped=\d+\))?\s*$/m);
      report.original = {glb_sha256: glb, side_sha256: side, regression_summary: tests.trim().split(/\r?\n/).slice(-3)};
    }
    if (bootstrap) {
      const evidence = await json('outputs/bodyweight-contact/provenance.json');
      assert.equal(evidence.glb_sha256, parentHash);
      assert.equal(evidence.public_ready, false);
      assert((await json('outputs/bodyweight-contact/validation.json')).technical_pass);
      assert(report.builds[0].stages.some(stage => /contact study|contact.*Blender/i.test(stage)));
    }
  }
  await openStudy(page, origin);
  const sourceSeconds = await page.evaluate(() => window.fms.duration);
  assert(Math.abs(sourceSeconds - 91 / 30) < 1e-6, 'Unexpected Cycle 1 contact source');
  const lowReference = await samplePoses(page, 1 / 30);
  let reference = counterbalance ? null : lowReference;
  const initialCache = options.length && !recovering ? options[0] === '--expect-warm' : undefined;
  const verified = [];
  for (const duration of [3, 4]) {
    if (duration === 4) {
      await page.setViewportSize({width: 320, height: 700});
      assert(await page.locator('#build-arm-path').isVisible());
      // The previous 3-second ZIP must not be offered as the pending 4-second build.
      await page.locator('#build-duration').selectOption('4');
      await page.route('**/api/squat-builds', route => route.fulfill({status: 503,
        json: {error: 'Simulated unavailable builder'}}), {times: 1});
      await page.locator('#build-start').click();
      await page.waitForFunction(() => document.querySelector('#build-status').dataset.state === 'failed');
      report.blocked.push(await page.locator('#build-status').textContent());
      assert(await page.locator('#archive-save').isHidden());
      assert(await page.locator('#build-start').isEnabled());
      assert.equal(new URL(page.url()).searchParams.get('build'), verified[0].id);
    }
    const result = await build(page, origin, duration, recovering ? duration === 3 : initialCache);
    const entry = report.builds.at(-1);
    if (!reference) {
      const study = await browser.newPage();
      try {
        await study.goto(origin + '/studio/?fixture=bodyweight-counterbalance');
        await study.waitForFunction(() => window.fms?.ready || window.fms?.error);
        reference = await samplePoses(study, 1 / 30);
      } finally {
        await study.close();
      }
    }
    entry.wrap = await observePlayback(page);
    const actual = await samplePoses(page, 0);
    entry.pose_parity = comparePoses(reference, actual);
    if (counterbalance) {
      const peak = name => Math.max(...actual.map((pose, i) =>
        Math.hypot(...pose[name].map((v, axis) => v - lowReference[i][name][axis]))));
      entry.difference_from_low_arm_m = {wristL: peak('wristL'), wristR: peak('wristR'), root: peak('root')};
      assert(peak('wristL') > .05 && peak('wristR') > .05 && peak('root') < .00001);
    }
    if (duration === 4) {
      entry.mobile = await page.evaluate(() => ({viewport: innerWidth, page: document.documentElement.scrollWidth,
        canvas: [document.querySelector('canvas').width, document.querySelector('canvas').height]}));
      assert.deepEqual(entry.mobile, {viewport: 320, page: 320, canvas: [280,280]});
    }
    await page.evaluate(() => { window.fms.view('side'); window.fms.seek(window.fms.duration / 2); });
    await page.screenshot({path: out + '/' + duration + 's-side.png', fullPage: true});
    result.assetId = await download(page, result, 'front');
    assert.equal(await download(page, result, 'side'), result.assetId);
    verified.push(result);
  }
  const [three, four] = verified;
  for (const field of ['id', 'modelHash', 'assetId']) assert.notEqual(three[field], four[field], field);

  // An internally valid 3-second verdict cannot authorize a 4-second download.
  const before = downloads;
  const wrongIndex = await json(four.base + 'review-archives.json');
  const staleEvidence = await page.request.get(origin + '/' + four.base + wrongIndex.archives.side.file, {
    headers:{'X-Review-Provenance':'0'.repeat(64)},
  });
  assert.equal(staleEvidence.status(), 422);
  assert.match((await staleEvidence.json()).error, /packaged provenance.json differs/);
  const foreign = (await json(three.base + 'review-archives.json')).archives.side;
  Object.assign(wrongIndex.archives.side, {file:foreign.file, sha256:foreign.sha256});
  await page.route('**/' + four.base + 'review-archives.json', route => route.fulfill({json:wrongIndex}), {times:1});
  await page.locator('#archive-save').click();
  await page.waitForFunction(() => document.querySelector('#archive-status').textContent.includes('timed build receipt'));
  assert.equal(downloads, before);
  report.blocked.push(await page.locator('#archive-status').textContent());
  await page.route('**/' + four.base + 'validation.json',
    route => route.fulfill({path: three.base + 'validation.json'}), {times: 1});
  await page.locator('#archive-save').click();
  await page.waitForFunction(() => document.querySelector('#archive-status').textContent.includes('unavailable'));
  assert.equal(downloads, before);
  report.blocked.push(await page.locator('#archive-status').textContent());
  assert.equal(await download(page, four, 'side'), four.assetId);

  const restored = await build(page, origin, 3, true);
  assert.equal(restored.id, three.id);
  assert.equal(restored.modelHash, three.modelHash);
  assert.equal(await download(page, restored, 'front'), three.assetId);
  assert.equal(downloads, report.downloads.length);
  await page.close();
  const delivery = report.downloads.find(d => d.duration === 4 && d.camera === 'side');
  await reopenDownload(delivery, four);
  await reopenDownload(delivery, four, true);
  assert.deepEqual(report.errors, []);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.stack || String(error);
  throw error;
} finally {
  await browser?.close();
  server.kill();
  report.finished = new Date().toISOString();
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  console.log(out + '/report.json');
}
