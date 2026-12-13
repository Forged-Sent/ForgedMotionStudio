// Capture the live Exercise Studio canvas at exact raster sizes and exercise loss paths.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown, holdImage} from './preview_lifecycle_checks.mjs';

const route = '/studio/exercise_studio.html?athlete#air-squat';
await studioJourney(process.argv[2], async ({out, browser, origin, report}) => {
  report.route = route;
  report.views = [];
  for (const width of [960,320]) {
    const page = await browser.newPage({viewport:{width, height:1060}});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.addInitScript(trackResources);
    const mode = page.locator('#athlete-mode');
    const canvas = page.locator('#athlete-view canvas');
    const ready = id => page.waitForFunction(id => window.athleteReview &&
      document.querySelector('#athlete-mode:enabled')?.value === id &&
      document.querySelector('#athlete-status').textContent.includes('pending'), id);
    await page.goto(origin + route);
    await page.waitForFunction(() => window.athleteReview || document.querySelector('#athlete-status').textContent.includes('NOT VERIFIED'));
    const modes = await mode.locator('option').evaluateAll(nodes => nodes.map(n=>n.value));
    const info = {width, modes, captures:[], cycles:[]};
    report.views.push(info);
    assert.deepEqual(modes,['clothed','gray','before'],await page.locator('#athlete-status').textContent());
    const current = modes[0];
    await ready(current);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
    await page.locator('#athlete').screenshot({path:join(out,'panel-' + width + '.png')});
    const pick = async id => {
      await mode.selectOption(id);
      await ready(id);
    };
    const seek = async t => page.locator('#athlete-time').evaluate((s,t) => {
      s.value = t;
      s.dispatchEvent(new Event('input'));
      return window.athleteReview.snapshot();
    },t);
    const camera = id => page.locator('#athlete-cameras button[value="' + id + '"]').click();
    await page.locator('#athlete-view').evaluate((host,width) => {
      host.style.width = width + 'px';
      host.style.height = width + 'px';
    },width);
    await page.waitForFunction(w => document.querySelector('#athlete-view canvas')?.width === w,width);
    const poses = new Map();
    const capture = async (id, view, time, frame) => {
      const shot = await canvas.evaluate((c,t) => {
        const s = document.querySelector('#athlete-time');
        s.value = t;
        s.dispatchEvent(new Event('input'));
        return {pose:window.athleteReview.snapshot(), pixels:c.toDataURL().split(',')[1]};
      },time);
      const {model,...pose} = shot.pose;
      const key = view + '-' + time;
      assert.equal(pose.focus,view);
      assert.equal(Object.keys(pose.joints).length,163);
      assert.equal(pose.time,time);
      if (view === 'chest' || view === 'back-print') {
        const [x,y,z] = pose.joints.spine01;
        const [cx,cy,cz] = pose.camera;
        assert.ok(Math.abs(cy-y)<.55);
        assert.ok(view === 'chest' ? cx>x && cz>z : Math.abs(cx-x)<1e-6 && cz<z);
      }
      if (poses.has(key)) assert.deepEqual(pose,poses.get(key));
      else poses.set(key,pose);
      const file = frame == null ? id + '-' + key + '-' + width + '.png' :
        view + '-frame-' + String(frame).padStart(3,'0') + '.png';
      const data = Buffer.from(shot.pixels,'base64');
      assert.equal(data.readUInt32BE(16),width);
      assert.equal(data.readUInt32BE(20),width);
      await writeFile(join(out,file),data,{flag:'wx'});
      info.captures.push({file,view,time,model,camera:pose.camera,target:pose.target,
        sha256:createHash('sha256').update(data).digest('hex')});
    };
    for (const id of modes) {
      if (id !== current) await pick(id);
      const views = ['front','rear','side','three','left','right'];
      if (id === 'clothed') views.push('chest','back-print');
      assert.equal(await page.locator('#athlete-cameras [data-print]:visible').count(),id === 'clothed' ? 2 : 0);
      if (id === 'gray') assert.equal((await seek(0)).focus,'rear');
      for (const view of views) {
        await seek(0);
        await camera(view);
        for (const time of [0,1.25,2,2.75,4]) await capture(id,view,time);
        if (view === 'chest' || view === 'back-print') {
          await seek(.721);
          const {model,...scrubbed} = await seek(1.25);
          assert.deepEqual(scrubbed,poses.get(view + '-1.25'));
          await seek(4);
        }
      }
    }
    if (width === 960 && process.argv.includes('--loop')) {
      await pick(current);
      for (const view of ['three','rear','chest','back-print']) {
        await camera(view);
        for (let i=0;i<96;i++) await capture(current,view,Math.round(1000*i/24)/1000,i);
      }
    }
    await camera('front');
    await pick(current);
    const live = () => page.evaluate(() => ({...window.live}));
    info.baseline = await live();
    for (let i=0;i<4;i++) {
      await pick('before');
      await pick(current);
      info.cycles.push(await live());
      assert.deepEqual(info.cycles.at(-1),info.baseline);
    }
    await seek(3.85);
    await page.locator('#athlete-play').click();
    await page.waitForFunction(() => window.athleteReview.snapshot().time < 1);
    await page.locator('#athlete-play').click();
    info.loopTime = (await page.evaluate(() => window.athleteReview.snapshot())).time;
    const bad = '**/wrist-supported.glb';
    await page.route(bad,async route => {
      const response = await route.fetch();
      const body = await response.body();
      body[200] ^= 1;
      await route.fulfill({response,body});
    });
    await mode.selectOption('before');
    await page.waitForFunction(() => document.querySelector('#athlete-status').textContent.includes('NOT VERIFIED'));
    assert.equal(await mode.inputValue(),current);
    assert.deepEqual(await live(), info.baseline);
    await page.unroute(bad);
    await pick('before');
    const resume = await holdImage(page, () => mode.selectOption(current));
    info.teardown = await checkTeardown(page, resume);
    await page.close();
    const offline = await browser.newPage({viewport:{width,height:1060}});
    await offline.route('**/apparel.glb', r => r.fulfill({status:404}));
    await offline.goto(origin + route.replace('?athlete','?athlete=back-print'));
    await offline.locator('#athlete-fallback').waitFor();
    assert.equal(await offline.locator('#athlete-mode option[value="clothed"], #athlete-view canvas').count(),0);
    await offline.locator('#athlete-fallback').click();
    await offline.waitForFunction(() => window.athleteReview?.snapshot().model);
    assert.equal(await offline.locator('#athlete-mode').inputValue(),'gray');
    assert.equal(await offline.locator('#athlete-cameras [data-print]:visible').count(),0);
    assert.equal((await offline.evaluate(() => window.athleteReview.snapshot())).focus,'rear');
    for (const id of ['farmers-carry-two-dumbbells','standing-single-arm-dumbbell-supinated-biceps-curl','high-bar-barbell-back-squat']) {
      await offline.locator('#variations button[value="'+id+'"]').click();
      assert.ok(await offline.locator('#athlete').isHidden());
      assert.equal(await offline.locator('#athlete-view canvas').count(),0);
      assert.equal(await offline.locator('#generate').isVisible(),id==='farmers-carry-two-dumbbells');
    }
    info.fallback = 'Explicit technical skin. Missing apparel hidden. Other exercises unchanged.';
    await offline.close();
  }
});
