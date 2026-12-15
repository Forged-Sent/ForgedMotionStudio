// Drive one real build from the library, review the delivered pixels and reopen its ZIP.
import assert from 'node:assert/strict';
import {execFileSync, spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {parseArgs} from 'node:util';
import {chromium} from 'playwright';

const {values} = parseArgs({options:{checkout:{type:'string',default:'.'},
  out:{type:'string',default:'work/squat-pose-review'}, python:{type:'string',default:'python'}}});
const checkout = resolve(values.checkout);
await mkdir(values.out, {recursive:true});
const out = await mkdtemp(resolve(values.out, 'run-'));
process.chdir(out); // Chromium on Windows can write a GPU log in its working directory.
const report = {status:'FAIL', viewport:[320,720], frames:[], errors:[]};
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const json = async file => JSON.parse(await readFile(file, 'utf8'));
const server = spawn(values.python, ['-u','studio/serve.py','--port','0'], {cwd:checkout,windowsHide:true});
server.stderr.resume();
let browser, recordingOnly;

async function download(page, selector, click = () => page.locator(selector).click()) {
  const [event] = await Promise.all([page.waitForEvent('download'), click()]);
  const path = resolve(out, event.suggestedFilename());
  await event.saveAs(path);
  return {file:event.suggestedFilename(), path, sha256:hash(await readFile(path))};
}

async function pose(page, source, camera, frame, label, has3D = true) {
  const seconds = frame / 30;
  const video = page.locator('video');
  await video.scrollIntoViewIfNeeded();
  await page.waitForFunction(({seconds,has3D}) => {
    const v = document.querySelector('video');
    return v.paused && !v.seeking && v.readyState >= 2 && Math.floor(v.currentTime * 30 + .0001) === Math.round(seconds * 30)
      && (!has3D || window.fms?.ready && window.fms.trackTimes().every(t => Math.abs(t-seconds) < .0001));
  }, {seconds,has3D});
  const presented = await video.evaluate(v => {
    const canvas = document.createElement('canvas');
    canvas.width = v.videoWidth;
    canvas.height = v.videoHeight;
    canvas.getContext('2d').drawImage(v, 0, 0);
    return {clock:v.currentTime, width:canvas.width, height:canvas.height, png:canvas.toDataURL().split(',')[1]};
  });
  assert.equal(presented.width, 512);
  assert.equal(presented.height, 512);
  const png = Buffer.from(presented.png, 'base64');
  const output = ['-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1'];
  const decode = (args,input) => execFileSync('ffmpeg', ['-v','error',...args,...output], {input,windowsHide:true,maxBuffer:4*1024*1024});
  const reference = decode(['-i',resolve(source,camera+'.mp4'),'-vf','select=eq(n\\,'+frame+')']);
  const actual = decode(['-i','pipe:0'],png);
  assert.equal(reference.length, actual.length);
  let squaredError = 0;
  for (let i=0; i<actual.length; i++) squaredError += (reference[i]-actual[i])**2;
  const rmse = Math.sqrt(squaredError/actual.length);
  // Chromium and FFmpeg convert the H.264 YUV frames to RGB independently.
  assert(rmse < 3, label+' differs from the decoded '+camera+' MP4 at frame '+frame+' (RGB RMSE '+rmse+')');
  await writeFile(resolve(out,label+'.png'),png);
  const row = {label,camera,frame,media_clock_s:presented.clock,decoded_rgb_rmse:rmse,rgb_sha256:hash(actual)};
  report.frames.push(row);
  return row;
}

async function submitFile(page,file) {
  await page.locator('#review-file').setInputFiles(file);
  await page.getByRole('button',{name:'Open package',exact:true}).click();
}

async function checkModelView(page,camera,frame,label) {
  const canvas = page.locator('#canvas-wrap canvas');
  const actual = await canvas.screenshot({path:resolve(out,label+'.png')});
  await page.evaluate(({camera,frame}) => {
    window.fms.pause();
    window.fms.view(camera);
    window.fms.seek(frame/30);
  },{camera,frame});
  assert.equal(hash(await canvas.screenshot()),hash(actual),label+' differs from the explicit model camera and time');
}

async function checkBottomMeasurement(page) {
  const measurement = page.locator('#pose-measurement');
  await measurement.waitFor({state:'visible'});
  const text = await measurement.innerText();
  assert.match(text,/hip 89 mm above knee/);
  assert.match(text,/trunk 20\.2° forward of vertical/);
  return text;
}

try {
  const url = (await once(server.stdout,'data'))[0].toString().trim().split(' ').at(-1);
  browser = await chromium.launch();
  report.browser = browser.version();
  const page = await browser.newPage({viewport:{width:320,height:720}});
  page.on('pageerror',error => report.errors.push(error.message));
  await page.goto(url);
  await page.getByRole('combobox',{name:'Choose an example'}).selectOption('squat-technical');
  await page.getByRole('heading',{name:'Bodyweight squat',exact:true}).waitFor();
  assert.equal(new URL(page.url()).searchParams.get('item'),'squat-technical');
  await page.locator('#selection').getByRole('link',{name:'Build a timed squat',exact:true}).click();
  report.selected_exercise='squat-technical';
  await page.locator('#build-arm-path').selectOption('counterbalance');
  await page.locator('#build-duration').selectOption('4');
  const [submitted] = await Promise.all([page.waitForResponse(r => r.url().endsWith('/api/squat-builds') && r.request().method()==='POST'),
    page.locator('#build-start').click()]);
  assert.deepEqual(submitted.request().postDataJSON(), {variation:'air-squat',duration_s:4,arm_path:'counterbalance'});
  const {id} = await submitted.json();
  await page.waitForFunction(key => new URL(location.href).searchParams.get('build') === key ||
    document.querySelector('#build-status')?.dataset.state === 'failed',id,{timeout:45*60_000});
  assert.equal(new URL(page.url()).searchParams.get('build'),id,await page.locator('#build-status').textContent());
  report.build = await (await page.request.get(url+'api/squat-builds/'+id)).json();
  assert.equal(report.build.state,'ready');
  const source = resolve(checkout,'outputs/squat-builds',id);
  const index = await json(resolve(source,'review-archives.json'));
  const receipt = await json(resolve(source,'receipt.json'));
  const timeline = await json(resolve(source,'timeline.json'));
  assert.equal(timeline.review_poses?.samples.length,4);
  await page.waitForFunction(() => window.fms?.ready && !document.querySelector('#archive-save').disabled);
  for (const [phase,frame] of [['Descent',40],['Ascent',80],['Stand',0],['Bottom',60]]) {
    await page.locator('#pose-review').getByRole('button',{name:phase,exact:true}).click();
    await pose(page,source,'front',frame,'front-'+phase.toLowerCase());
  }
  // Re-selecting the paused frame may not produce another video-frame callback.
  await page.locator('#pose-review').getByRole('button',{name:'Bottom',exact:true}).click();
  const front = await download(page,'#archive-save');
  assert.equal(front.sha256,index.archives.front.sha256);
  await page.locator('#reopen-frame').waitFor({state:'visible'});
  const frontDestination = await page.locator('#reopen-frame').evaluate(a => a.href);
  await page.locator('#archive-camera').selectOption('side');
  await page.waitForFunction(() => !document.querySelector('#archive-save').disabled);
  const side = await pose(page,source,'side',60,'side-bottom');
  assert.notEqual(side.rgb_sha256,report.frames.find(f => f.label==='front-bottom').rgb_sha256);
  await checkModelView(page,'side',60,'side-bottom-3d');
  report.bottom_measurement = await checkBottomMeasurement(page);
  const [evidenceTab] = await Promise.all([page.waitForEvent('popup'),
    page.getByRole('link',{name:'Pose evidence',exact:true}).click()]);
  try {
    const shown = JSON.parse(await evidenceTab.locator('pre').innerText());
    assert.equal(shown.glb_sha256,report.build.glb_sha256);
    assert.deepEqual(shown.review_poses.samples,timeline.review_poses.samples);
  } finally {
    await evidenceTab.close();
    await page.bringToFront();
  }
  const before = await page.locator('[data-file="validation.json"]').evaluate(async a => (await fetch(a.href)).json());
  assert(before.technical_pass === true && before.public_ready === false && before.movement_approved === false && before.appearance_approved === false);
  assert.equal(before.glb_sha256,report.build.glb_sha256);
  // Simulate a local file change after preview. Keep the checkout and qualified artifacts intact.
  const alternative = resolve(checkout,'outputs/bodyweight-contact/squat-technical.glb');
  const replacementHash = hash(await readFile(alternative));
  assert.notEqual(replacementHash,before.glb_sha256);
  let looseModelRequests = 0;
  await page.route('**/outputs/squat-builds/'+id+'/squat-technical.glb', route => {
    looseModelRequests++;
    return route.fulfill({path:alternative,contentType:'model/gltf-binary'});
  });
  report.model_download = await download(page,'[data-file="squat-technical.glb"]');
  Object.assign(report.model_download,{loose_model_requests:looseModelRequests,replacement_sha256:replacementHash});
  assert.equal(report.model_download.sha256,before.glb_sha256);
  await page.unroute('**/outputs/squat-builds/'+id+'/squat-technical.glb');

  const nativeFrame = 37;
  report.native_seek = await page.locator('video').evaluate((v,n) => new Promise(done => {
    v.addEventListener('seeked',() => done({seconds:v.currentTime,pose:document.querySelector('#recorded-pose').textContent,
      inspect_disabled:document.querySelector('#inspect-frame').disabled}),{once:true});
    v.pause();
    v.currentTime=(n+.25)/30;
  }),nativeFrame);
  assert(report.native_seek.inspect_disabled || report.native_seek.pose.includes((nativeFrame/30).toFixed(3)),
    'Inspect was enabled for the old frame after a native seek');
  await page.waitForFunction(() => !document.querySelector('video').seeking && !document.querySelector('#inspect-frame').disabled);
  await page.locator('#inspect-frame').click();
  await pose(page,source,'side',nativeFrame,'native-side');

  const scrub = page.locator('#scrub');
  await scrub.press('End');
  await pose(page,source,'side',119,'last-side');
  assert(await page.locator('#next-frame').isDisabled());
  await page.locator('#previous-frame').click();
  await pose(page,source,'side',118,'previous-side');
  await scrub.press('Home');
  await pose(page,source,'side',0,'first-side');
  assert(await page.locator('#previous-frame').isDisabled());
  await page.locator('[data-phase="descent"]').click();
  await page.locator('#next-frame').click();
  await pose(page,source,'side',41,'side-after-descent');

  const frame = 43;
  await page.locator('[data-view="rear"]').click();
  // A download immediately after a 3D scrub must wait for the new video
  // frame. Both actions occur before the browser can present another frame.
  const archive = await download(page,'#archive-save',() => scrub.evaluate((slider, frame) => {
    slider.value = frame;
    slider.dispatchEvent(new Event('input'));
    document.querySelector('#archive-save').click();
  },frame));
  const selected = await pose(page,source,'side',frame,'chosen-side');
  await checkModelView(page,'rear',frame,'chosen-rear-3d');
  assert(await page.locator('#pose-measurement').isHidden());
  await page.screenshot({path:resolve(out,'chosen-3d-320.png'),fullPage:true});
  assert.equal(archive.sha256,index.archives.side.sha256);
  const reopen = page.locator('#reopen-frame');
  await reopen.waitFor({state:'visible'});
  const destination = await reopen.evaluate(a => a.href);
  assert.equal(new URLSearchParams(new URL(destination).hash.slice(1)).get('frame'),String(frame));
  await reopen.click();
  // Visiting another bookmark on the same picker must replace both the file and frame.
  for (const [address,expectedHash] of [[frontDestination,front.sha256],[destination,archive.sha256]]) {
    await page.goto(address);
    await page.waitForFunction(checksum => {
      const form = document.querySelector('#open-review');
      return form && !form.hidden && document.querySelector('#review-hash').value === checksum &&
        !document.querySelector('#review-file').files.length;
    },expectedHash);
  }
  report.bookmark_replacement = {front:frontDestination,side:destination};
  await submitFile(page,front.path);
  await page.waitForFunction(() => /hash|fingerprint|sha-256/i.test(document.querySelector('#review-feedback').textContent));
  report.wrong_camera = await page.locator('#review-feedback').textContent();
  assert(await page.locator('#asset-files').isHidden());
  await submitFile(page,archive.path);
  const reopened = await pose(page,source,'side',frame,'reopened-side');
  assert.equal(reopened.rgb_sha256,selected.rgb_sha256);
  await checkModelView(page,'side',frame,'reopened-3d-checked');
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),320);
  const status = await page.locator('#status').innerText();
  assert(status.includes(archive.sha256) && status.includes('unapproved'));
  for (const file of ['validation.json','provenance.json','timeline.json']) {
    const bytes = await page.locator('[data-file="'+file+'"]').evaluate(async a => Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer())));
    assert.equal(hash(Buffer.from(bytes)),receipt.files_sha256[file]);
  }
  await page.locator('#pose-review').getByRole('button',{name:'Bottom',exact:true}).click();
  assert.equal((await pose(page,source,'side',60,'reopened-side-bottom')).rgb_sha256,side.rgb_sha256);
  assert.equal(await checkBottomMeasurement(page),report.bottom_measurement);
  await page.screenshot({path:resolve(out,'reopened-320.png'),fullPage:true});
  report.archive = {sha256:archive.sha256,file:archive.file,frame};

  const canvas = page.locator('#canvas-wrap canvas');
  const beforeLoss = hash(await canvas.screenshot());
  // Use Chromium's real graphics-context lifecycle on the opened ZIP. The
  // paused 3D pose must be repainted without another play, orbit or resize.
  await canvas.evaluate(canvas => {
    window.testLoss = canvas.getContext('webgl2').getExtension('WEBGL_lose_context');
    window.testLoss.loseContext();
  });
  await page.waitForFunction(() => window.fms?.mode === 'recording' && !window.fms.ready);
  assert(await canvas.isHidden() && await page.locator('#inspect-frame').isHidden());
  assert(await page.locator('#renderer-status').isVisible());
  assert.equal((await pose(page,source,'side',60,'context-lost-recording',false)).rgb_sha256,side.rgb_sha256);
  await page.evaluate(() => window.testLoss.restoreContext());
  await page.waitForFunction(() => window.fms?.ready);
  const afterRestore = hash(await canvas.screenshot({path:resolve(out,'context-restored-3d.png')}));
  assert.equal(afterRestore,beforeLoss);
  assert(await page.locator('#renderer-status').isHidden() && await page.locator('#inspect-frame').isVisible());
  report.context_recovery = {before_3d_sha256:beforeLoss, restored_3d_sha256:afterRestore};

  recordingOnly = await chromium.launch({args:['--disable-webgl']});
  const fallback = await recordingOnly.newPage({viewport:{width:320,height:720}});
  fallback.on('pageerror',error => report.errors.push(error.message));
  await fallback.goto(destination);
  await submitFile(fallback,archive.path);
  await fallback.waitForFunction(() => window.fms?.mode==='recording');
  assert(await fallback.locator('#inspect-frame').isHidden());
  assert.equal((await pose(fallback,source,'side',frame,'recording-only',false)).rgb_sha256,selected.rgb_sha256);
  await fallback.locator('#next-frame').click();
  await pose(fallback,source,'side',frame + 1,'recording-only-next',false);
  await fallback.locator('#previous-frame').click();
  assert.equal((await pose(fallback,source,'side',frame,'recording-only-back',false)).rgb_sha256,selected.rgb_sha256);
  await fallback.locator('#pose-review').getByRole('button',{name:'Ascent',exact:true}).click();
  await pose(fallback,source,'side',80,'recording-only-ascent',false);
  assert.deepEqual(report.errors,[]);
  report.status='PASS';
} catch (error) {
  report.error=error.stack;
  throw error;
} finally {
  await browser?.close(); await recordingOnly?.close(); server.kill();
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2)+'\n');
  console.log(resolve(out,'report.json'));
}
