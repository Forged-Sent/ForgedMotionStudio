import { chromium } from 'playwright';
import { createHash } from 'node:crypto';
import { execFileSync, spawn } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { once } from 'node:events';

const run = process.argv[2];
if (!/^carry-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(run ?? '') || run.length > 70) throw Error('Invalid carry run');
const folder = 'outputs/animation-recipes/' + run;
const capture = folder + '/capture';
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const fileHash = async path => hash(await readFile(path));
const checked = async item => {
  if (!/^[a-z0-9-]+\.f32$/.test(item.surface)) throw Error('Invalid surface evidence path');
  const buffer = await readFile(folder + '/' + item.surface);
  if (hash(buffer) !== item.sha256) throw Error('Unexpected surface evidence bytes');
  return Array.from(new Float32Array(buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset+buffer.byteLength)));
};
const decode = data => Buffer.from(data.split(',')[1], 'base64');
const command = (name, args) => execFileSync(name, args, {encoding:'utf8', windowsHide:true});
const planBytes = await readFile(folder + '/capture-plan.json');
const samplesBytes = await readFile(folder + '/parity-samples.json');
const plan = JSON.parse(planBytes);
const samples = JSON.parse(samplesBytes);
const report = {status:'FAIL', plan_sha256:hash(planBytes), samples_sha256:hash(samplesBytes),
  cases:[], screenshots:[], videos:{}, versions:{}, errors:[]};
if (samples.plan_sha256 !== report.plan_sha256) throw Error('Stale parity expectations');
await mkdir(capture);

const server = spawn('python', ['-u','studio/serve.py','--port','0'], {windowsHide:true, stdio:['ignore','pipe','ignore']});
let browser;
try {
  const port = await new Promise((resolve, reject) => {
    let stdout = '';
    server.stdout.on('data', chunk => {
      stdout += chunk;
      const match = stdout.match(/http:\/\/127\.0\.0\.1:(\d+)\//);
      if (match) resolve(match[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Local Studio exited with ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  report.versions.chromium = browser.version();
  report.versions.ffmpeg = command('ffmpeg', ['-version']).split(/\r?\n/)[0];
  const page = await browser.newPage({viewport:{width:960,height:960}, deviceScaleFactor:1});
  page.on('pageerror', error => report.errors.push(error.message));
  await page.goto('http://127.0.0.1:' + port + '/studio/animation_authoring.html?capture=' + run);
  await page.waitForFunction(() => !!window.animationCapture);

  async function draw(time, view, name) {
    const data = await page.evaluate(({time,view}) => {
      const cap = window.animationCapture;
      if (Math.abs(cap.seek(time) - time) > 1e-5) throw Error('Capture clock drift');
      if (view) cap.view(view);
      const exported = cap.frame();
      if (!exported.startsWith('data:image/png;base64,')) throw Error('Empty browser capture');
      return exported;
    }, {time,view});
    const bytes = decode(data);
    if (bytes.length < 4000) throw Error('Rendered capture is blank');
    await writeFile(folder + '/' + name, bytes, {flag:'wx'});
    return hash(bytes);
  }

  for (const item of plan.cases) {
    const expected = samples.cases.find(row => row.id === item.id);
    if (expected?.sha256 !== item.sha256) throw Error('Parity asset identity differs');
    await page.evaluate(({item,plan}) => window.animationCapture.load(item,plan), {item,plan});
    const readback = [];
    for (const sample of expected.samples) {
      const points = await checked(sample);
      const equipment = {};
      for (const [name, part] of Object.entries(sample.equipment_instances)) {
        equipment[name] = {wrist:plan.equipment[name], points:await checked(part)};
      }
      const row = await page.evaluate(({time,points,joints,equipment}) => {
        window.animationCapture.seek(time);
        return window.animationCapture.parity(points,joints,equipment);
      }, {time:sample.time, points, joints:sample.joints, equipment});
      if (![row.skin_m, row.joint_m, ...Object.values(row.equipment)].every(n => Number.isFinite(n) && n < .00001)) {
        throw Error('Chromium skin, joint or implement parity exceeded 10 µm: ' + JSON.stringify(row));
      }
      readback.push({time:sample.time,...row});
    }
    report.cases.push({id:item.id, glb_sha256:item.sha256, samples:readback});
    for (const pixels of [960,320]) {
      await page.setViewportSize({width:pixels,height:pixels});
      await page.waitForFunction(size => document.querySelector('canvas').width === size, pixels);
      const views = ['front','side','oblique','l-wrist','l-palm','r-wrist','r-palm'];
      for (const view of views) {
        const time = plan.capture_times[1];
        const name = 'capture/' + item.id + '-' + view + '-' + pixels + '.png';
        const sha256 = await draw(time, view, name);
        report.screenshots.push({path:name, sha256, view, time, pixels, id:item.id});
      }
    }
    console.log(item.id + ' Chromium parity and stills complete');
  }
  const candidate = plan.cases.find(item => item.id === 'carry');
  await page.evaluate(({item,plan}) => window.animationCapture.load(item,plan), {item:candidate,plan});
  const count = Math.round(plan.duration_s * plan.fps);
  for (const view of ['side','front']) {
    const dir = 'capture/frames-' + view;
    await mkdir(folder + '/' + dir);
    const frameHashes = [];
    for (let i=0; i<count; i++) {
      frameHashes.push(await draw(i/plan.fps, view, dir + '/' + String(i).padStart(4,'0') + '.png'));
    }
    const file = view + '.mp4';
    const output = folder + '/' + file;
    const sequence = folder + '/' + dir + '/%04d.png';
    command('ffmpeg', ['-n','-v','error','-framerate',String(plan.fps),'-i',sequence,'-an','-c:v','libx264',
      '-threads','1','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',output]);
    const probe = JSON.parse(command('ffprobe', ['-v','error','-show_streams','-show_format','-of','json',output]));
    const video = probe.streams.find(stream => stream.codec_type === 'video');
    const quality = folder + '/' + dir + '/psnr.txt';
    command('ffmpeg', ['-v','error','-i',output,'-framerate',String(plan.fps),'-i',sequence,
      '-filter_complex','[0:v][1:v]psnr=stats_file=' + quality,'-f','null','-']);
    const values = [...(await readFile(quality,'utf8')).matchAll(/psnr_avg:([\d.]+|inf)/g)]
      .map(match => match[1] === 'inf' ? 100 : Number(match[1]));
    if (video.width !== 320 || video.height !== 320 || Number(video.nb_frames) !== count ||
        Number(probe.format.duration) !== plan.duration_s || video.avg_frame_rate !== plan.fps + '/1' ||
        new Set(frameHashes).size < count*.9 || values.length !== count || Math.min(...values) < 34) {
      throw Error('Encoding differed from the captured frames or cadence');
    }
    report.videos[view] = {file, sha256:await fileHash(output), fps:plan.fps, duration_s:plan.duration_s,
       frames:count, frame_hashes:frameHashes, min_decoded_psnr_db:Math.min(...values)};
  }
  report.poster = (({path,sha256}) => ({path,sha256}))(
    report.screenshots.find(s => s.id === 'carry' && s.view === 'oblique' && s.pixels === 960));
  if (report.errors.length) throw Error(report.errors.join('\n'));
  report.status = 'PASS';
  console.log('Captured and verified both advancing camera recordings');
} catch (error) {
  report.errors.push(error.message);
  throw error;
} finally {
  await writeFile(folder + '/browser.json', JSON.stringify(report,null,2) + '\n', {flag:'wx'});
  await browser?.close();
  const ended = once(server, 'exit');
  if (server.exitCode === null && server.kill()) await ended;
}
