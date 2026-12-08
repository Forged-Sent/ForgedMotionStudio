// Exercise the local UI without rebuilding or editing the stored proofs.
import assert from 'node:assert/strict';
import {execFileSync, spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {chromium} from 'playwright';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const goblet = 'goblet-squat-experimental';
const bodyweight = 'squat-technical';
const motion = 'motions/synthetic/squat.json';
const models = {
  [goblet]: 'outputs/equipment-library/goblet.glb',
  [bodyweight]: 'outputs/bodyweight/squat-technical.glb',
};
const base = 'output/playwright/studio-authoring';
await mkdir(base, {recursive: true});
const out = await mkdtemp(base + '/run-');
const report = {status: 'FAIL', node: process.version,
  head: execFileSync('git', ['rev-parse', 'HEAD'], {encoding: 'utf8', windowsHide: true}).trim(),
  captures: [], downloads: [], failuresExercised: [], errors: []};
const sourcePaths = new Set(['studio/authoring_smoke.mjs', 'studio/review/index.html']);
const server = spawn('python', ['-u', '-m', 'http.server', '0', '--bind', '127.0.0.1'], {
  windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'],
});
let browser;

async function ready(page, previousSrc) {
  await page.waitForFunction(old => {
    const video = document.querySelector('#preview');
    return video?.readyState >= 2 && video.currentSrc.startsWith('blob:') &&
      video.currentSrc !== old && !document.querySelector('#save').disabled;
  }, previousSrc ?? null);
}

async function capture(page, filename) {
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Overflow at ' + filename);
  await page.screenshot({path: out + '/' + filename, fullPage: true});
  report.captures.push(filename);
}

async function checkPreview(page, path) {
  const video = page.locator('#preview');
  const sample = await video.evaluate(async player => {
    const bytes = await (await fetch(player.currentSrc)).arrayBuffer();
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    return {sha256: Array.from(hash, n => n.toString(16).padStart(2, '0')).join(''),
      width: player.videoWidth, height: player.videoHeight, seconds: player.duration};
  });
  assert.equal(sample.sha256, digest(await readFile(path)), 'Displayed video differs from ' + path);
  assert(sample.width > 0 && sample.height > 0 && sample.seconds >= 3, 'Expected a decoded repetition');
  return sample;
}

async function save(page, id, camera, playbackRate, previewPath) {
  const sample = await checkPreview(page, previewPath);
  assert.equal(await page.locator('#preview').evaluate(video => video.playbackRate), playbackRate);
  const downloadEvent = page.waitForEvent('download');
  await page.getByRole('button', {name: 'Save review manifest'}).press('Enter');
  const download = await downloadEvent;
  const filename = id + '-' + camera + '.json';
  await download.saveAs(out + '/' + filename);
  const manifest = JSON.parse(await readFile(out + '/' + filename, 'utf8'));
  assert.equal(manifest.schema, 'fms-review-setup/1');
  const {revision, ...contents} = manifest;
  assert.equal(revision, digest(JSON.stringify(contents)));
  assert.equal(manifest.internalOnly, true);
  assert.equal(manifest.publicReady, false);
  assert.equal(manifest.presentation.camera, camera);
  assert.equal(manifest.presentation.playbackRate, playbackRate);
  assert.equal(manifest.presentation.previewPath, previewPath);
  assert.equal(manifest.presentation.previewSha256, sample.sha256);
  assert.equal(manifest.identity.proofId, id);
  const expectedRef = id === goblet
    ? ['grip only', 'vertical-dumbbell-shaft'] : ['related variation', 'air-squat'];
  assert.deepEqual([manifest.identity.reference.kind, manifest.identity.reference.id], expectedRef);

  const packet = manifest.evidence;
  assert.equal(packet.schema, 'fms-local-review/1');
  assert.equal(packet.internalOnly, true);
  assert.equal(packet.publicReady, false);
  assert.equal(packet.variationId, id);
  assert.deepEqual(packet.affectedFiles, []);
  assert.match(packet.statuses.technical, /^PASS/);
  assert.equal(packet.statuses.human, 'Unapproved');
  assert.equal(packet.statuses.movement, 'Unapproved');
  assert.equal(packet.rightsStatus, 'Unreviewed for public use');
  assert.equal(packet.source.path, motion);
  assert.equal(packet.modelPath, models[id]);
  const files = [packet.source, ...packet.outputs, ...manifest.files];
  assert(files.some(file => file.path === manifest.identity.reference.path));
  for (const license of ['MIT', 'CC0-1.0', 'GPL-3.0-or-later']) {
    assert(manifest.licenses.some(entry => entry.license === license));
  }
  for (const entry of manifest.licenses) {
    assert(entry.component && entry.license && files.some(file => file.path === entry.notice));
  }
  for (const file of files) {
    const hash = digest(await readFile(file.path));
    assert.equal(file.state, 'matched', file.path);
    assert.equal(file.expectedSha256, hash, file.path);
    assert.equal(file.sha256, hash, file.path);
  }
  assert(files.some(file => file.path === previewPath && file.sha256 === sample.sha256));
  assert(files.some(file => file.path === packet.modelPath));
  assert(files.some(file => file.path === packet.reportPath));
  report.downloads.push({filename, suggestedFilename: download.suggestedFilename(), verifiedFiles: files.length,
    revision, camera, playbackRate, previewPath, ...sample});
  return manifest;
}

async function blocked(page, path) {
  await page.locator('#retry').waitFor({state: 'visible'});
  await page.waitForFunction(file => document.querySelector('#issues')?.textContent.includes(file), path);
  assert(await page.locator('#save').isDisabled());
  assert(!(await page.locator('#preview').evaluate(video => video.getAttribute('src'))), 'Stale video still attached');
  assert((await page.locator('#feedback').textContent()).trim().length > 0);
  assert.doesNotMatch(await page.locator('#gate').innerText(), /Visual review · Partial/i,
    'A failed check must clear the visual verdict for the previous model');
}

try {
  const port = await new Promise((resolve, reject) => {
    server.stdout.on('data', bytes => {
      const match = String(bytes).match(/port (\d+)/);
      if (match) resolve(match[1]);
    });
    server.once('error', reject);
    server.once('exit', code => reject(Error('Local server exited ' + code)));
  });
  const origin = 'http://127.0.0.1:' + port;
  const evidence = origin + '/studio/review/';
  browser = await chromium.launch({channel: 'chromium'});
  report.browser = browser.version();
  report.playwright = JSON.parse(await readFile('node_modules/playwright/package.json', 'utf8')).version;
  function observe(page, missingPath) {
    page.on('pageerror', error => report.errors.push(error.message));
    page.on('console', message => {
      if (message.type() !== 'error') return;
      if (missingPath && message.location().url === origin + '/' + missingPath && /404/.test(message.text())) return;
      report.errors.push(message.text() + ' ' + message.location().url);
    });
    page.on('request', request => {
      const url = new URL(request.url());
      if (!/^https?:$/.test(url.protocol)) return;
      if (url.origin !== origin) report.errors.push('Unexpected origin ' + url.origin);
      else if (url.pathname.startsWith('/studio/review/') && /\.(js|json|html|css)$/.test(url.pathname)) {
        sourcePaths.add(decodeURIComponent(url.pathname.slice(1)));
      }
    });
  }
  const desktop = await browser.newPage({viewport: {width: 1280, height: 900}});
  observe(desktop);
  await desktop.goto(evidence + '?item=' + goblet);
  await desktop.getByRole('link', {name: 'Set up review'}).press('Enter');
  await ready(desktop);
  assert.equal(await desktop.locator('#variation').inputValue(), goblet);
  assert.equal(await desktop.locator('#camera').inputValue(), 'front');
  for (const name of ['Equipment', 'Muscle highlights']) {
    const fixed = desktop.getByLabel(name, {exact: true});
    assert(await fixed.isDisabled(), name + ' must stay fixed in a recording');
    const description = await fixed.getAttribute('aria-describedby');
    assert(description && await desktop.locator('#' + description).isVisible(), name + ' needs a visible explanation');
  }
  await checkPreview(desktop, 'outputs/equipment-library/quick-front.mp4');
  const front = await desktop.locator('#preview').evaluate(video => video.currentSrc);
  await desktop.locator('#camera').selectOption('side');
  await ready(desktop, front);
  await desktop.locator('#speed').selectOption('0.5');
  await desktop.locator('#preview').press('Space');
  await desktop.waitForFunction(() => document.querySelector('#preview').currentTime > 1);
  await desktop.locator('#preview').press('Space');
  assert(await desktop.locator('#preview').evaluate(video => video.paused));
  await capture(desktop, 'desktop.png');
  const saved = await save(desktop, goblet, 'side', 0.5, 'outputs/equipment-library/quick-side.mp4');
  await desktop.goto(origin + '/' + saved.reopen);
  await ready(desktop);
  assert.equal(await desktop.locator('#variation').inputValue(), goblet);
  assert.equal(await desktop.locator('#camera').inputValue(), 'side');
  assert.equal(await desktop.locator('#speed').inputValue(), '0.5');
  await checkPreview(desktop, saved.presentation.previewPath);

  // After the preview is visible, simulate an output changing before save.
  const stalePath = models[goblet];
  const staleURL = origin + '/' + stalePath;
  let staleRequests = 0;
  let staleDownloads = 0;
  desktop.on('download', () => staleDownloads++);
  await desktop.route(staleURL, route => {
    staleRequests++;
    return route.fulfill({status: 200, body: 'changed output'});
  });
  await desktop.locator('#save').click();
  await blocked(desktop, stalePath);
  assert(staleRequests > 0, 'Save did not reread the stored model');
  assert.equal(staleDownloads, 0);
  report.failuresExercised.push({state: 'changed after preview', path: stalePath, downloads: staleDownloads});
  await capture(desktop, 'changed-at-save.png');
  await desktop.unroute(staleURL);
  await desktop.locator('#retry').click();
  await ready(desktop);
  await checkPreview(desktop, 'outputs/equipment-library/quick-side.mp4');
  await desktop.close();

  const mobile = await browser.newPage({viewport: {width: 320, height: 800}, isMobile: true, hasTouch: true});
  const missingPath = models[bodyweight];
  observe(mobile, missingPath);
  await mobile.goto(evidence + 'setup.html?item=' + goblet);
  await ready(mobile);
  const previousProof = await mobile.locator('#preview').evaluate(video => video.currentSrc);
  await mobile.locator('#variation').selectOption(bodyweight);
  await ready(mobile, previousProof);
  await mobile.locator('#camera').selectOption('front');
  await mobile.locator('#speed').selectOption('1');
  await ready(mobile);
  await save(mobile, bodyweight, 'front', 1, 'outputs/bodyweight/front.mp4');
  await ready(mobile);
  await mobile.locator('#preview').evaluate(video => video.play());
  await mobile.waitForFunction(() => document.querySelector('#preview').currentTime >= 1.45);
  await mobile.locator('#preview').evaluate(video => video.pause());
  await capture(mobile, 'mobile-320.png');
  const missingURL = origin + '/' + missingPath;
  await mobile.route(missingURL, route => route.fulfill({status: 404, body: ''}));
  let missingDownloads = 0;
  mobile.on('download', () => missingDownloads++);
  await mobile.goto(evidence + 'setup.html?item=' + bodyweight);
  await blocked(mobile, missingPath);
  await capture(mobile, 'missing-320.png');
  assert.equal(missingDownloads, 0);
  report.failuresExercised.push({state: 'missing at entry', path: missingPath, downloads: missingDownloads});
  await mobile.unroute(missingURL);
  await mobile.locator('#retry').click();
  await ready(mobile);
  const restored = await mobile.locator('#preview').evaluate(video => video.currentSrc);
  await mobile.locator('#camera').selectOption('side');
  await ready(mobile, restored);
  await save(mobile, bodyweight, 'side', 1, 'outputs/bodyweight/side.mp4');
  await mobile.close();
  assert.deepEqual(report.errors, []);
  report.sourceSHA256 = {};
  for (const path of [...sourcePaths].sort()) report.sourceSHA256[path] = digest(await readFile(path));
  report.status = 'PASS';
} catch (error) {
  report.error = String(error.stack ?? error);
  throw error;
} finally {
  await browser?.close();
  server.kill();
  await writeFile(out + '/smoke.json', JSON.stringify(report, null, 2) + '\n');
  console.log(report.status + ' · ' + out);
}
