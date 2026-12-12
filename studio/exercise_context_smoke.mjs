// Force real WebGL interruptions on a single renderer per page, including
// a paused hand close-up that won't get another video frame to redraw it.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';

const [directory, squat, carry] = process.argv.slice(2);
const {FMS_CURL_REVIEW_ZIP:curl, FMS_CURL_REVIEW_SHA256:expected} = process.env;
const hash = data => createHash('sha256').update(data).digest('hex');
const inputs = [
  ['squat', 'air-squat', squat],
  ['carry', 'farmers-carry-two-dumbbells', carry],
  ['curl', 'standing-single-arm-dumbbell-supinated-biceps-curl', curl],
];

// Read the submitted framebuffer before Chromium composites the canvas.
// The bookmark added by a download moves the page by a fractional CSS pixel.
function observeDraws() {
  let pending = false;
  const proto = WebGL2RenderingContext.prototype;
  for (const key of ['drawArrays','drawElements']) {
    const draw = proto[key];
    proto[key] = function(...args) {
      draw.apply(this,args);
      if (pending || this.getParameter(this.FRAMEBUFFER_BINDING)) return;
      pending = true;
      queueMicrotask(() => {
        pending = false;
        if (this.isContextLost()) return;
        const w = this.drawingBufferWidth, h = this.drawingBufferHeight;
        const rgba = new Uint8Array(w*h*4);
        this.readPixels(0,0,w,h,this.RGBA,this.UNSIGNED_BYTE,rgba);
        window.lastPixels = rgba;
        window.drawn = crypto.subtle.digest('SHA-256',rgba).then(bytes => ({
          w,h,rgba:Array.from(new Uint8Array(bytes),v => v.toString(16).padStart(2,'0')).join(''),
        }));
      });
    };
  }
  window.addEventListener('webglcontextlost', () => { window.drawn = null; }, true);
}

async function interrupt(canvas, restore) {
  await canvas.evaluate((node, restore) => new Promise((resolve, reject) => {
    const gl = node.getContext('webgl2');
    const event = restore ? 'webglcontextrestored' : 'webglcontextlost';
    const timer = setTimeout(() => reject(Error('Missing ' + event)), 10000);
    node.addEventListener(event, e => {
      clearTimeout(timer);
      if (!e.isTrusted || gl.isContextLost() === restore) reject(Error('Expected a real ' + event));
      else resolve();
    }, {once:true});
    if (restore) window.lossTest.restoreContext();
    else {
      window.lossTest = gl.getExtension('WEBGL_lose_context');
      window.lossTest.loseContext();
    }
  }), restore);
}

async function state(page) {
  return page.evaluate(() => {
    const review = (window.exerciseReview ?? window.curlReview).snapshot();
    const video = document.querySelector('video');
    return {live:{...live}, pose:review.pose?.time ?? null, camera:review.pose?.focus ?? review.camera,
      zip:review.archive ?? review.archiveSha256, time:video.currentTime, playing:!video.paused,
      status:document.querySelector('#status').innerText};
  });
}

async function atPeak(page, slider) {
  await page.locator(slider).evaluate(input => {
    input.value = (Number(input.max) + 1) / 2;
    input.dispatchEvent(new Event('input', {bubbles:true}));
  });
  await page.waitForFunction(() => {
    const movie = document.querySelector('video');
    const pose = (window.exerciseReview ?? window.curlReview).snapshot().pose;
    return movie.paused && !movie.seeking && movie.readyState >= 2 &&
      Math.abs(movie.currentTime - movie.duration / 2) < .001 && Math.abs(pose.time - movie.duration / 2) < .00001;
  });
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

// Even without context loss a cold D3D11 floor shader has produced two
// different byte values on consecutive draws of the same paused pose.
// Retain the first read separately and compare two further settled draws.
async function settled(page, slider) {
  const repeats = await page.locator(slider).evaluate(async input => {
    const result = [];
    for (let i = 0; i < 8; i++) {
      window.drawn = null;
      input.dispatchEvent(new Event('input', {bubbles:true}));
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      result.push((await window.drawn).rgba);
    }
    return result;
  });
  assert.equal(repeats[6],repeats[7]);
  return repeats;
}

await studioJourney(directory, async ({origin,browser,report,out}) => {
  report.reviews = [];
  for (const [name,id,path] of inputs) {
    const diagnostic = path === curl;
    const sha = hash(await readFile(path));
    if (diagnostic) assert.equal(sha,expected);
    for (const width of [960,320]) {
      const page = await browser.newPage({viewport:{width,height:920}});
      page.on('pageerror', e => report.errors.push(e.message));
      await page.addInitScript(trackResources);
      await page.addInitScript(observeDraws);
      const row = {width,name,sha,cycles:[]};
      report.reviews.push(row);
      await page.goto(origin + '/studio/exercise_studio.html#' + id);
      await page.locator(diagnostic ? '#diagnostic' : '#import summary').click();
      await page.locator(diagnostic ? '#review-file' : '#file').setInputFiles(path);
      await page.locator(diagnostic ? '#review-sha' : '#hash').fill(sha);
      await page.locator('#receiver button').click();
      await page.locator('#result').waitFor();
      if (diagnostic) await page.locator('#curl-view').selectOption('wrist');
      else await page.locator('#focus button[value="left"]').click();
      const panel = page.locator(diagnostic ? '#preview-panel' : '#interactive');
      const slider = diagnostic ? '#frames' : '#scrub';
      const canvas = await page.locator('canvas').elementHandle();
      const screenshot = async label => {
        await canvas.evaluate(node => node.scrollIntoView({block:'center',inline:'center'}));
        await canvas.screenshot({path:join(out,[name,width,label].join('-')+'.png')});
        const sample = await page.evaluate(async () => {
          const pixels = await window.drawn;
          const raw = window.lastPixels;
          const pose = (window.exerciseReview ?? window.curlReview).snapshot().pose;
          const video = document.querySelector('video');
          const frame = document.createElement('canvas');
          frame.width = video.videoWidth;
          frame.height = video.videoHeight;
          const ctx = frame.getContext('2d');
          ctx.drawImage(video,0,0);
          const hash = async data => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),
            v => v.toString(16).padStart(2,'0')).join('');
          const movie = await hash(ctx.getImageData(0,0,frame.width,frame.height).data);
          const joints = await hash(new TextEncoder().encode(JSON.stringify(pose.joints ?? pose.dumbbell)));
          const delta = {channels:0,max:0};
          window.reference ??= raw;
          for (let i = 0; i < raw.length; i++) {
            const diff = Math.abs(raw[i]-window.reference[i]);
            if (!diff) continue;
            delta.channels++;
            if (diff > delta.max) {
              delta.max = diff;
              delta.first = [Math.floor(i/4)%pixels.w,Math.floor(i/(4*pixels.w)),i%4,window.reference[i],raw[i]];
            }
          }
          return {pixels,movie,joints,delta,camera:pose.camera,target:pose.target};
        });
        assert.ok(sample.pixels?.w > 50 && sample.pixels.h > 50);
        return sample;
      };
      await atPeak(page,slider);
      row.frame = await screenshot('before');
      row.repeated = await settled(page,slider);
      row.before = await state(page);
      assert.equal(row.before.zip,sha);
      assert.equal(row.before.camera,diagnostic ? 'wrist' : 'left');
      assert.ok(row.before.live.Buffer && row.before.live.Texture && row.before.live.VertexArray);
      page.on('request', request => {
        if (request.url().startsWith(origin + '/api/')) report.errors.push('Unexpected request ' + request.url());
      });
      for (const mode of ['paused','playing','seek']) {
        const cycle = {mode};
        row.cycles.push(cycle);
        if (mode === 'playing') await page.locator('video').evaluate(video => video.play());
        await interrupt(canvas,false);
        cycle.lost = await state(page);
        assert.ok(await panel.isHidden());
        assert.equal(cycle.lost.pose,null);
        assert.match(cycle.lost.status,/3D (preview )?unavailable/);
        for (const k of ['Buffer','Texture','VertexArray','Program','Framebuffer','Renderbuffer'])
          assert.equal(cycle.lost.live[k],0,k);
        for (const k of ['ImageBitmap','ObjectURL']) assert.equal(cycle.lost.live[k],row.before.live[k]);
        assert.ok(await page.locator('video').isVisible());
        if (mode === 'playing') {
          assert.ok(cycle.lost.playing);
          await page.waitForFunction(start => Math.abs(document.querySelector('video').currentTime - start) > .1,cycle.lost.time);
          cycle.advanced = await state(page);
          assert.ok(cycle.advanced.playing && cycle.advanced.pose === null);
        } else if (mode === 'seek') {
          await page.locator(slider).press('Home');
          await page.waitForFunction(() => !document.querySelector('video').seeking && document.querySelector('video').currentTime < .001);
          const download = page.waitForEvent('download');
          await page.locator('#archive').click();
          cycle.download = hash(await readFile(await (await download).path()));
          assert.equal(cycle.download,sha);
        }
        await interrupt(canvas,true);
        await panel.waitFor();
        cycle.restored = await state(page);
        assert.ok(await page.evaluate(() => !!window.drawn));
        assert.equal(cycle.restored.zip,sha);
        assert.equal(cycle.restored.camera,row.before.camera);
        assert.equal(cycle.restored.playing,mode === 'playing');
        if (mode === 'paused') assert.equal(cycle.restored.pose,row.before.pose);
        if (mode === 'seek') assert.equal(cycle.restored.pose,0);
        if (mode === 'playing') {
          await page.waitForFunction(() => {
            const movie = document.querySelector('video');
            const pose = (window.exerciseReview ?? window.curlReview).snapshot().pose;
            return !movie.paused && Math.abs(pose.time - movie.currentTime) < .08;
          });
        }
        if (mode !== 'paused') await atPeak(page,slider);
        cycle.frame = await screenshot(mode);
        assert.equal(cycle.frame.movie,row.frame.movie);
        assert.equal(cycle.frame.joints,row.frame.joints);
        cycle.repeated = await settled(page,slider);
        assert.equal(cycle.repeated.at(-1),row.repeated.at(-1));
        cycle.returned = await state(page);
        // Some shadow programs compile only when both implements are in
        // view. Warm the original camera sequence before comparing counts.
        if (diagnostic) {
          await page.locator('#curl-view').selectOption('front');
          await page.locator('#curl-view').selectOption('wrist');
        } else {
          await page.locator('#reset').click();
          await page.locator('#focus button[value="left"]').click();
        }
        cycle.warm = await page.evaluate(() => ({...live}));
        assert.deepEqual(cycle.warm,row.before.live);
        assert.equal(await canvas.evaluate(c => c === document.querySelector('canvas')),true);
      }
      row.totals = await page.evaluate(() => resourceTotals);
      for (const [k,count] of Object.entries(row.before.live)) {
        const {created,released,invalidated} = row.totals;
        assert.equal(created[k]-released[k]-invalidated[k],count,k);
      }
      assert.equal(row.totals.invalidated.Buffer,3 * row.before.live.Buffer);
      await page.close();
    }
  }
  const cycles = report.reviews.flatMap(row => row.cycles);
  report.recovery = {checked:cycles.length, recording:'PASS', joints:'PASS', resources:'PASS',
    settledFramebuffer:'PASS', firstDrawDifferences:cycles.filter(c => c.frame.delta.channels).length};
  for (const row of report.reviews)
    for (const cycle of row.cycles)
      assert.deepEqual(cycle.frame.pixels,row.frame.pixels,[row.name,row.width,cycle.mode].join(' '));
});
