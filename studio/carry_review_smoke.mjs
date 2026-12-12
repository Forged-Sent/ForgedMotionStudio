// Exercise the same authoring page a local reviewer opens on a phone.
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import {beginCapture, finishCapture} from './capture_evidence.mjs';

const [mode, target, out] = process.argv.slice(2);
if (!['--generate','--existing'].includes(mode) || !target || !out) {
  throw Error('Usage: node studio/carry_review_smoke.mjs --generate 2 <evidence dir> or --existing <run> <evidence dir>');
}
await beginCapture(out);
const report = {status:'NOT VERIFIED'};
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const server = spawn('python', ['-u','studio/serve.py','--port','0'], {
  windowsHide:true, stdio:['ignore','pipe','ignore'],
});
let browser;
const errors = [];
try {
  const port = await new Promise((resolve,reject) => {
    server.stdout.on('data', data => {
      const match = String(data).match(/127\.0\.0\.1:(\d+)/);
      if (match) resolve(match[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Studio exited ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  const page = await browser.newPage({viewport:{width:320,height:850},acceptDownloads:true});
  page.on('pageerror', error => errors.push(error.message));
  const url = 'http://127.0.0.1:' + port + '/studio/animation_authoring.html';
  await page.goto(url + (mode === '--existing' ? '?run=' + target : ''));
  if (mode === '--generate') {
    await page.locator('#variation').selectOption('farmers-carry-two-dumbbells');
    await page.locator('#duration').selectOption(target);
    await page.getByRole('button',{name:'Generate review'}).click();
  }
  async function ready() {
    await page.waitForFunction(() => window.animationReview ||
      document.querySelector('#status').textContent.includes('NOT VERIFIED'), undefined, {timeout:480000});
    if (!(await page.locator('#status').innerText()).includes('Engineering BLOCKED')) {
      throw Error('Expected an honest BLOCKED review. ' + await page.locator('#status').innerText());
    }
    if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) throw Error('Review overflow at 320px');
  }
  async function frame(view, index) {
    await page.locator('#view').selectOption(view);
    await page.locator('#frames').evaluate((input, value) => {
      input.value = value;
      input.dispatchEvent(new Event('input',{bubbles:true}));
    }, index);
    return page.waitForFunction(({view,index}) => {
      const video = document.querySelector('video'), state = window.animationReview.snapshot();
      const time = index/25;
      if (state.pose && state.camera === view && video.readyState >= 2 && !video.seeking &&
          Math.abs(state.videoTime-time) < .01 && Math.abs(state.pose.time-time) < .00001) return state;
    }, {view,index}).then(result => result.jsonValue());
  }
  await ready();
  const run = new URL(page.url()).searchParams.get('run');
  const states = [await frame('side',0), await frame('side',18), await frame('front',35)];
  if (states.at(-1).pose.root[2] - states[0].pose.root[2] < .7) throw Error('The reviewed athlete did not travel');
  await page.screenshot({path:out + '/generated-320.png', fullPage:true});
  const downloading = page.waitForEvent('download');
  await page.locator('#archive').click();
  const download = await downloading;
  const zip = out + '/' + download.suggestedFilename();
  await download.saveAs(zip);
  const bytes = await readFile(zip);
  const archiveHash = hash(bytes);
  if (archiveHash !== states[0].archiveSha256) throw Error('Downloaded ZIP differs from the reviewed one');
  await page.goto(url);
  await page.locator('#review-file').setInputFiles(zip);
  await page.locator('details summary').click();
  await page.locator('#review-sha').fill('a'.repeat(64));
  await page.getByRole('button',{name:'Open package'}).click();
  await page.getByRole('status').filter({hasText:'NOT VERIFIED'}).waitFor();
  if (await page.locator('#result').isVisible()) throw Error('The wrong ZIP hash exposed a review');
  await page.locator('#review-sha').fill(archiveHash);
  await page.getByRole('button',{name:'Open package'}).click();
  await ready();
  const reopened = await frame('front',35);
  if (reopened.archiveSha256 !== archiveHash || reopened.pose.root.some((value,index) =>
      Math.abs(value - states.at(-1).pose.root[index]) > 1e-6)) throw Error('The portable ZIP reopened a different pose');
  await page.screenshot({path:out + '/reopened-320.png', fullPage:true});
  if (errors.length) throw Error(errors.join('\n'));
  Object.assign(report, {status:'PASS', run, chromium:browser.version(),
    width:320, duration_s:await page.locator('video').evaluate(v=>v.duration), archive_sha256:archiveHash,
    rejected_bad_hash:true, review:reopened.engineering, states, reopened});
} catch (error) {
  report.failure = error.message;
  throw error;
} finally {
  await finishCapture(out, report, browser, server);
}
console.log('PASS · scrubbed, downloaded, rejected bad hash and reopened ' + report.run);
