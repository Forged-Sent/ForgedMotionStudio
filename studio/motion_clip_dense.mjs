// Stream the actual diagnostic viewer's CPU skin in small blocks. The regular
// capture still owns rendered parity, video and approval-independent ZIP checks.
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {mkdir, open, readFile, realpath, writeFile} from 'node:fs/promises';
import {basename, dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';

const root = fileURLToPath(new URL('../', import.meta.url));
const folder = await realpath(process.argv[2]);
const variation = basename(folder), run = basename(dirname(folder));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const raw = await readFile(join(folder, 'dense-input.json'));
if (folder !== join(root, 'outputs', 'motion-clips', run, variation) || hash(raw) !== process.argv[3]) {
  throw Error('Unexpected dense readback folder or job');
}
const job = JSON.parse(raw);
if (![run, variation, job.review].every(s => /^[a-z0-9][a-z0-9_-]*$/.test(s)) ||
    job.variation !== variation || !/^[a-f0-9]{64}$/.test(job.sha256)) throw Error('Wrong diagnostic identity');

// Flank derivatives have no source assessment. The ordinary diagnostic
// still requires both lanes, including when a source receipt is missing.
const knee = job.schema === 'fms-knee-parity/1';
const wrist = job.schema === 'fms-wrist-parity/1';
const ankle = knee || job.schema === 'fms-ankle-parity/1';
const leg = ankle || job.schema === 'fms-leg-parity/1';
const study = wrist || leg || job.schema === 'fms-flank-parity/1';
if (study) {
  const data = await readFile(join(dirname(dirname(folder)), job.review, variation, 'study.json'));
  const record = JSON.parse(data);
  const schema = job.schema.replace('-parity/', '-study/');
  if ('source' in job || 'playback' in job || hash(data) !== job.study_sha256 ||
      record.schema !== schema || record.variation !== variation ||
      (wrist && (!['jumping-jack', 'push-up', 'walk-control'].includes(variation) ||
        record.wrist_fit_sha256 !== '53f5e21f3e03ea2709da414e9ac6405b96b5beddb916a6f7618ada055f5e073b' ||
        record.wrist_fit_sha256 !== job.wrist_fit_sha256 || record.contacts !== 'unqualified' ||
        record.rig_joints !== 163 || record.held_out !== (variation === 'walk-control') ||
        !/^[a-f0-9]{64}$/.test(record.parent_sha256) || record.parent_sha256 !== job.parent_sha256)) ||
      (knee && (record.knee_mode !== 'directional' ||
        record.knee_fit_sha256 !== '68fcd09918cc0f93474c05b1691ab0d04f9cb6374e679fc79177a896c6a63f16' ||
        record.knee_fit_sha256 !== job.knee_fit_sha256)) ||
      (ankle && (record.ankle_mode !== 'directional' || record.ankle_rows !== 0 ||
        record.ankle_fit_sha256 !== '4437e3059708d8201860c68162edd3bd8610a68a970fe64cfa95069baddff719' ||
        record.ankle_fit_sha256 !== job.ankle_fit_sha256)) ||
      (leg && (record.contacts !== 'unqualified' || record.rig_joints !== 163 ||
        !/^[a-f0-9]{64}$/.test(record.leg_fit_sha256) || record.leg_fit_sha256 !== job.leg_fit_sha256)) ||
      record.glb_sha256 !== job.sha256 || record.engineering !== 'BLOCKED' ||
      record.public_ready !== false || record.movement_approved !== false ||
      record.eligible_for_assessment !== false) throw Error(wrist ? 'Wrong wrist study' :
        leg ? 'Wrong leg study' : 'Wrong flank study');
}

const capture = join(folder, 'capture');
await mkdir(capture);
process.chdir(capture);
Object.assign(process.env, {TEMP:capture, TMP:capture, TMPDIR:capture, CHROME_LOG_FILE:join(capture, 'chrome.log')});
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
    server.on('exit', code => reject(Error('Local Studio exited with ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  const report = {chromium:browser.version(), inputs_sha256:hash(raw), screenshots:[], errors:[]};
  const page = await browser.newPage({deviceScaleFactor:1});
  page.on('pageerror', error => report.errors.push(error.message));
  if (study) report.study_sha256 = job.study_sha256;
  const lanes = study ? ['mpfb'] : job.playback ? ['playback'] : ['source', 'mpfb'];
  for (const lane of lanes) {
    const plan = job[lane], source = lane === 'source';
    const query = new URLSearchParams({run:job.review, variation, sha256:job.sha256, capture:1, source:Number(source)});
    if (lane === 'playback') query.set('playback', '1');
    await page.goto(origin + '/studio/motion_clip_view.html?' + query);
    await page.waitForFunction(() => !!window.motionClip || !!window.motionClipError);
    const info = await page.evaluate(() => {
      if (window.motionClipError) throw Error(window.motionClipError);
      const {source, playback, clip, revision, motion_sha256, source_sha256, duration, vertices, joints} = window.motionClip;
      return {source, playback, clip, revision, motion_sha256, source_sha256, duration, vertices, joints};
    });
    if (info.source !== source || info.playback !== (lane === 'playback') ||
        info.clip !== plan.clip || info.duration !== plan.duration ||
        info.motion_sha256 !== job.motion_sha256 || info.source_sha256 !== job.source_sha256 ||
        info.vertices !== plan.vertices || JSON.stringify(info.joints) !== JSON.stringify(plan.joints)) {
      throw Error('Viewer loaded a different clip, clock or skin');
    }
    const size = 12 * (plan.vertices + plan.joints.length);
    const stride = Math.max(1, Math.floor(2 ** 21 / size));
    const measurements = [];
    for (const width of [320, 960]) {
      await page.setViewportSize({width, height:width + 220});
      await page.waitForFunction(n => document.querySelector('canvas').width === n, width);
      const digest = createHash('sha256');
      const stream = width === 320 ? await open(join(folder, lane + '.f32'), 'wx') : null;
      try {
        for (let i = 0; i < plan.times.length; i += stride) {
          const times = plan.times.slice(i, i + stride);
          const data = await page.evaluate(({times, size, width}) => {
            const viewer = window.motionClip;
            if (document.querySelector('canvas').width !== width) throw Error('Changed viewport');
            const out = new Uint8Array(times.length * size);
            times.forEach((time, j) => {
              const {time:actual, xyz} = viewer.coordinates(time);
              if (actual !== Math.min(time, viewer.duration) || xyz.byteLength !== size) {
                throw Error('Wrong dense pose time or shape at ' + time);
              }
              out.set(new Uint8Array(xyz.buffer), j * size);
            });
            return out.toBase64();
          }, {times, size, width});
          const bytes = Buffer.from(data, 'base64');
          if (bytes.length !== times.length * size) throw Error('Truncated pose block');
          digest.update(bytes);
          if (stream) await stream.writeFile(bytes);
        }
      } finally {
        await stream?.close();
      }
      measurements.push({width, count:plan.times.length, sha256:digest.digest('hex')});
      for (const [phase, time] of Object.entries(job.views)) {
        if (!/^[a-z]+$/.test(phase) || !plan.times.includes(time)) throw Error('Invalid comparison phase');
        const views = wrist ? ['front','side','rear','left','right'] :
          knee ? ['front','side','rear','right'] : ['front','side','right'];
        for (const view of views) {
          const url = await page.evaluate(({time, view}) => window.motionClip.frame(time, view), {time, view});
          const png = Buffer.from(url.split(',')[1], 'base64');
          const name = [lane, view, phase, width].join('-') + '.png';
          if (png.length < 4000 || png.readUInt32BE(16) !== width || png.readUInt32BE(20) !== width) {
            throw Error('Invalid dense comparison still');
          }
          await writeFile(join(capture, name), png, {flag:'wx'});
          report.screenshots.push({path:'capture/' + name, sha256:hash(png), time});
        }
      }
      console.log(variation, lane, width, measurements.at(-1));
    }
    if (measurements[0].sha256 !== measurements[1].sha256) throw Error('Viewport-dependent pose coordinates');
    report[lane] = {...info, measurements};
  }
  if (report.errors.length) throw Error(report.errors.join('\n'));
  await writeFile(join(folder, 'dense-browser.json'), JSON.stringify(report) + '\n', {flag:'wx'});
} finally {
  await browser?.close();
  if (server.exitCode === null && server.pid) {
    const stopped = once(server, 'exit');
    if (server.kill()) await stopped;
  }
}
