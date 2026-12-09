// Exercise the ordinary library on a receiver without a WebGL context. The
// builder's own Chromium process still has to render and qualify the actual GLB.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import {access, mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {chromium} from 'playwright';

const args = process.argv.slice(2);
assert(args.length === 0 || args.length === 1 && args[0] === '--expect-source');
const cold = args.includes('--expect-source');
if (cold) await assert.rejects(access('outputs'), {code:'ENOENT'});
await mkdir('work/squat-recording-smoke', {recursive:true});
const out = await mkdtemp('work/squat-recording-smoke/run-');
const report = {status:'FAIL', cold, builds:[], packages:[], errors:[]};
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const json = async path => JSON.parse(await readFile(path, 'utf8'));
const server = spawn('python', ['-u', 'studio/serve.py', '--port', '0'], {windowsHide:true});
server.stderr.resume();
let browser;
try {
  const url = (await once(server.stdout, 'data'))[0].toString().trim().split(' ').at(-1);
  browser = await chromium.launch({args:['--disable-webgl']});
  report.browser = browser.version();
  const page = await browser.newPage({viewport:{width:320, height:720}});
  page.on('pageerror', error => report.errors.push(error.message));

  async function recording() {
    await page.waitForFunction(() => window.fms?.mode === 'recording' && document.querySelector('video').readyState >= 2);
    assert(await page.locator('#renderer-status').isVisible());
    assert(await page.locator('#play').isHidden());
    assert(await page.locator('#inspect-frame').isHidden());
    const data = await page.evaluate(async () => {
      const v = document.querySelector('video');
      await v.play();
      const frame = await new Promise(done => v.requestVideoFrameCallback((_, info) => done(info.mediaTime)));
      v.pause();
      const checksum = await crypto.subtle.digest('SHA-256', await (await fetch(v.currentSrc)).arrayBuffer());
      return {duration:v.duration, width:v.videoWidth, frame, page_width:document.documentElement.scrollWidth,
        ready_3d:window.fms.ready, sha256:Array.from(new Uint8Array(checksum), n => n.toString(16).padStart(2,'0')).join('')};
    });
    assert(!data.ready_3d && data.page_width === 320 && data.width === 512);
    return data;
  }
  for (const arm of ['counterbalance','low-arm']) for (const seconds of [3,4]) {
    await page.goto(url);
    await page.getByRole('link', {name:'Build a timed air squat', exact:true}).click();
    if (arm === 'counterbalance' && seconds === 4) {
      // The preceding build prepared the original contact study, even on a cold checkout.
      const runtime = '**/node_modules/three/**';
      await page.route(runtime, route => route.abort());
      await page.reload();
      const contactPreview = await recording();
      assert.match(await page.locator('#renderer-status').innerText(), /Three.js runtime/);
      const contactIndex = await json('outputs/bodyweight-contact/review-archives.json');
      assert.equal(contactPreview.sha256, contactIndex.archives.front.preview_sha256);
      const contactSave = page.getByRole('button', {name:'Download contact study ZIP', exact:true});
      const [contact] = await Promise.all([page.waitForEvent('download'), contactSave.click()]);
      const contactPath = resolve(out, contact.suggestedFilename());
      await contact.saveAs(contactPath);
      assert.equal(hash(await readFile(contactPath)), contactIndex.archives.front.sha256);
      await page.goto(url + 'studio/?fixture=review-file');
      await page.locator('#review-file').setInputFiles(contactPath);
      await page.getByRole('button', {name:'Open package'}).click();
      await page.waitForFunction(() => document.querySelector('#review-feedback').textContent.includes('original Low Arm contact study'));
      report.contact_study = {archive:contact.suggestedFilename(), recording:contactPreview,
        withoutThree:true, recovery:await page.locator('#review-feedback').textContent()};
      await page.unroute(runtime);
      await page.getByRole('link', {name:'build a timed air squat', exact:true}).click();

      // A saved Counterbalance job from an earlier server has no in-memory status.
      const expired = new URL(page.url());
      expired.searchParams.set('pending', 'c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675');
      await page.goto(expired.href);
      await page.waitForFunction(() => document.querySelector('#build-status').dataset.state === 'failed');
      report.expired_job = await page.locator('#build-status').textContent();
      assert.match(report.expired_job, /expired.*4-second Counterbalance/);
      assert.equal(await page.locator('#build-arm-path').inputValue(), arm);
      assert.equal(await page.locator('#build-duration').inputValue(), String(seconds));
    } else {
      await page.locator('#build-arm-path').selectOption(arm);
      await page.locator('#build-duration').selectOption(String(seconds));
    }
    const [submitted] = await Promise.all([
      page.waitForResponse(r => r.request().method() === 'POST' && r.url().endsWith('/api/squat-builds')),
      page.locator('#build-start').click(),
    ]);
    const {id} = await submitted.json();
    const timeout = 45 * 60_000;
    await page.waitForFunction(key => new URL(location.href).searchParams.get('build') === key ||
      document.querySelector('#build-status')?.dataset.state === 'failed', id, {timeout});
    assert.equal(new URL(page.url()).searchParams.get('build'), id, await page.locator('#build-status').textContent());
    const job = await (await page.request.get(url + 'api/squat-builds/' + id)).json();
    assert(job.state === 'ready' && job.arm_path === arm && job.duration_s === seconds);
    if (cold) assert.equal(job.cached, false);
    const base = 'outputs/squat-builds/' + id + '/';
    const index = await json(base + 'review-archives.json');
    const model = hash(await readFile(base + 'squat-technical.glb'));
    assert.equal(model, job.glb_sha256);
    report.builds.push({id, arm, seconds, model, cached:job.cached});
    console.log(arm, seconds, model);
    for (const camera of ['front','side']) {
      // Exercise a saved timed link and its ZIP without the Three.js runtime.
      const withoutThree = camera === 'side';
      const runtime = '**/node_modules/three/**';
      if (withoutThree) await page.route(runtime, route => route.abort());
      await page.goto(url + 'studio/?fixture=bodyweight-timed&build=' + id);
      await page.locator('#archive-camera').selectOption(camera);
      await page.waitForFunction(() => !document.querySelector('#archive-save').disabled);
      const preview = await recording();
      const entry = index.archives[camera];
      assert.equal(preview.sha256, entry.preview_sha256);
      assert.equal(preview.duration, seconds);
      const [download] = await Promise.all([page.waitForEvent('download'), page.locator('#archive-save').click()]);
      assert.equal(download.suggestedFilename(), entry.file);
      const path = resolve(out, entry.file);
      await download.saveAs(path);
      assert.equal(hash(await readFile(path)), entry.sha256);
      await page.goto(url + 'studio/?fixture=review-file');
      await page.locator('#review-file').setInputFiles(path);
      await page.getByText('Match a sender’s SHA-256').click();
      await page.locator('#review-hash').fill(entry.sha256);
      await page.getByRole('button', {name:'Open package'}).click();
      const reopened = await recording();
      assert.equal(reopened.sha256, preview.sha256);
      assert.equal(reopened.duration, seconds);
      const status = await page.locator('#status').textContent();
      assert(status.includes(entry.sha256) && status.includes(arm) && status.includes('unapproved'));
      assert(await page.locator('#build-start').isHidden());
      report.packages.push({id, camera, file:entry.file, zip_sha256:entry.sha256, preview, reopened, withoutThree});
      if (withoutThree) {
        assert.match(await page.locator('#renderer-status').textContent(), /Three.js runtime/);
        if (arm === 'counterbalance' && seconds === 4) {
          await page.screenshot({path:out + '/opened-side-320.png', fullPage:true});
        }
        await page.unroute(runtime);
      }
    }
    await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  }
  assert.equal(new Set(report.builds.map(b => b.model)).size, 4);
  assert.equal(new Set(report.builds.map(b => b.id)).size, 4);
  assert.equal(new Set(report.packages.map(p => p.zip_sha256)).size, 8);
  assert.deepEqual(report.errors, []);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.stack;
  throw error;
} finally {
  await browser?.close();
  server.kill();
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  console.log(out + '/report.json');
}
