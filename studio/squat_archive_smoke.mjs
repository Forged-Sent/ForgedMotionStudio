// Exercise both camera downloads and fail-closed reads without changing the local bundle.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, mkdir, readFile, writeFile} from 'node:fs/promises';
import {chromium} from 'playwright';

const base = 'outputs/bodyweight-contact/';
const index = JSON.parse(await readFile(base + 'review-archives.json'));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const root = 'work/bodyweight-contact/review-browser/';
await mkdir(root, {recursive: true});
const out = await mkdtemp(root + 'run-');
const report = {status: 'FAIL', downloads: [], blocked: [], errors: []};
const server = spawn('python', ['-u', '-m', 'http.server', '0', '--bind', '127.0.0.1'], {
  windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'],
});
let browser;
try {
  const port = await new Promise((resolve, reject) => {
    server.stdout.on('data', bytes => {
      const match = String(bytes).match(/port (\d+)/);
      if (match) resolve(match[1]);
    });
    server.once('error', reject);
    server.once('exit', code => reject(Error('Local server exited ' + code)));
  });
  browser = await chromium.launch();
  report.browser = browser.version();
  const page = await browser.newPage({viewport: {width: 1080, height: 900}});
  page.on('pageerror', error => report.errors.push(error.message));
  let downloads = 0;
  page.on('download', () => downloads++);
  const status = page.locator('#archive-status');
  const save = page.getByRole('button', {name: 'Download contact study ZIP', exact: true});
  const origin = 'http://127.0.0.1:' + port;
  await page.goto(origin + '/');
  await page.waitForURL('**/studio/review/');
  await page.getByRole('link', {name: 'Bodyweight squat', exact: true}).click();
  await page.waitForFunction(() => document.querySelector('#title')?.textContent === 'Bodyweight squat' &&
    [...document.links].some(link => link.textContent === 'Open 3D view' && new URL(link.href).pathname === '/studio/'));
  await page.getByRole('link', {name: 'Open 3D view', exact: true}).click();
  await page.waitForURL('**/studio/');
  await page.waitForFunction(() => window.fms?.ready);
  assert.equal(await save.isVisible(), false);
  assert((await page.locator('video').getAttribute('src')).includes('/bodyweight/squat-technical.mp4'));
  await page.getByRole('link', {name: 'Open contact experiment'}).click();
  await save.waitFor();

  async function download(camera) {
    const selector = page.locator('#archive-camera');
    if (await selector.inputValue() !== camera) await selector.selectOption(camera);
    await page.waitForFunction(() => {
      const video = document.querySelector('video');
      return !document.querySelector('#archive-save').disabled && video.currentSrc.startsWith('blob:') &&
        video.readyState >= 2 && video.videoWidth > 0;
    });
    const previewHash = await page.locator('video').evaluate(async video => {
      const bytes = await (await fetch(video.currentSrc)).arrayBuffer();
      const hash = await crypto.subtle.digest('SHA-256', bytes);
      return Array.from(new Uint8Array(hash), n => n.toString(16).padStart(2, '0')).join('');
    });
    assert.equal(previewHash, index.archives[camera].preview_sha256);
    const [archive] = await Promise.all([page.waitForEvent('download'), save.click()]);
    const {file, sha256} = index.archives[camera];
    assert.equal(archive.suggestedFilename(), file);
    assert.equal(digest(await readFile(await archive.path())), sha256);
    assert.equal(digest(await readFile(base + file)), sha256);
    await page.waitForFunction(() => document.querySelector('#archive-status').textContent.includes('Download started.'));
    report.downloads.push({camera, file, sha256, previewHash});
  }
  for (const camera of ['front', 'side']) await download(camera);
  await page.setViewportSize({width: 320, height: 720});
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Mobile viewer overflow');
  await page.screenshot({path: out + '/candidate-320.png', fullPage: true});

  async function blocked(expected) {
    const before = downloads;
    await save.click();
    await page.waitForFunction(text => document.querySelector('#archive-status').textContent.includes(text), expected);
    assert.equal(downloads, before);
    report.blocked.push(await status.textContent());
  }
  async function previewBlocked(expected) {
    await page.waitForFunction(text => document.querySelector('#archive-status').textContent.includes(text), expected);
    assert(await save.isDisabled());
    assert.equal(await page.locator('video').getAttribute('src'), null);
    report.blocked.push(await status.textContent());
  }
  const zip = '**/' + index.archives.side.file;
  await page.route(zip, route => route.fulfill({status: 404}));
  await blocked('HTTP 404');
  await page.unroute(zip);
  await page.route(zip, route => route.fulfill({body: 'changed archive bytes'}));
  await blocked('failed its SHA-256 check');
  await page.unroute(zip);
  const validation = '**/' + base + 'validation.json';
  await page.route(validation, route => route.fulfill({json: {technical_pass: false}}));
  await blocked('no matching technical pass');
  await page.unroute(validation);
  const {fixture: omittedFixture, ...genericPass} = JSON.parse(await readFile(base + 'validation.json'));
  assert.equal(omittedFixture, 'mpfb-low-arm-contact');
  await page.route(validation, route => route.fulfill({json: genericPass}));
  await blocked('does not identify the low-arm contact fixture');
  await page.unroute(validation);
  const accepted = await readFile(base + 'validation.json', 'utf8');
  await page.route(validation, route => route.fulfill({body: accepted + ' '})); // equivalent JSON, different bytes
  await blocked('validation.json failed its SHA-256 check');
  await page.unroute(validation);
  const frontClip = '**/' + base + 'front.mp4';
  await page.route(frontClip, route => route.fulfill({path: base + 'side.mp4'}));
  await page.locator('#archive-camera').selectOption('front');
  await previewBlocked('front.mp4 failed its SHA-256 check');
  await page.unroute(frontClip);
  await page.getByRole('button', {name: 'Retry recording'}).click();
  await download('front');

  // Start a slow side load, return to front, then deliver the stale request.
  let deliver;
  const finish = new Promise(resolve => { deliver = resolve; });
  const sideClip = '**/' + base + 'side.mp4';
  await page.route(sideClip, async route => { await finish; await route.continue(); });
  const started = page.waitForRequest(sideClip);
  await page.locator('#archive-camera').selectOption('side');
  await started;
  await download('front');
  const received = page.waitForResponse(response => response.url().endsWith('/' + base + 'side.mp4'));
  deliver();
  await (await received).finished();
  await page.unroute(sideClip);
  assert.equal(await page.locator('#archive-camera').inputValue(), 'front');
  await download('front');
  await download('side');

  // Serve a different *valid* GLB on the first request only. A second disk read
  // for hashing would incorrectly validate the archive against the wrong pose.
  const glb = '**/' + base + 'squat-technical.glb';
  const beforeWrongModel = downloads;
  await page.route(glb, route => route.fulfill({path: 'outputs/bodyweight/squat-technical.glb'}), {times: 1});
  await page.reload();
  const wrongModel = 'The contact model differs from the qualified Low Arm export.';
  await page.waitForFunction(message => window.fms?.error === message, wrongModel);
  assert(await save.isHidden());
  assert.equal(await page.locator('video').getAttribute('src'), null);
  assert.equal(downloads, beforeWrongModel);
  report.blocked.push(await page.locator('#status').textContent());
  await page.getByRole('link', {name: 'Open original squat'}).click();
  await page.waitForFunction(() => window.fms?.ready);
  assert.equal(await save.isVisible(), false);
  assert.equal(new URL(page.url()).searchParams.get('fixture'), 'bodyweight');
  assert.deepEqual(report.errors, []);
  report.status = 'PASS';
} finally {
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  await browser?.close();
  server.kill();
  console.log(out + '/report.json');
}
