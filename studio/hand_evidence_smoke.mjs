// Exercise the held viewer against real file changes in a disposable local site.
import assert from 'node:assert/strict';
import {execFileSync, spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {copyFile, cp, mkdir, mkdtemp, readFile, unlink, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {chromium} from 'playwright';

const baseline = process.argv.slice(2).includes('--baseline');
const revision = 'd7491df806af20fec0318416e86efc46b33abf6e';
const fixtures = [
  ['dec9-axilla-final', 'held-readback.json', 'geometry.json'],
  ['cycle8-collar', 'collar-readback.json', 'collar.json'],
];
const consumers = ['blender-parity.json', 'capture/browser.json', 'held.glb.gltf.json',
  'bind.glb.gltf.json', 'source-bind.glb.gltf.json'];
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const root = 'work/held-evidence-smoke';
await mkdir(root, {recursive:true});
const output = await mkdtemp(path.join(root, baseline ? 'before-' : 'after-'));
const site = path.join(output, 'site');
const report = {status:'FAIL', baseline, baselineRevision:revision, sourceSha256:{}, controls:[], errors:[]};
console.log(output);
await mkdir(path.join(site, 'studio'), {recursive:true});
const viewerPath = 'studio/hand-capabilities.html';
const html = baseline ? execFileSync('git', ['show', revision + ':' + viewerPath]) : await readFile(viewerPath);
await writeFile(path.join(site, viewerPath), html);
report.sourceSha256[viewerPath] = hash(html);
if (!baseline) {
  const module = 'studio/hand_review_evidence.mjs';
  await copyFile(module, path.join(site, module));
  report.sourceSha256[module] = hash(await readFile(module));
}
await cp('node_modules/three', path.join(site, 'node_modules/three'), {recursive:true});
function folder(run) { return path.join('outputs/hand-capabilities', run); }
async function copyInputs(run, names) {
  for (const name of new Set(names)) {
    const source = path.join(folder(run), name);
    const target = path.join(site, source);
    await mkdir(path.dirname(target), {recursive:true});
    await copyFile(source, target);
  }
}
for (const [run, receipt, geometry] of fixtures) {
  await copyInputs(run, ['manifest.json','validation.json','visual-review.json','held.glb','bind.glb',
    receipt, geometry, ...consumers,'parity-samples.json','source-bind.glb']);
  const samples = JSON.parse(await readFile(path.join(folder(run), 'parity-samples.json')));
  await copyInputs(run, samples.cases.flatMap(row => row.samples.flatMap(sample =>
    [sample.surface, sample.equipment_surface])));
}
const server = spawn('python', ['-u','-m','http.server','0','--bind','127.0.0.1','--directory',site],
  {stdio:['ignore','pipe','ignore'], windowsHide:true});
let browser;
try {
  const port = await new Promise((resolve, reject) => {
    server.stdout.on('data', chunk => {
      const match = String(chunk).match(/port (\d+)/);
      if (match) resolve(match[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Local server exited ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  report.chromium = browser.version();
  const page = await browser.newPage({viewport:{width:320,height:840}});
  page.on('pageerror', e => report.errors.push(e.message));
  async function inspect(run, id='control') {
    await page.goto('http://127.0.0.1:' + port + '/studio/hand-capabilities.html?run=' + run + '&case=' + id);
    await page.waitForFunction(() => window.handCapabilities?.ready || window.handCapabilities?.error);
    return statuses();
  }
  async function statuses() {
    assert.equal(await page.evaluate(() => window.handCapabilities.error), null);
    const rows = await page.locator('#statuses').evaluate(el => Object.fromEntries(
      [...el.querySelectorAll('dt')].map(term => [term.textContent, term.nextElementSibling.textContent])));
    assert.match(rows['Human approval'], /^Pending/);
    assert.equal(rows['Bilateral progression'], 'BLOCKED');
    return rows;
  }
  for (const [run, receipt, geometry] of fixtures) {
    assert.equal((await inspect(run)).Technical, 'PASS');
    const files = [geometry, ...consumers, 'parity-samples.json'];
    if (!baseline) files.push(receipt, 'source-bind.glb', 'control-0-surface.f32');
    for (const name of files) {
      const target = path.join(site, folder(run), name);
      const original = await readFile(target);
      for (const mode of ['deleted','substituted']) {
        const row = {run, name, mode, originalSha256:hash(original)};
        if (mode === 'deleted') await unlink(target);
        else {
          const replacement = await readFile(path.join(site, folder(run), 'manifest.json'));
          row.substituteSha256 = hash(replacement);
          assert.notEqual(row.originalSha256, row.substituteSha256);
          await writeFile(target, replacement);
        }
        try {
          const verdict = await inspect(run);
          row.technical = verdict.Technical;
          row.visual = verdict['Engineering visual'];
          if (name === geometry && mode === 'deleted') {
            const image = path.join(output, run + '-missing-geometry.png');
            await page.screenshot({path:image, fullPage:true});
            row.imageSha256 = hash(await readFile(image));
          }
          if (baseline) assert.equal(row.technical, 'PASS');
          else {
            assert.ok(row.technical.startsWith('NOT VERIFIED') && row.technical.includes(name), row.technical);
            assert.ok(!row.visual.includes('PASS'), row.visual);
          }
        } finally {
          await writeFile(target, original);
        }
        assert.equal(hash(await readFile(target)), row.originalSha256);
        // Restore into the same running viewer via the ordinary case-selection path.
        await page.evaluate(() => window.handCapabilities.select('control'));
        row.restored = (await statuses()).Technical;
        assert.equal(row.restored, 'PASS');
        report.controls.push(row);
      }
    }
    console.log(run + ' complete');
  }
  assert.deepEqual(report.errors, []);
  report.status = baseline ? 'FALSE PASS REPRODUCED' : 'PASS';
} catch (e) {
  report.errors.push(e.stack);
  process.exitCode = 1;
} finally {
  await browser?.close();
  server.kill();
  await writeFile(path.join(output, 'report.json'), JSON.stringify(report,null,2));
  console.log(report.status, report.controls.length, report.errors);
}
