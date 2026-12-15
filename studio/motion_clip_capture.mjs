// Local consumer parity and recording. No catalog or exercise authorization.
import {createHash} from 'node:crypto';
import {execFileSync, spawn} from 'node:child_process';
import {once} from 'node:events';
import {mkdir, readFile, realpath, writeFile} from 'node:fs/promises';
import {basename, dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';

const root = fileURLToPath(new URL('../', import.meta.url));
const folder = await realpath(process.argv[2]);
const run = basename(dirname(folder)), variation = basename(folder);
if (folder !== join(root, 'outputs', 'motion-clips', run, variation) ||
    ![run, variation].every(s => /^[a-z0-9][a-z0-9_-]*$/.test(s))) {
  throw Error('Expected outputs/motion-clips/<run>/<variation>');
}
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const read = name => readFile(join(folder, name));
const write = (name, bytes) => writeFile(join(folder, name), bytes, {flag:'wx'});
const command = (name, args) => execFileSync(name, args, {cwd:folder, encoding:'utf8', windowsHide:true});
const raw = await read('parity-samples.json');
const job = JSON.parse(raw);
const {fps, duration_s:duration, samples} = job;
const count = Math.round(duration * fps);
if (job.glb !== 'diagnostic.glb' || job.variation !== variation || hash(await read(job.glb)) !== job.sha256 ||
    !Number.isInteger(fps) || fps < 1 || fps > 240 || !(duration > 0 && duration < 3600) ||
    Math.abs(count / fps - duration) > 1e-6 || samples.length < 3 ||
    samples[0].time !== 0 || Math.abs(samples.at(-1).time - duration) > 1e-6 ||
    !samples.every(({time}, i) => Number.isFinite(time) && (!i || time > samples[i-1].time)) ||
    !samples.some(({time}) => Math.abs(time * fps - Math.round(time * fps)) > 1e-3)) {
  throw Error('Wrong diagnostic, invalid clock or missing endpoint/off-grid sample');
}
const route = '/studio/motion_clip_view.html?' + new URLSearchParams({run, variation, sha256:job.sha256});
const report = {status:'FAIL', variation, public_ready:false, glb_sha256:job.sha256, samples_sha256:hash(raw),
  route, tolerance_m:1e-5, samples:[], screenshots:[], errors:[]};

function verifyVideo(file, pixels, directory) {
  const probe = JSON.parse(command('ffprobe', ['-v','error','-show_streams','-show_frames','-of','json',file]));
  const [video] = probe.streams;
  if (probe.streams.length !== 1 || video.codec_name !== 'h264' || video.width !== pixels || video.height !== pixels ||
      video.avg_frame_rate !== fps + '/1' || probe.frames.length !== count ||
      !probe.frames.every((frame, i) => Math.abs(Number(frame.pts_time) - i/fps) < 1e-6) ||
      !(Math.abs(Number(video.duration) - duration) < 1e-6)) throw Error('Encoded preview clock changed');
  command('ffmpeg', ['-v','error','-i',file,'-framerate',String(fps),'-i',directory + '/%04d.png',
    '-filter_complex','[0:v][1:v]psnr=stats_file=' + directory + '/psnr.txt','-f','null','-']);
}

const capture = join(folder, 'capture');
await mkdir(capture);
// Chromium may create a debug log in its inherited working directory.
process.chdir(capture);
Object.assign(process.env, {TEMP:capture, TMP:capture, TMPDIR:capture, CHROME_LOG_FILE:join(capture, 'chrome.log')});
const server = spawn('python', ['-u','studio/serve.py','--port','0'],
  {cwd:root, windowsHide:true, stdio:['ignore','pipe','ignore']});
let browser;
try {
  const origin = await new Promise((resolve, reject) => {
    let log = '';
    server.stdout.on('data', chunk => {
      log += chunk;
      const address = log.match(/http:\/\/127\.0\.0\.1:\d+/);
      if (address) resolve(address[0]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Local Studio exited with ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  report.chromium = browser.version();
  const page = await browser.newPage({viewport:{width:960, height:1180}, deviceScaleFactor:1});
  page.on('pageerror', error => report.errors.push(error.message));
  await page.goto(origin + route + '&capture=1');
  await page.waitForFunction(() => !!window.motionClip || !!window.motionClipError);
  const info = await page.evaluate(() => {
    if (window.motionClipError) throw Error(window.motionClipError);
    const {duration, primary, motion_sha256, revision} = window.motionClip;
    return {duration, primary, motion_sha256, revision};
  });
  if (!(Math.abs(info.duration - duration) < 1e-6)) throw Error('GLB duration differs from sample clock');
  report.motion_sha256 = info.motion_sha256;
  report.three_revision = info.revision;

  async function frame(time, view, pixels, path) {
    const url = await page.evaluate(({time, view}) => window.motionClip.frame(time, view), {time, view});
    const bytes = Buffer.from(url.split(',')[1], 'base64');
    if (bytes.length < 4000 || bytes.readUInt32BE(16) !== pixels || bytes.readUInt32BE(20) !== pixels) {
      throw Error('Blank or incorrectly sized capture');
    }
    await write(path, bytes);
    return hash(bytes);
  }

  // Record both wrists at the start and at the largest sampled change in arm height
  // or torso height. Also retain quarter phases so landings are visible separately.
  const excursion = ({joints}) => Math.max(...['wrist.L', 'wrist.R', 'neck01'].map(name =>
    Math.abs(joints[name][1] - samples[0].joints[name][1])));
  const extreme = samples.reduce((a,b) => excursion(a) >= excursion(b) ? a : b).time;
  async function compare(plan, result, prefix) {
    for (const pixels of [320, 960]) {
      await page.setViewportSize({width:pixels, height:pixels + 220});
      await page.waitForFunction(n => document.querySelector('canvas').width === n, pixels);
      for (const sample of plan.samples) {
        const row = await page.evaluate(s => window.motionClip.parity(s), sample);
        result.samples.push(row);
        if (row.pixels !== pixels || ![row.skin_m, row.joint_m].every(n => Number.isFinite(n) && n < report.tolerance_m)) {
          throw Error(prefix + 'Chromium parity failed at ' + row.time + ' s, ' + pixels + ' px ' + JSON.stringify(row));
        }
      }
      for (const view of ['front','side','left','right','left-foot','right-foot']) {
        const times = new Map([['start',0], ['extreme',extreme]]);
        if (view === 'front' || view === 'side') {
          for (let i = 1; i <= 4; ++i) times.set('q' + i, duration * i / 4);
        }
        if (view === 'front' || view === 'side' || view.endsWith('-foot')) {
          for (const [phase, time] of Object.entries(job.contact_views)) {
            if (!/^(takeoff|landing)[1-9]\d*$/.test(phase) || !samples.some(s => s.time === time)) {
              throw Error('Unexpected or unsampled support event');
            }
            times.set(phase, time);
          }
        }
        for (const [phase, time] of times) {
          const path = 'capture/' + prefix + [view, phase, pixels].join('-') + '.png';
          result.screenshots.push({path, sha256:await frame(time, view, pixels, path), time, view, pixels});
        }
      }
      console.log(variation, prefix, pixels, 'px parity and stills complete');
    }
  }
  await compare(job, report, '');
  report.ffmpeg = command('ffmpeg', ['-version']).split(/\r?\n/)[0];
  async function recording(pixels, file, directory) {
    await page.setViewportSize({width:pixels, height:pixels + 220});
    await page.waitForFunction(n => document.querySelector('canvas').width === n, pixels);
    await mkdir(join(folder, directory));
    const frames = [];
    for (let i = 0; i < count; ++i) {
      frames.push(await frame(i/fps, info.primary, pixels, directory + '/' + String(i).padStart(4,'0') + '.png'));
    }
    const start = report.screenshots.find(shot => shot.view === info.primary && shot.pixels === pixels && shot.time === 0);
    if (start?.sha256 !== frames[0]) throw Error('Recording does not start at the primary camera');
    if (new Set(frames).size < count * .9) throw Error('Insufficient distinct frames');
    command('ffmpeg', ['-n','-v','error','-framerate',String(fps),'-i',directory + '/%04d.png','-an',
      '-c:v','libx264','-threads','1','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',file]);
    verifyVideo(file, pixels, directory);
    const quality = (await read(directory + '/psnr.txt')).toString();
    const db = [...quality.matchAll(/psnr_avg:([\d.]+|inf)/g)].map(m => m[1] === 'inf' ? 100 : Number(m[1]));
    if (db.length !== count || !(Math.min(...db) >= 34)) throw Error('Encoded preview differs from WebGL captures');
    const video = await read(file);
    return {file, sha256:hash(video), bytes:video.length, fps, duration_s:count / fps,
      width:pixels, height:pixels, frames:count, view:info.primary, frame_hashes:frames, min_decoded_psnr_db:Math.min(...db)};
  }
  report.video = await recording(960, 'preview.mp4', 'capture/frames');
  report.mobile_video = await recording(320, 'preview-320.mp4', 'capture/frames-320');
  const sourceRaw = await read('source-plan.json');
  const source = JSON.parse(sourceRaw);
  await page.goto(origin + route + '&source=1&capture=1');
  await page.waitForFunction(() => !!window.motionClip || !!window.motionClipError);
  const sourceInfo = await page.evaluate(() => {
    if (window.motionClipError) throw Error(window.motionClipError);
    const {duration, source, clip, source_sha256} = window.motionClip;
    return {duration, source, clip, source_sha256};
  });
  if (!sourceInfo.source || sourceInfo.clip !== source.clip || sourceInfo.source_sha256 !== source.sha256 ||
      Math.abs(sourceInfo.duration - duration) >= 1e-6 || source.samples.length !== samples.length ||
      source.samples.some((s,i) => s.time !== samples[i].time)) throw Error('Unexpected source identity or clock');
  report.source = {clip:source.clip, glb_sha256:source.sha256, samples_sha256:hash(sourceRaw),
    variation, motion_sha256:info.motion_sha256, samples:[], screenshots:[], public_ready:false,
    tolerance_m:report.tolerance_m, status:'FAIL'};
  await compare(source, report.source, 'source-');
  report.source.status = 'PASS';
  if (report.errors.length) throw Error('Browser errors during capture');
  report.status = 'PASS';
  console.log(variation, 'verified preview', report.video.sha256);
} catch (error) {
  report.errors.push(error.message);
  throw error;
} finally {
  await browser?.close();
  if (server.exitCode === null && server.pid) {
    const ended = once(server, 'exit');
    if (server.kill()) await ended;
  }
  await write('browser.json', JSON.stringify(report, null, 2) + '\n');
}
