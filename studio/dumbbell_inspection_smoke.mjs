// Run with --expect-source in a dependency-prepared checkout with no outputs.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir, mkdtemp, readFile, readdir, stat, writeFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {chromium} from 'playwright';

const fromSource = process.argv.includes('--expect-source');
if (fromSource) {
  const outputs = await readdir('outputs').catch(error => {if (error.code === 'ENOENT') return []; throw error;});
  assert.deepEqual(outputs, [], 'The source proof must start with zero outputs');
}
const sha = data => createHash('sha256').update(data).digest('hex');
const pins = JSON.parse(await readFile('studio/review/reviewed-files.json', 'utf8'));
const expected = pins['outputs/equipment-library/dumbbell.glb'];
const parent = 'work/dumbbell-inspection-smoke';
await mkdir(parent, {recursive: true});
const out = await mkdtemp(parent + '/run-');
const report = {status: 'FAIL', fromSource, builds: [], errors: [], captures: []};
const server = spawn('python', ['-u', 'studio/serve.py', '--port', '0'], {
  windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'],
});
let stderr = '';
server.stderr.on('data', bytes => {stderr = (stderr + bytes).slice(-4096);});
let browser;
try {
  const origin = await new Promise((resolve, reject) => {
    server.stdout.on('data', chunk => {
      const match = String(chunk).match(/http:\/\/127\.0\.0\.1:\d+/);
      if (match) resolve(match[0]);
    });
    server.once('error', reject);
    server.once('exit', code => reject(Error('Local server exited ' + code + ' ' + stderr)));
  });
  browser = await chromium.launch({channel: 'chromium'});
  report.browser = browser.version();
  const page = await browser.newPage({viewport: {width: 960, height: 900}});
  const glbs = [];
  page.on('pageerror', error => report.errors.push(error.message));
  page.on('request', request => {
    if (request.method() === 'GET' && request.url().endsWith('.glb')) glbs.push(new URL(request.url()).pathname);
  });
  async function buildFromLibrary() {
    await page.goto(origin);
    await page.waitForURL('**/studio/review/');
    await page.locator('#choices a').first().waitFor({state: 'attached'});
    const picker = page.locator('#picker');
    if (await picker.isVisible()) await picker.selectOption('dumbbell');
    else await page.getByRole('link', {name: 'Dumbbell', exact: true}).click();
    const published = 'outputs/equipment-inspection/dumbbell/';
    const previous = await readdir(published).catch(error => {if (error.code === 'ENOENT') return []; throw error;});
    const result = page.waitForResponse(r => r.url() === origin + '/api/equipment/dumbbell', {timeout: 240000});
    const started = performance.now();
    await page.getByRole('button', {name: 'Prepare and inspect dumbbell'}).click();
    const reply = await result;
    assert.equal(reply.status(), 200);
    await page.waitForFunction(() => window.equipment?.mode === 'inspect' && window.equipment.ready);
    const query = new URL(page.url()).searchParams;
    const id = query.get('inspection');
    const receipt = {id, manifest_sha256: query.get('manifest'),
      model_sha256: sha(await readFile(published + id + '/dumbbell.glb')), cached: previous.includes(id),
      model_modified_ms: (await stat(published + id + '/dumbbell.glb')).mtimeMs};
    assert.equal(receipt.model_sha256, expected);
    report.builds.push({...receipt, elapsed_s: (performance.now()-started)/1000});
    return receipt;
  }
  const cold = await buildFromLibrary();
  if (fromSource) assert.equal(cold.cached, false);
  const directory = 'outputs/equipment-inspection/dumbbell/' + cold.id + '/';
  const manifestBytes = await readFile(directory + 'manifest.json');
  assert.equal(sha(manifestBytes), cold.manifest_sha256);
  const manifest = JSON.parse(manifestBytes);
  assert.equal(manifest.public_ready, false);
  assert.equal(manifest.equipment.id, 'dumbbell');
  report.geometry = manifest.geometry;
  report.gltf = manifest.gltf;
  const download = page.waitForEvent('download');
  await page.getByRole('link', {name: 'Download verified GLB'}).click();
  const downloaded = await download;
  assert.equal(sha(await readFile(await downloaded.path())), expected);
  for (const [label, file] of [['Read license', 'LICENSE'], ['Full provenance', directory+'manifest.json']]) {
    const bytes = await page.getByRole('link', {name: new RegExp(label)}).evaluate(
      async link => Array.from(new Uint8Array(await (await fetch(link.href)).arrayBuffer())));
    assert.equal(sha(Buffer.from(bytes)), sha(await readFile(file)));
  }
  assert.match(await page.locator('#dimensions').innerText(), /251\.0 mm/);
  assert.equal(await page.locator('#contact-list li').count(), 2);
  assert(await page.locator('#demo').isHidden());
  assert(await page.locator('#guidance').isHidden());
  assert.equal(await page.evaluate(() => window.equipment.state().grip), null);
  await page.locator('#contacts').uncheck();
  report.resources = await page.evaluate(() => window.equipment.resources());
  assert.equal(report.resources.triangles, manifest.gltf.triangles);
  assert.equal(report.resources.loads, 1);
  assert.equal(report.resources.activeMixers, 0);
  await page.getByRole('button', {name: 'Front', exact: true}).click();
  const front = await page.evaluate(() => window.equipment.state().camera);
  await page.getByRole('button', {name: 'Side', exact: true}).click();
  assert.notDeepEqual(await page.evaluate(() => window.equipment.state().camera), front);
  await page.locator('#finish').selectOption('steel');
  await page.locator('#size').fill('110');
  assert.equal(await page.evaluate(() => window.equipment.state().scale), 1.1);
  await page.locator('#size').fill('100');
  await page.locator('#finish').selectOption('original');
  await page.locator('#contacts').check();
  async function capture(width) {
    await page.setViewportSize({width, height: 900});
    await page.getByRole('button', {name:'Three-quarter'}).click();
    assert(await page.locator('#gallery-back').isHidden());
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const name = 'inspection-' + width + '.png';
    await page.screenshot({path: out + '/' + name});
    report.captures.push(name);
  }
  await capture(960);
  await capture(320);
  const direct = page.url();
  const warm = await buildFromLibrary();
  assert.equal(warm.cached, true);
  assert.equal(warm.id, cold.id);
  assert.equal(warm.manifest_sha256, cold.manifest_sha256);
  assert.equal(warm.model_modified_ms, cold.model_modified_ms);
  assert(glbs.every(url => url === '/' + directory + 'dumbbell.glb'));
  assert.equal(glbs.length, 2);
  const corrupt = Buffer.from(await readFile(directory + 'dumbbell.glb'));
  corrupt[corrupt.length-1] ^= 1;
  await page.route('**/equipment-inspection/**/dumbbell.glb', route => route.fulfill({body: corrupt}));
  assert.equal(page.url(), direct);
  await page.reload();
  await page.waitForFunction(() => window.equipment?.error?.includes('fingerprint mismatch'));
  assert(await page.locator('#inspection').isHidden());
  assert.equal(await page.evaluate(() => window.equipment.resources().loads), 0);
  report.corruptModel = await page.locator('#status').innerText();
  await page.unroute('**/equipment-inspection/**/dumbbell.glb');
  await page.reload();
  await page.waitForFunction(() => window.equipment?.ready && window.equipment.mode === 'inspect');
  report.disposed = await page.evaluate(() => {window.equipment.dispose(); return window.equipment.resources();});
  for (const key of ['activeMixers','geometries','textures','programs']) assert.equal(report.disposed[key], 0);
  assert.deepEqual(report.errors, []);
  report.status = 'PASS';
} catch (error) {
  report.errors.push(error.stack);
  throw error;
} finally {
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  await browser?.close();
  server.kill();
  console.log(out + '/report.json');
}
