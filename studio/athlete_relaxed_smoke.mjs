// Verify the actual local athlete selector and failures on reviewed evidence.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { uniqueCapture, finishCapture } from './capture_evidence.mjs';
import { join } from 'node:path';
import { chromium } from 'playwright';

const lane = 'outputs/realistic-athlete/wrist-relaxed-cycle006/';
const receipt = JSON.parse(await readFile(lane + 'review.json'));
const reviewRoute = '/studio/?fixture=athlete-appearance';
const output = await uniqueCapture('output/playwright/studio-review', 'relaxed-hands');
const server = spawn('python', ['-u', 'studio/serve.py', '--port', '0'],
  {stdio:['ignore', 'pipe', 'ignore'], windowsHide:true});
const evidence = [];
const errors = [];
const report = {status:'NOT VERIFIED', route:reviewRoute, evidence, errors};
let browser;

try {
  const origin = await new Promise((resolve, reject) => {
    server.stdout.on('data', chunk => {
      const value = String(chunk).match(/http:\/\/127\.0\.0\.1:\d+/);
      if (value) resolve(value[0]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error(`Local server exited ${code}`)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  const page = await browser.newPage({viewport:{width:320, height:960}});
  page.on('pageerror', error => errors.push(error.message));
  const status = page.locator('#status');
  const button = page.getByRole('button', {name:'Relaxed hands', exact:true});
  const saved = page.getByRole('button', {name:'Athlete skin', exact:true});
  const waitStatus = prefix => page.waitForFunction(text => document.querySelector('#status').textContent.startsWith(text), prefix);
  const ready = async () => {
    await waitStatus('Relaxed hands · Sampled geometry PASS');
    assert.equal(await page.evaluate(() => fms.modelSha256), receipt.model.sha256);
    assert.equal(await button.getAttribute('aria-pressed'), 'true');
    assert.match(await status.textContent(), /Human review pending/);
  };

  await page.goto(origin + reviewRoute + '&appearance=skin');
  await waitStatus('Athlete skin ·');
  await page.getByRole('button', {name:'Pause', exact:true}).click();
  const side = page.getByRole('button', {name:'Side', exact:true});
  await side.click();
  await page.evaluate(() => fms.seek(1.288888931274414));
  const before = await page.evaluate(() => fms.positions());
  await button.click();
  await ready();
  const after = await page.evaluate(() => ({positions:fms.positions(), seconds:fms.trackTimes()[0]}));
  for (const joint of ['wristL','wristR','finger1-3R']) {
    assert.ok(before[joint]?.length === 3 && after.positions[joint]?.length === 3, `Missing ${joint}`);
  }
  assert.deepEqual(after.positions.wristL, before.wristL);
  assert.deepEqual(after.positions.wristR, before.wristR);
  assert.notDeepEqual(after.positions['finger1-3R'], before['finger1-3R']);
  assert.equal(after.seconds, 1.288888931274414);
  assert.equal(await side.getAttribute('aria-pressed'), 'true');
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 320);
  const pending = page.waitForEvent('download');
  await page.getByRole('link', {name:'Download displayed GLB'}).click();
  const download = await pending;
  const hash = createHash('sha256').update(await readFile(await download.path())).digest('hex');
  assert.equal(hash, receipt.model.sha256);
  assert.equal(download.suggestedFilename(), 'relaxed.glb');
  await page.screenshot({path:join(output, 'comparison-320.png'), fullPage:true});

  const cases = [
    [lane + 'review.json', 'changed'], [lane + 'geometry.json', 'changed'],
    [lane + 'relaxed.glb', 'changed'], [lane + 'licenses/MPFB-ASSETS-CC0.md', 'missing'],
    [lane + 'consumer-readback.json', 'missing'], [lane + 'build.json', 'changed'],
    [receipt.references.find(row => row.path.endsWith('/elbow-blend.glb')).path, 'missing'],
    [receipt.references.find(row => row.path.endsWith('/squat-counterbalance.json')).path, 'changed'],
  ];
  for (const [path, fault] of cases) {
    const url = origin + '/' + path;
    await page.route(url, async route => {
      if (fault === 'missing') return route.fulfill({status:404, body:'Removed for test'});
      const response = await route.fetch();
      const bytes = Buffer.from(await response.body());
      bytes[0] ^= 1;
      return route.fulfill({response, body:bytes});
    });
    // Re-select the already displayed derivative to exercise stale evidence.
    await button.click();
    await waitStatus('Relaxed hands · NOT VERIFIED.');
    assert.equal(await page.getByRole('link', {name:'Download displayed GLB'}).isVisible(), false);
    evidence.push({path, fault, message:await status.textContent()});
    await saved.click();
    await waitStatus('Athlete skin ·');
    await page.unroute(url);
    await button.click();
    await ready();
  }

  await page.goto(origin + reviewRoute + '&appearance=relaxed');
  await ready();
  assert.equal(errors.length, 0, errors.join('\n'));
  Object.assign(report, {status:'PASS', chromium:browser.version(), model_sha256:hash, width:320, pose_s:after.seconds});
} catch (error) {
  report.failure = error.message;
  throw error;
} finally {
  await finishCapture(output, report, browser, server, 'report.json');
}
console.log(`PASS ${evidence.length} evidence faults and exact recovery at 320 px`, output);
