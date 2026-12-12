// Count real allocations on one uninterrupted canvas, including failed rechecks.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';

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
    await page.evaluate(() => {
      const create = window.createImageBitmap;
      window.createImageBitmap = async (...args) => {
        window.createImageBitmap = create;
        const bitmap = await create(...args);
        await new Promise(resolve => { window.resumeImage = resolve; });
        return bitmap;
      };
    });
    await page.locator('[data-appearance="supported"]').click();
    await page.waitForFunction(() => !!window.resumeImage);
    await choose('relaxed');
    await page.evaluate(() => { resumeImage(); delete window.resumeImage; });
    await page.waitForFunction(() => live.ImageBitmap === 2 && live.ObjectURL === 1);
    await inspect('relaxed');
    await shot('relaxed');
    await choose('original');
    await inspect('original');
    await choose('skin');
    await inspect('skin');
    for (let i=0; i<12; ++i) {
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
    // Exercise teardown before closing Chromium, while the counters are readable.
    record.teardown = await page.evaluate(() => {
      window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:false}));
      return {...live};
    });
    for (const key of ['Buffer','VertexArray','ImageBitmap','ObjectURL','Framebuffer','Renderbuffer'])
      assert.equal(record.teardown[key],0,key);
    await page.close();
  }
});
