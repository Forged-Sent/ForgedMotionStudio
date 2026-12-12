// Reopen a sealed curl through Studio's file picker or a minimal read-only session.
import assert from 'node:assert/strict';
import {spawn, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {copyFile, mkdir, readFile, writeFile} from 'node:fs/promises';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from './capture_evidence.mjs';
import {checkTeardown, holdImage} from './preview_lifecycle_checks.mjs';

const [zip, expected, out, mode] = process.argv.slice(2);
if (!zip || !/^[a-f0-9]{64}$/.test(expected ?? '') || !out) {
  throw Error('Usage: node studio/curl_review_smoke.mjs <review.zip> <SHA-256> <evidence directory> [local origin | --portable]');
}
const portable = mode === '--portable';
const localOrigin = portable ? null : mode;
if (localOrigin && !/^http:\/\/127\.0\.0\.1:[0-9]+$/.test(localOrigin)) throw Error('Use a loopback Studio origin');
const root = fileURLToPath(new URL('../', import.meta.url));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
assert.equal(hash(await readFile(zip)), expected);
await beginCapture(out);
const args = ['-B', '-u', 'studio/serve.py', '--port', '0'];
let cwd = root, sessionZip;
if (portable) {
  cwd = resolve(out, 'reader');
  await mkdir(cwd);
  const runtime = [
    'studio/serve.py', 'studio/squat_portable.py', 'studio/squat_timing.py', 'studio/animation_recipe.py',
    'studio/animation_recipe_archive.py', 'studio/curl_review.py', 'studio/curl_review.html', 'studio/curl_review.js',
    'studio/athlete_appearance.js', 'studio/hand_review_evidence.mjs', 'studio/review/packet.js', 'studio/review/catalog.js',
    'node_modules/three/build/three.module.js', 'node_modules/three/LICENSE',
    ...['controls/OrbitControls.js', 'loaders/GLTFLoader.js', 'utils/BufferGeometryUtils.js']
      .map(file => 'node_modules/three/examples/jsm/' + file),
  ];
  for (const file of runtime) {
    const destination = resolve(cwd, file);
    await mkdir(dirname(destination), {recursive:true});
    await copyFile(resolve(root, file), destination);
  }
  sessionZip = resolve(out, 'session-input.zip');
  await copyFile(zip, sessionZip);
  args.unshift('-E', '-S');
  args.push('--curl-review-zip', sessionZip);
}
let browser;
let server;
const report = {status:'NOT VERIFIED', mode:portable ? 'read-only session' : 'file picker',
  archive_sha256:expected, views:[], frames:[], refused:[], page_errors:[], live_bundle_requests:[]};

try {
  let address = localOrigin;
  if (!address) {
    if (portable) {
      for (const [extra, message] of [[[], /requires.*--sha256/], [['--sha256', '0'.repeat(64)], /fingerprint differs/]]) {
        const denied = spawnSync('python', [...args, ...extra], {cwd, encoding:'utf8', windowsHide:true, timeout:10000});
        assert(denied.status > 0, denied.error?.message);
        assert.match(denied.stderr, message);
        assert.doesNotMatch(denied.stdout, /http:\/\//);
        report.refused.push({case:'startup ' + (extra.length ? 'with wrong fingerprint' : 'without fingerprint')});
      }
    }
    server = spawn('python', portable ? [...args, '--sha256', expected] : args, {
      cwd, windowsHide:true, stdio:['ignore','pipe','inherit'],
    });
    address = await new Promise((ready, reject) => {
      let output = '';
      server.stdout.on('data', data => {
        output += data;
        const match = output.match(/http:\/\/127\.0\.0\.1:\d+\/\S*\r?\n/);
        if (match) ready(match[0].trim());
      });
      server.once('error', reject);
      server.once('exit', code => reject(Error('Studio exited ' + code)));
    });
  }
  const origin = new URL(address).origin;
  const url = portable ? address : origin + '/studio/curl_review.html';
  report.url = url;
  if (portable) {
    assert.equal(new URL(url).searchParams.get('sha256'), expected);
    // A replacement of the chosen disk file after startup cannot change the session.
    await writeFile(sessionZip, 'Changed after verification');
  }
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  report.browser = browser.version();

  async function newPage(width) {
    const page = await browser.newPage({viewport:{width, height:900}, acceptDownloads:true});
    await page.addInitScript(trackResources);
    page.on('pageerror', error => report.page_errors.push(error.message));
    page.on('request', request => {
      if (page.url() === url && request.url().startsWith(origin + '/outputs/')) report.live_bundle_requests.push(request.url());
    });
    if (portable) await page.goto(url);
    else {
      await page.goto(origin + '/studio/review/');
      await page.getByRole('link', {name:'Open a curl diagnostic'}).click();
      assert.equal(page.url(), url);
    }
    assert.match(await page.locator('header').innerText(), /generation is blocked/);
    return page;
  }

  async function verdict(page) {
    await page.waitForFunction(() => window.curlReview ||
      document.querySelector('#status').textContent.startsWith('NOT VERIFIED'));
    return page.locator('#status').innerText();
  }

  async function open(page, path, sha256) {
    await page.locator('#review-file').setInputFiles(path);
    await page.locator('#review-sha').fill(sha256);
    await page.getByRole('button',{name:'Open package'}).click();
    return verdict(page);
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
    if (portable) {
      assert.equal(await page.locator('#receiver').isVisible(), false);
      assert.equal(await page.getByRole('link', {name:'Studio evidence library'}).isVisible(), false);
      assert.match(await verdict(page), /integrity PASS.*Engineering BLOCKED/);
    } else {
      assert.equal(await page.getByRole('link', {name:'Studio evidence library'}).isVisible(), true);
      assert.match(await open(page, zip, ''), /NOT VERIFIED.*SHA-256/);
      assert.equal(await page.locator('#result').isVisible(), false);
      report.refused.push({width, case:'missing expected SHA-256'});
      assert.match(await open(page, zip, '0'.repeat(64)), /NOT VERIFIED.*fingerprint differs/);
      assert.equal(await page.locator('#result').isVisible(), false);
      report.refused.push({width, case:'different expected SHA-256'});
      // Interrupt a valid package after some URLs were already allocated,
      // then after one of the embedded skin maps started decoding.
      for (const failure of ['partial download allocation', 'skin textures']) {
        await page.evaluate(failure => {
          if (failure === 'skin textures') {
            const create = window.createImageBitmap;
            window.createImageBitmap = async () => {
              window.createImageBitmap = create;
              throw Error('interrupted texture');
            };
          } else {
            const create = URL.createObjectURL;
            let count = 0;
            URL.createObjectURL = blob => {
              if (++count < 3) return create(blob);
              URL.createObjectURL = create;
              throw Error(failure);
            };
          }
        }, failure);
        const status = await open(page, zip, expected);
        assert.match(status, /NOT VERIFIED/);
        assert.ok(status.includes(failure),status);
        const remaining = await page.evaluate(() => ({...live}));
        assert.ok(Object.values(remaining).every(n => n === 0), JSON.stringify(remaining));
        assert.ok(await page.locator('#result').isHidden());
        assert.equal(await page.locator('#result a[download][href]').count(),0);
        report.refused.push({width, case:failure, remaining});
      }
      assert.match(await open(page, zip, expected), /integrity PASS.*Engineering BLOCKED/);
      const samples = [];
      const canvas = await page.locator('#canvas-box canvas').elementHandle();
      for (let i=0; i<5; i++) {
        if (i) assert.match(await open(page, zip, expected), /integrity PASS.*Engineering BLOCKED/);
        await frame(page, 24);
        assert.ok(await canvas.evaluate(node => node === document.querySelector('#canvas-box canvas')));
        samples.push(await page.evaluate(() => ({...live})));
        assert.deepEqual(samples.at(-1), samples[0]);
      }
      await canvas.dispose();
      (report.replacements ??= []).push({width, samples});
      await frame(page, 0);
    }
    assert.match(await page.locator('#result h2').innerText(), /right-arm dumbbell curl/);
    assert.match(await page.locator('#checks').innerText(), /Six right-hand shaft patches · PASS/);
    const sources = await page.locator('#checks li').filter({hasText:'Local source match'}).innerText();
    assert.match(sources, portable ? /NOT VERIFIED in portable review/ : /Verified \d+ of \d+|NOT VERIFIED/);
    (report.inputs ??= []).push({width, sources});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    assert.equal(await page.locator('video').getAttribute('poster'), null);
    const media = await page.evaluate(async () => {
      const video = document.querySelector('video');
      const geometry = await (await fetch(document.querySelector('#report').href)).json();
      const manifest = await (await fetch(document.querySelector('#manifest').href)).json();
      const recipe = await (await fetch(document.querySelector('#recipe').href)).json();
      const folds = geometry.measurements.filter(row => row.elbow_material?.added_fold_pass === false)
        .map(row => ({time:row.time_s, angle:row.elbow_material.maximum_added_fold_deg,
          faces:row.elbow_material.maximum_added_fold_faces}));
      const extra = geometry.elbow_fold_relaxation?.between_keys.readings ?? [];
      const additionalFailures = extra.filter(row => row.added_deg > geometry.elbow_fold_relaxation.export_limit_deg);
      for (const row of additionalFailures) folds.push({time:row.time_s, angle:row.added_deg, faces:row.faces});
      const worst = folds.sort((a,b) => b.angle - a.angle)[0];
      return {duration:video.duration, width:video.videoWidth, height:video.videoHeight,
        approval:manifest.approval, model:manifest.files[recipe.outputs.glb.path].sha256,
        video:manifest.files[recipe.outputs.loop.path].sha256, deformation:geometry.deformation_pass,
        fold:worst && {...worst, count:folds.length, samples:geometry.samples + (additionalFailures.length ? extra.length : 0)},
        samples:geometry.measurements.filter(row => [0,.5,1,1.5,2].includes(row.time_s))
          .map(row => [row.time_s, row.dumbbell_m])};
    });
    assert.deepEqual([media.duration, media.width, media.height], [2,320,320]);
    assert.match(await page.locator('#preview-warning').innerText(),
      media.deformation ? /NOT APPROVED EXERCISE/ : /REJECTED ARM GEOMETRY/);
    assert.deepEqual(media.approval, {engineering:'BLOCKED', contact:'PASS', movement:'pending',
      appearance:'pending', source_rights:'pending', public_ready:false});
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
    if (media.fold) {
      await frame(page, 0);
      assert.match(await page.locator('#fold-reading').innerText(), new RegExp(`${media.fold.count} of ${media.fold.samples}`));
      await page.getByRole('button', {name:'Inspect nearest recorded frame'}).click();
      const nearestFrame = Math.min(47, Math.round(media.fold.time * 24));
      const witness = await page.waitForFunction(time => {
        const state = window.curlReview.snapshot();
        if (state.camera === 'elbow' && Math.abs(state.presentedTime-time) < .001 &&
          Math.abs(state.pose.time-time) < .00001) return state;
      }, nearestFrame / 24).then(handle => handle.jsonValue());
      await page.locator('#preview-panel').screenshot({path:`${out}/elbow-witness-${width}.png`});
      report.views.push({width, fold:media.fold, inspected_media_s:witness.presentedTime});
    } else assert.equal(await page.locator('#fold-witness').isVisible(), false);
    report.views.push({width, duration_s:media.duration, mp4_pixels:media.width, glb_sha256:media.model,
      recording_sha256:media.video});
    if (width === 320) {
      const downloading = page.waitForEvent('download');
      await page.locator('#archive').click();
      const download = await downloading;
      const copy = out + '/' + download.suggestedFilename();
      await download.saveAs(copy);
      assert.equal(hash(await readFile(copy)), expected);
      const reopen = await newPage(width);
      if (portable) assert.match(await verdict(reopen), /Engineering BLOCKED/);
      else assert.match(await open(reopen, copy, expected), /Engineering BLOCKED/);
      const again = await frame(reopen, 24);
      assert.equal(again.archiveSha256, expected);
      report.download = {file:copy, sha256:expected, reopened_time_s:again.presentedTime};
      if (portable) {
        const badAddress = url.replace(expected, '0'.repeat(64));
        await reopen.goto(badAddress);
        assert.match(await verdict(reopen), /NOT VERIFIED.*different ZIP revision/);
        report.refused.push({width, case:'different review address fingerprint'});
        const receipt = await (await reopen.request.get(origin + '/portable-review/curl.json')).json();
        const staleStudy = {...receipt.proof, study:receipt.proof.study + ' '};
        for (const [path, replacement, message] of [
          ['/portable-review/curl.json', {status:404}, /no open curl review ZIP/],
          ['/portable-review/curl.json', {json:{...receipt, engineering:'PASS'}}, /lacks its diagnostic verdict/],
          ['/portable-review/curl.json', {json:{...receipt, proof:undefined}}, /Missing curl playback evidence/],
          ['/portable-review/curl.json', {json:{...receipt, proof:staleStudy}}, /different trusted curl study/],
          ['/portable-review/curl.json', {json:{...receipt, variation:'air-squat'}}, /different trusted curl study/],
          ['/portable-review/curl.json', {json:{...receipt, fps:30}}, /playback differs from the trusted study/],
          ['/portable-review/curl.json', {json:{...receipt, members:{...receipt.members,
            geometry:receipt.members.recipe}}}, /evidence or playback differs/],
          ['/portable-review/review.zip', {body:'Changed archive bytes'}, /differs from the selected revision/],
        ]) {
          await reopen.route(origin + path, route => route.fulfill(replacement));
          await reopen.goto(url);
          assert.match(await verdict(reopen), message);
          assert.equal(await reopen.locator('#result').isVisible(), false);
          assert.equal(await reopen.evaluate(() => typeof window.curlReview), 'undefined');
          report.refused.push({width, case:message.source});
          await reopen.unroute(origin + path);
        }
        await reopen.goto(url);
        assert.match(await verdict(reopen), /Engineering BLOCKED/);
        assert.equal((await reopen.request.get(origin + '/outputs/bodyweight/squat-technical.glb')).status(), 404);
      } else {
        assert.match(await open(reopen, copy, '0'.repeat(64)), /NOT VERIFIED/);
        assert.equal(await reopen.locator('#result').isVisible(), false);
        assert.equal(await reopen.evaluate(() => typeof window.curlReview), 'undefined');
        report.refused.push({width, case:'failed re-open clears the prior result'});
      }
      const blocked = await reopen.evaluate(async () => {
        const response = await fetch('/api/animation-builds', {method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({variation:'standing-single-arm-dumbbell-supinated-biceps-curl', duration_s:2})});
        return {status:response.status, reply:await response.json()};
      });
      assert.equal(blocked.status,portable ? 404 : 400);
      assert.equal(blocked.reply.run, undefined);
      assert.match(blocked.reply.error, portable ? /Unknown local Studio route/ : /Curl generation is blocked/);
      report.refused.push({width, case:'curl generation request', error:blocked.reply.error});
      await reopen.close();
    }
    const resume = portable ? null : await holdImage(page, () =>
      page.getByRole('button',{name:'Open package'}).click());
    report.teardown ??= [];
    report.teardown.push({width,...await checkTeardown(page,resume)});
    assert.equal(await page.locator('canvas').count(),0);
    await page.close();
  }
  assert.deepEqual(report.live_bundle_requests, []);
  assert.deepEqual(report.page_errors, []);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.message;
  throw error;
} finally {
  await finishCapture(out, report, browser, server);
}
console.log(`PASS · Chromium ${report.browser} · ${report.frames.length} synchronized frames · ${report.refused.length} rejected opens`);
