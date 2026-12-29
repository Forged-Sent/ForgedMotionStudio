// Render only the signed review clock in a new, private output folder.
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {mkdir, readFile, realpath, writeFile} from 'node:fs/promises';
import {basename, dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';

const root = fileURLToPath(new URL('../', import.meta.url));
const folder = await realpath(process.argv[2]);
const variation = basename(folder), run = basename(dirname(folder));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const raw = await readFile(join(folder, 'reel-input.json'));
if (folder !== join(root, 'outputs', 'motion-clips', run, variation) || hash(raw) !== process.argv[3]) {
  throw Error('Unexpected review folder or changed reel clock');
}
const job = JSON.parse(raw);
if (![run, variation, job.review].every(s => /^[a-z0-9][a-z0-9_-]*$/.test(s)) ||
    job.variation !== variation || !/^[a-f0-9]{64}$/.test(job.glb_sha256) ||
    job.times.length < 2 || job.times.length > 4096 || job.times.some((t,i) => t !== i/job.rate_hz)) {
  throw Error('Invalid reel request');
}
process.chdir(folder);
Object.assign(process.env, {TEMP:folder, TMP:folder, TMPDIR:folder, CHROME_LOG_FILE:join(folder,'chrome.log')});
const server = spawn('python', ['-u', 'studio/serve.py', '--port', '0'],
  {cwd:root, windowsHide:true, stdio:['ignore','pipe','ignore']});
let browser;
try {
  const origin = await new Promise((resolve, reject) => {
    let log = '';
    server.stdout.on('data', chunk => {
      log += chunk;
      const match = log.match(/http:\/\/127\.0\.0\.1:\d+/);
      if (match) resolve(match[0]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Studio exited with ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  const page = await browser.newPage({deviceScaleFactor:1});
  const report = {inputs_sha256:hash(raw), chromium:browser.version(), errors:[], captures:{}};
  page.on('pageerror', error => report.errors.push(error.message));
  for (const source of [true, false]) {
    const lane = source ? 'source' : 'mpfb';
    const query = new URLSearchParams({run:job.review, variation, sha256:job.glb_sha256, source:Number(source), capture:1});
    await page.goto(origin + '/studio/motion_clip_view.html?' + query);
    await page.waitForFunction(() => !!window.motionClip || !!window.motionClipError);
    const info = await page.evaluate(() => {
      if (window.motionClipError) throw Error(window.motionClipError);
      const {clip, source, playback, duration, revision, source_sha256, motion_sha256} = window.motionClip;
      return {clip, source, playback, duration, revision, source_sha256, motion_sha256};
    });
    if (info.source !== source || info.playback || info.clip !== (source ? job.clip : variation) ||
        info.source_sha256 !== job.source_sha256 || info.motion_sha256 !== job.motion_sha256 ||
        Math.abs(info.duration - job.times.at(-1)) > 1e-6) throw Error('Wrong reel input or duration');
    for (const pixels of [320, 960]) {
      const group = lane + '-' + pixels;
      await mkdir(group);
      await page.setViewportSize({width:pixels, height:pixels+360});
      await page.waitForFunction(n => document.querySelector('canvas').width === n, pixels);
      const frames = [];
      for (const [i,time] of job.times.entries()) {
        const url = await page.evaluate(t => window.motionClip.frame(t, 'side'), time);
        const bytes = Buffer.from(url.split(',')[1], 'base64');
        if (bytes.length < 3500 || bytes.readUInt32BE(16) !== pixels || bytes.readUInt32BE(20) !== pixels) {
          throw Error('Invalid side capture');
        }
        await writeFile(join(group, String(i).padStart(4,'0') + '.png'), bytes, {flag:'wx'});
        frames.push(hash(bytes));
      }
      report.captures[group] = {info, pixels, frames};
      console.log(group, frames.length, 'frames');
    }
  }
  if (report.errors.length) throw Error('Browser error during reel');
  await writeFile('reel-browser.json', JSON.stringify(report, null, 2)+'\n', {flag:'wx'});
} finally {
  await browser?.close();
  if (server.exitCode === null && server.pid) {
    const ended = once(server,'exit');
    if (server.kill()) await ended;
  }
}
