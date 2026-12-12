// Count real allocations on one uninterrupted canvas, including failed rechecks.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown, holdImage, interrupt} from './preview_lifecycle_checks.mjs';

// Prove that the counters would catch retained GL objects. Defer one round
// trip's deletes, check the handles with the driver, then actually free them.
async function withheldDeletes(canvas, choose, liveNow, baseline) {
  await canvas.evaluate(c => {
    const gl = c.getContext('webgl2'), held = [];
    const kinds = ['Buffer','Texture','VertexArray'];
    for (const kind of kinds) {
      gl['delete'+kind] = handle => { if (handle) held.push({kind,handle}); };
    }
    window.releaseHeld = () => {
      for (const kind of kinds) delete gl['delete'+kind];
      const counts = {Buffer:0, Texture:0, VertexArray:0};
      for (const {kind,handle} of held) {
        if (!gl['is'+kind](handle)) throw Error('Expected live ' + kind);
        counts[kind]++;
        gl['delete'+kind](handle);
      }
      delete window.releaseHeld;
      return counts;
    };
  });
  await choose('supported');
  await choose('skin');
  const held = await liveNow();
  const confirmed = await canvas.evaluate(() => window.releaseHeld());
  for (const [key,n] of Object.entries(confirmed)) {
    assert.ok(n > 0);
    assert.equal(held[key]-baseline[key],n,key);
  }
  const released = await liveNow();
  assert.deepEqual(released,baseline);
  return {held,confirmed,released};
}

await studioJourney(process.argv[2], async ({out, browser, origin, report}) => {
  report.views = [];
  for (const width of [960, 320]) {
    const page = await browser.newPage({viewport:{width,height:920}});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.addInitScript(trackResources);
    await page.goto(origin + '/studio/?fixture=athlete-appearance');
    const ready = name => page.waitForFunction(name =>
      window.fms?.ready && fms.appearance === name && !/Loading|NOT VERIFIED/.test(document.querySelector('#status').textContent), name);
    await ready('skin');
    await page.evaluate(() => { fms.pause(); fms.view('side'); fms.seek(1.288888931274414); });
    const canvas = await page.locator('canvas').elementHandle();
    const record = {width, returns:[], faults:[], modes:{}};
    report.views.push(record);
    const shot = async name => createHash('sha256').update(await canvas.screenshot({
      path:join(out, name + '-' + width + '.png')})).digest('hex');
    const liveNow = () => page.evaluate(() => ({...live}));
    const inspect = async name => {
      const state = await page.evaluate(async () => {
        const bytes = await (await fetch(document.querySelector('#appearance-files [download]').href)).arrayBuffer();
        const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        return {hash:fms.modelSha256, appearance:fms.appearance, time:fms.trackTimes()[0],
          wrist:fms.positions().wristR, download:Array.from(digest, n=>n.toString(16).padStart(2,'0')).join(''),
          live:{...live}};
      });
      assert.equal(state.appearance,name);
      assert.equal(state.download,state.hash);
      assert.equal(state.live.ImageBitmap,name === 'original' ? 0 : 2);
      assert.equal(state.live.ObjectURL,1);
      assert.equal(state.time,1.288888931274414);
      assert.ok(state.wrist?.length === 3);
      if (record.modes[name]) assert.deepEqual(state,record.modes[name]);
      else record.modes[name] = state;
    };
    await inspect('skin');
    record.skinPixels = await shot('skin');
    const baseline = await liveNow();
    const rejected = async reason => {
      await page.locator('[data-appearance="supported"]').click();
      await page.locator('#status').filter({hasText:reason}).waitFor();
      const status = await page.locator('#status').textContent();
      assert.match(status,/NOT VERIFIED.*Still showing athlete skin/);
      assert.ok(await page.locator('#appearance-files').isVisible());
      assert.equal(await page.locator('[data-appearance="skin"]').getAttribute('aria-pressed'),'true');
      await inspect('skin');
      record.faults.push({status,live:await liveNow()});
    };
    // A GLB can resolve with a missing map. Reject either failed image,
    // close the successful sibling, and preserve the old scene and link.
    for (const index of [1,2]) {
      await page.evaluate(index => {
        const create = window.createImageBitmap;
        window.createImageBitmap = (...args) => {
          if (--index) return create(...args);
          window.createImageBitmap = create;
          return Promise.reject(Error('interrupted image decode'));
        };
      }, index);
      await rejected('Could not decode');
    }
    await page.evaluate(() => {
      const create = URL.createObjectURL;
      URL.createObjectURL = blob => {
        if (blob.type !== 'model/gltf-binary') return create(blob);
        URL.createObjectURL = create;
        throw Error('interrupted download allocation');
      };
    });
    await rejected('interrupted download allocation');
    // Fail after uploading the replacement's geometry, with the old player
    // paused. The old selection and all its buffers must still be available.
    await canvas.evaluate(c => {
      const gl = c.getContext('webgl2');
      const draw = gl.drawElements;
      gl.drawElements = function(...args) {
        gl.drawElements = draw;
        draw.apply(this,args);
        throw Error('interrupted first render');
      };
    });
    await rejected('interrupted first render');
    record.afterFailure = await liveNow();
    assert.deepEqual(record.afterFailure, baseline);
    assert.equal(await shot('rollback'),record.skinPixels);
    const choose = async name => {
      await page.locator('[data-appearance="' + name + '"]').click();
      await ready(name);
      assert.equal(await canvas.evaluate(c => c.isConnected && c === document.querySelector('canvas') &&
        !c.getContext('webgl2').isContextLost()), true);
      const times = await page.evaluate(() => fms.trackTimes());
      assert.ok(times.length && times.every(t => Math.abs(t-1.288888931274414) < 1e-6));
    };
    // Leave a real GLB half decoded, switch to another view, then let the
    // abandoned parse finish. Its two bitmaps must be closed.
    const startWrist = () => page.locator('[data-appearance="supported"]').click();
    const resumeImage = await holdImage(page, startWrist);
    await choose('relaxed');
    await resumeImage();
    await page.waitForFunction(() => live.ImageBitmap === 2 && live.ObjectURL === 1);
    await inspect('relaxed');
    await shot('relaxed');
    await choose('original');
    await inspect('original');
    await choose('skin');
    await inspect('skin');
    for (let i=0; i<24; ++i) {
      await choose('supported');
      await inspect('supported');
      if (!i) {
        record.supported = await page.evaluate(() => fms.modelSha256);
        record.wristPixels = await shot('wrist');
        assert.notEqual(record.wristPixels,record.skinPixels);
        const path = '**/wrist-distal-cycle011/review.json';
        await page.route(path, route => route.fulfill({status:404}));
        await page.locator('[data-appearance="supported"]').click();
        await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
        assert.ok(await page.locator('#appearance-files').isHidden());
        assert.equal(await page.locator('#appearance-files [download]').getAttribute('href'),null);
        assert.equal(await page.evaluate(() => live.ObjectURL), 0);
        await page.unroute(path);
        await choose('supported');
        assert.ok(await page.locator('#appearance-files').isVisible());
        record.recovered = true;
      }
      if (i % 3 === 2) {
        await choose('relaxed');
        await inspect('relaxed');
        await choose('original');
        await inspect('original');
      }
      await choose('skin');
      record.returns.push(await liveNow());
      assert.deepEqual(record.returns.at(-1),baseline);
    }
    record.skin = await page.evaluate(() => fms.modelSha256);
    assert.ok(record.returns[0].Buffer > 0 && record.returns[0].Texture > 0 && record.returns[0].VertexArray > 0);
    assert.equal(await shot('final'),record.skinPixels);
    record.totals = await page.evaluate(() => resourceTotals);
    for (const key of ['Buffer','Texture','VertexArray','ImageBitmap','ObjectURL']) {
      assert.ok(record.totals.released[key] >= record.returns.length);
      assert.equal(record.totals.created[key]-record.totals.released[key],baseline[key]);
    }
    assert.ok(Object.values(record.totals.invalidated).every(n => n === 0));
    record.negative = await withheldDeletes(canvas,choose,liveNow,baseline);

    // A suspended document can return with the same selection. Only a
    // permanent departure is allowed to dispose of the renderer.
    await page.evaluate(() => {
      for (const event of ['pagehide','pageshow'])
        window.dispatchEvent(new PageTransitionEvent(event,{persisted:true}));
    });
    await inspect('skin');
    const finish = await holdImage(page,startWrist);
    await interrupt(canvas,false);
    await finish();
    await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
    record.interrupted = await page.evaluate(() => ({
      ready:fms.ready, appearance:fms.appearance, status:document.querySelector('#status').textContent,
      live:{...live}, disabled:[...document.querySelectorAll('[data-appearance],#play,#scrub')].every(b=>b.disabled),
    }));
    assert.match(record.interrupted.status,/3D interrupted/);
    assert.equal(record.interrupted.appearance,'skin');
    assert.equal(record.interrupted.ready,false);
    assert.ok(record.interrupted.disabled && await page.locator('#renderer-status').isVisible());
    assert.deepEqual(record.interrupted.live,{...Object.fromEntries(Object.keys(baseline).map(k=>[k,0])),
      ObjectURL:1,ImageBitmap:2});
    await interrupt(canvas,true);
    await inspect('skin');
    assert.ok(await page.locator('#renderer-status').isHidden());
    record.restoredPixels = await shot('restored');
    assert.equal(record.restoredPixels,record.skinPixels);
    await choose('supported');
    await inspect('supported');
    assert.equal(await shot('retried'),record.wristPixels);
    await page.locator('#play').click();
    await page.waitForFunction(() => fms.trackTimes()[0] > 1.34);
    await interrupt(canvas,false);
    record.paused = await page.evaluate(() => fms.trackTimes()[0]);
    assert.equal(await page.locator('#play').textContent(),'Play');
    await interrupt(canvas,true);
    await page.waitForFunction(t => Math.abs(fms.trackTimes()[0]-t) > .04,record.paused);
    record.resumed = await page.evaluate(() => { fms.pause(); return fms.trackTimes()[0]; });
    await page.evaluate(() => fms.seek(1.288888931274414));
    await inspect('supported');
    await choose('skin');
    await inspect('skin');
    record.afterLoss = await page.evaluate(() => resourceTotals);
    assert.equal(record.afterLoss.invalidated.Buffer,2*baseline.Buffer);
    const closed = await checkTeardown(page,await holdImage(page,startWrist));
    record.teardown = closed.live;
    record.finalTotals = closed.totals;
    await page.close();
  }
});
