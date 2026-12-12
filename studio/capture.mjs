// Capture the actual exported GLB via the same local viewer; no second animation.
import {chromium} from 'playwright';
import {constants,copyFile,lstat,mkdir,mkdtemp,writeFile,readFile} from 'node:fs/promises';
import {dirname} from 'node:path';
import {publishJourney} from './capture_evidence.mjs';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
const args = process.argv.slice(2);
const exerciseRun = args.at(-1) === '--exercise-run';
if (exerciseRun) args.pop();
const [mode, build, camera, ...extra] = args;
const holdCheck = mode === '--timed-hold-check';
const timed = mode === '--timed' || holdCheck;
if (exerciseRun && !timed) throw Error('Exercise runs require a timed build');
const counterbalance = mode === '--counterbalance';
const stagedContact = mode === '--staged-contact';
const stagedOriginal = mode === '--staged-original';
if ((holdCheck ? (!camera || extra.length !== 1 || !/^\d+(,\d+)*$/.test(extra[0])) : extra.length) ||
  (camera !== undefined && (!timed || !['front','side','three'].includes(camera))) ||
  (timed || stagedContact || stagedOriginal || counterbalance
  ? build?.length !== 32 || /[^0-9a-f]/.test(build)
  : build !== undefined || ![undefined, '--contact', '--baseline-stills'].includes(mode))) {
  throw Error('Usage: node studio/capture.mjs [--contact | --baseline-stills | --timed <32 hex> [front|side|three] | --timed-hold-check <32 hex> <camera> <frames> | --staged-contact <32 hex> | --staged-original <32 hex> | --counterbalance <32 hex>]');
}
const candidate = stagedContact || mode === '--contact' || counterbalance;
const fixture = timed ? 'bodyweight-timed' : counterbalance ? 'bodyweight-counterbalance' : candidate ? 'bodyweight-contact' : 'bodyweight';
function assetDirectory(name, run) {
  if (exerciseRun && run) return `outputs/squat-builds/runs/${run}`;
  return run ? `work/squat-builds/${run}` : `outputs/${name}`;
}
const out = assetDirectory(fixture, build);
const framesRoot = counterbalance ? out + '-counterbalance-work' : stagedOriginal ? out + '-original-work' : stagedContact ? out + '-contact-work' :
  timed ? out : candidate ? 'work/bodyweight-contact' : 'work';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const comparison = candidate ? out + '/comparison' :
  mode === '--baseline-stills' ? 'work/bodyweight-contact/comparison' : null;
const views = camera ? [camera] : ['front','side','three'];
const frameDirectory = view => `${framesRoot}/${holdCheck ? 'hold-check' : 'frames'}-${view}`;

// The builder has already staged the GLB in out. Claim fresh capture leaves
// before launching Chromium. A camera retry only owns the one folder that
// the builder moved aside, never the other cameras or their preview receipt.
async function reserveCapture() {
  const full = !camera && mode !== '--baseline-stills';
  const leaves = comparison ? [comparison] : [];
  if (full || camera) leaves.push(...views.map(frameDirectory));
  const files = full ? ['preview.json','squat-technical.png',...views.map(v => v + '-bottom.png')] : [];
  for (const path of [...files.map(file => out + '/' + file), ...leaves]) {
    try { await lstat(path); }
    catch (error) { if (error.code === 'ENOENT') continue; throw error; }
    throw Error('Capture evidence already exists: ' + path);
  }
  for (const path of leaves) {
    await mkdir(dirname(path), {recursive:true});
    await mkdir(path);
  }
}

// Both local fixtures retain the Blender export's one-frame start offset.
// Use matching keyed samples through descent and ascent.
const phases = counterbalance ? {standing: 1, shallow: 16, lowered: 30, bottom: 46, rising: 62, returning: 76}
  : {standing: 1, descent: 23, bottom: 46, ascent: 69};

async function openFixture(page, origin, name, run) {
  const asset = `${assetDirectory(name, run)}/squat-technical.glb`;
  const localFile = (stagedOriginal || stagedContact || counterbalance) && name === fixture ? out + '/squat-technical.glb' : asset;
  const url = `${origin}/studio/?capture&fixture=${name}` + (run ? `&build=${run}` : '') +
    (exerciseRun ? '&exercise-run' : '');
  const [model] = await Promise.all([
    page.waitForResponse(response => response.url() === origin + '/' + asset),
    page.goto(url),
  ]);
  if (!model.ok()) throw Error(`Cannot load ${asset}: HTTP ${model.status()}`);
  const sha256 = digest(await model.body());
  if (sha256 !== digest(await readFile(localFile))) throw Error('Served GLB differs from disk: ' + localFile);
  await page.waitForFunction(() => window.fms?.ready || window.fms?.error);
  const duration = await page.evaluate(() => {
    if (!window.fms.ready) return 0;
    const canvas = document.querySelector('canvas');
    const gl = canvas.getContext('webgl2');
    let losses = 0;
    canvas.addEventListener('webglcontextlost', () => { losses++; });
    window.fms.captureEpoch = () => gl.isContextLost() ? null : losses;
    return window.fms.duration;
  });
  if (!duration) throw Error('Missing animation: ' + asset);
  return {asset, sha256, duration};
}

async function capturePose(page, seconds, file, readCanvas = false) {
  for (let attempt = 0; attempt < 2; attempt++) {
    if (attempt) {
      console.warn(`WebGL context lost at ${seconds}s. Waiting to recapture ${file}.`);
      try {
        await page.waitForFunction(() => window.fms.captureEpoch() !== null, undefined, {timeout:10000});
      } catch (cause) {
        throw new Error(`WebGL context did not recover for ${file} at ${seconds}s.`, {cause});
      }
    }
    const epoch = await page.evaluate(t => {
      window.fms.seek(t);
      return window.fms.captureEpoch();
    }, seconds);
    if (epoch === null) continue;
    let bytes;
    if (readCanvas) {
      const data = await page.evaluate(t => {
        const times = window.fms.trackTimes();
        if (!times.length || times.some(v => Math.abs(v - t) > 1e-5)) throw Error('Independent camera seek differs from its requested timestamp.');
        return document.querySelector('canvas').toDataURL('image/png');
      }, seconds);
      bytes = Buffer.from(data.slice(data.indexOf(',') + 1), 'base64');
    } else {
      bytes = await page.screenshot();
    }
    if (await page.evaluate(start => window.fms.captureEpoch() === start, epoch)) {
      await writeFile(file, bytes, {flag:'wx'});
      return bytes;
    }
  }
  throw Error(`WebGL context lost again while capturing ${file} at ${seconds}s.`);
}

async function phaseStills(page, origin, name, dir) {
  const result = await openFixture(page, origin, name);
  result.frames = [];
  await mkdir(dir);
  for (const pixels of [960, 320]) {
    await page.setViewportSize({width: pixels, height: pixels});
    await page.waitForFunction(size => {
      const canvas = document.querySelector('canvas');
      return canvas.width === size && canvas.height === size && window.devicePixelRatio === 1;
    }, pixels);
    for (const view of ['front', 'side']) {
      await page.evaluate(v => window.fms.view(v), view);
      for (const [phase, frame] of Object.entries(phases)) {
        const seconds = frame / 30;
        const file = `${view}-${phase}-${pixels}.png`;
        const bytes = await capturePose(page, seconds, dir + '/' + file);
        const tracks = await page.evaluate(() => window.fms.trackTimes());
        if (!tracks.length || tracks.some(t => Math.abs(t - seconds) > 1e-5)) {
          throw Error(`Seek failed for ${name} ${phase}`);
        }
        result.frames.push({file, pixels, view, phase, seconds, sha256: digest(bytes)});
      }
    }
  }
  return result;
}

async function captureClip(page, origin, errors) {
  await page.setViewportSize({width:512,height:512});
  const {duration, sha256: hash} = await openFixture(page, origin, fixture, timed ? build : undefined);
  const fps=30,count=Math.round(duration*fps),samples={},floor=[];
  const frames = holdCheck ? extra[0].split(',').map(Number) : Array.from({length:count}, (_, i) => i);
  if (frames.some(i => !Number.isSafeInteger(i) || i >= count) || new Set(frames).size !== frames.length) {
    throw Error('Invalid frames requested for the timed camera.');
  }
  const bottomTime = timed ? duration / 2 : candidate ? phases.bottom / fps : 1.5;
  for(const view of views) {
    const dir = frameDirectory(view);
    await page.evaluate(v=>window.fms.view(v),view);
    for(const i of frames) {
      await capturePose(page,i/fps,`${dir}/${String(i).padStart(4,'0')}.png`,holdCheck);
      if(!camera && view==='front')floor.push(await page.evaluate(()=>window.fms.floor()));
      if(!camera && view==='front'&&i%15===0)samples[i]=await page.evaluate(()=>window.fms.positions());
    }
    if (camera) {
      if (hash !== digest(await readFile(`${out}/squat-technical.glb`))) throw Error('GLB changed during capture');
      if (errors.length) throw Error(errors.join('\n'));
      console.log(`Captured ${frames.length} ${view} ${holdCheck ? 'canvas' : 'screenshot'} frames at ${fps} fps from ${hash}`);
      return;
    }
    await capturePose(page,bottomTime,`${out}/${view}-bottom.png`);
  }
  await copyFile(`${out}/three-bottom.png`, `${out}/squat-technical.png`, constants.COPYFILE_EXCL);
  const seekTime = timed ? duration / 4 : .75;
  await page.evaluate(t=>{window.fms.view('front');window.fms.seek(t);},seekTime);
  const times=await page.evaluate(()=>window.fms.trackTimes());
  if(!times.length || times.some(t=>Math.abs(t-seekTime)>1e-5))errors.push('Clip seeking not synchronized');
  // Exercise real playback through > one complete loop in each required view.
  await page.evaluate(()=>document.body.classList.remove('capture'));
  const playback=[];
  for(const view of ['front','side']){
    await page.evaluate(v=>{window.fms.pause();window.fms.view(v);window.fms.seek(0);},view);
    await page.locator('#play').click();
    // Observe the playback cursor crossing the seam in this camera view.
    const wrap = await page.evaluate(() => new Promise((resolve, reject) => {
      const timeout = setTimeout(() => reject(Error('Timed out waiting for loop')), 15000);
      let previous = 0;
      function observe() {
        const current = window.fms.trackTimes()[0];
        if (previous > window.fms.duration / 2 && current < previous) {
          clearTimeout(timeout);
          resolve({from:previous, to:current});
        } else {
          previous = current;
          requestAnimationFrame(observe);
        }
      }
      observe();
    }));
    const times=await page.evaluate(()=>window.fms.trackTimes());
    playback.push({view,times,wrap});
  }
  if (hash !== digest(await readFile(`${out}/squat-technical.glb`))) throw Error('GLB changed during capture');
  return {status:errors.length?'FAIL':'PASS',glb_sha256:hash,duration,fps,frame_count:count,views,
    capture:'Three.js final GLB, exact i/fps timestamps, endpoint omitted for loop',browser:browser.version(),
    errors,playback,minimum_mesh_y:Math.min(...floor),mesh_floor_by_frame:floor,
    synchronized_seek_times:times,sampled_bones:samples};
}

await reserveCapture();
const server=spawn('python',['-m','http.server','0','--bind','127.0.0.1'],{env:{...process.env,PYTHONUNBUFFERED:'1'},stdio:['ignore','pipe','pipe']});
// The request log for a long capture can fill the child's pipe.
server.stderr.resume();
let browser, preview, stills;
try {
 const port=await new Promise((resolve,reject)=>{server.stdout.on('data',d=>{const m=d.toString().match(/port (\d+)/);if(m)resolve(m[1]);});server.on('error',reject);server.on('exit',c=>reject(new Error(`server exited ${c}`)));});
 // On Windows the headless GPU subprocess writes debug.log relative to
 // its launch directory even when CHROME_LOG_FILE is set.
 const root = process.cwd();
 try {
   process.chdir(await mkdtemp(framesRoot + '/chromium-'));
   browser=await chromium.launch();
 } finally {
   process.chdir(root);
 }
 const page=await browser.newPage({viewport:{width:512,height:512},deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const origin = `http://127.0.0.1:${port}`;
 if (stagedOriginal || stagedContact || counterbalance) {
   // The ordinary viewer requests its canonical URL. Only this isolated
   // page receives the staged bytes; openFixture verifies its response body.
   await page.route(origin + '/outputs/' + fixture + '/squat-technical.glb',
     route => route.fulfill({path: out + '/squat-technical.glb', contentType: 'model/gltf-binary'}));
 }
 if (comparison) {
   const before = await phaseStills(page, origin, counterbalance ? 'bodyweight-contact' : 'bodyweight', comparison + '/before');
   const after = candidate ? await phaseStills(page, origin, fixture, comparison + '/after') : undefined;
   if (after && Math.abs(before.duration - after.duration) > 1e-5) {
     throw Error('The comparison requires matching clip durations');
   }
   if (errors.length) throw Error(errors.join('\n'));
   stills = {browser:browser.version(), before, after};
 }
 if (mode !== '--baseline-stills') preview = await captureClip(page, origin, errors);
} finally {try {await browser?.close();} finally {server.kill();}}
if (stills) await publishJourney(comparison, stills, 'frames.json');
if (preview) {
  await publishJourney(out, preview, 'preview.json');
  if (preview.errors.length) throw Error(preview.errors.join('\n'));
  console.log(`Captured ${preview.frame_count} frames per view, ${preview.duration}s; ${preview.glb_sha256}`);
}
