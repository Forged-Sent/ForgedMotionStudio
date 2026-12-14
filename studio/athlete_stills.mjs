// Independent phase capture from the installed Studio. Software rendering
// is limited to this offline process. The sealed proof remains authoritative.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown} from './preview_lifecycle_checks.mjs';

const [folder, revision='v11', previous, expected] = process.argv.slice(2);
assert.ok(folder && [3,4,6].includes(process.argv.length),
  'Use NEW_FOLDER [v11|v13|v14|v15|v16 [PREVIOUS_FOLDER JOURNEY_SHA256]]');
assert.ok(['v11','v13','v14','v15','v16'].includes(revision));
const sha = data => createHash('sha256').update(data).digest('hex');
const fit = revision !== 'v11';
const route = '/studio/exercise_studio.html?athlete' + (fit ? '&fit='+revision : '') + '#air-squat';
await studioJourney(folder, async ({out,browser,origin,report}) => {
  report.route = route;
  report.views = [];
  const page = await browser.newPage({viewport:{width:1000,height:1100}});
  page.on('pageerror',e=>report.errors.push(e.message));
  await page.addInitScript(trackResources);
  await page.goto(origin+route);
  await page.waitForFunction(()=>window.athleteReview || !document.querySelector('#athlete-retry').hidden);
  assert.equal(await page.locator('#athlete-mode').inputValue(),fit ? 'fit' : 'clothed');
  assert.ok((await page.locator('#athlete-measurements').getAttribute('href'))?.endsWith('apparel-'+revision+'-proof/geometry.json'));
  const canvas = page.locator('#athlete-view canvas');
  report.device = await canvas.evaluate(async node=>{
    const gl = node.getContext('webgl2');
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    return {renderer:ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL), samples:gl.getParameter(gl.SAMPLES),
      three:(await import('three')).REVISION, attributes:gl.getContextAttributes()};
  });
  assert.match(report.device.renderer,/SwiftShader/);
  assert.equal(report.device.samples,4);
  report.model = await page.evaluate(()=>athleteReview.snapshot().model);
  const poses = new Map();
  for (const width of [960,320]) {
    const captures = [];
    await page.locator('#athlete-view').evaluate((node,w)=>{node.style.width=node.style.height=w+'px';},width);
    await page.waitForFunction(w=>document.querySelector('#athlete-view canvas').width===w,width);
    for (const view of ['front','rear','side','three','left','right','chest','back-print']) {
      await page.locator('#athlete-cameras [value="'+view+'"]').click();
      for (const time of [0,1.25,2,2.75,4]) {
        const {pose,png} = await canvas.evaluate((node,t)=>{
          const clock = document.querySelector('#athlete-time');
          clock.value=t;
          clock.dispatchEvent(new Event('input'));
          const gl = node.getContext('webgl2');
          if (gl.isContextLost() || gl.getError()) throw Error('Failed phase draw');
          return {pose:athleteReview.snapshot(),png:node.toDataURL().split(',')[1]};
        },time);
        assert.equal(pose.model,report.model);
        assert.equal(pose.time,time);
        assert.equal(pose.focus,view);
        assert.equal(Object.keys(pose.joints).length,163);
        const key = view+'-'+time;
        if (poses.has(key)) assert.deepEqual(pose,poses.get(key));
        else poses.set(key,pose);
        const data = Buffer.from(png,'base64');
        assert.equal(data.readUInt32BE(16),width);
        assert.equal(data.readUInt32BE(20),width);
        const file = 'clothed-'+key+'-'+width+'.png';
        await writeFile(join(out,file),data,{flag:'wx'});
        captures.push({file,view,time,model:pose.model,camera:pose.camera,target:pose.target,sha256:sha(data)});
      }
    }
    report.views.push({width,captures});
  }
  report.teardown = await checkTeardown(page);
  await page.close();
  if (previous) {
    // Compare two independent receipts. Only the current capture determines
    // file names. No measurements or trust roots are issued by this command.
    const receipt = await readFile(join(previous,'journey.json'));
    assert.equal(sha(receipt),expected,'Changed reference journey');
    const prior = JSON.parse(receipt);
    assert.equal(prior.status,'PASS');
    assert.deepEqual(prior.errors,[]);
    assert.equal(prior.chromium,report.chromium);
    assert.deepEqual(prior.device,report.device);
    report.comparison = {journey:expected, identical:0, changed:[]};
    for (const {width,captures} of report.views) {
      const matches = prior.views.filter(v=>v.width===width);
      assert.equal(matches.length,1);
      for (const shot of captures) {
        const refs = matches[0].captures.filter(s=>s.file===shot.file);
        assert.equal(refs.length,1,shot.file);
        const {sha256:priorHash,...priorPose} = refs[0];
        const {sha256:freshHash,...freshPose} = shot;
        assert.deepEqual(freshPose,priorPose,shot.file);
        const bytes = await readFile(join(previous,shot.file));
        assert.equal(sha(bytes),priorHash,shot.file);
        const fresh = await readFile(join(out,shot.file));
        assert.equal(sha(fresh),freshHash,shot.file);
        if (freshHash===priorHash && bytes.equals(fresh)) report.comparison.identical++;
        else report.comparison.changed.push(shot.file);
      }
    }
    assert.equal(report.comparison.identical,80,'Changed phase stills');
  }
},{software:true});
