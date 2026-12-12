// Count real allocations on one uninterrupted canvas, including failed rechecks.
import assert from 'node:assert/strict';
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
      window.fms?.ready && fms.appearance === name && !document.querySelector('#status').textContent.startsWith('Loading'), name);
    await ready('skin');
    await page.evaluate(() => { fms.pause(); fms.view('side'); fms.seek(1.288888931274414); });
    const canvas = await page.locator('canvas').elementHandle();
    const record = {width, returns:[]};
    report.views.push(record);
    const shot = name => canvas.screenshot({path:join(out, name + '-' + width + '.png')});
    await shot('skin');
    // Fail after uploading the replacement's geometry, with the old player
    // paused. The old selection and all its buffers must still be available.
    const baseline = await canvas.evaluate(c => {
      const gl = c.getContext('webgl2');
      const draw = gl.drawElements;
      gl.drawElements = function(...args) {
        gl.drawElements = draw;
        draw.apply(this,args);
        throw Error('interrupted first render');
      };
      return {...live};
    });
    await page.locator('[data-appearance="supported"]').click();
    await page.locator('#status').filter({hasText:'interrupted first render'}).waitFor();
    assert.equal(await page.evaluate(() => fms.appearance), 'skin');
    record.afterFailure = await page.evaluate(() => ({...live}));
    assert.deepEqual(record.afterFailure, baseline);
    assert.ok(await page.locator('#appearance-files').isVisible());
    const choose = async name => {
      await page.locator('[data-appearance="' + name + '"]').click();
      await ready(name);
      assert.equal(await canvas.evaluate(c => c.isConnected), true);
      const times = await page.evaluate(() => fms.trackTimes());
      assert.ok(times.length && times.every(t => Math.abs(t-1.288888931274414) < 1e-6));
    };
    for (let i=0; i<8; ++i) {
      await choose('supported');
      if (!i) {
        record.supported = await page.evaluate(() => fms.modelSha256);
        await shot('wrist');
        const path = '**/wrist-distal-cycle011/review.json';
        await page.route(path, route => route.fulfill({status:404}));
        await page.locator('[data-appearance="supported"]').click();
        await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
        assert.ok(await page.locator('#appearance-files').isHidden());
        assert.equal(await page.evaluate(() => live.ObjectURL), 0);
        await page.unroute(path);
        await choose('supported');
        assert.ok(await page.locator('#appearance-files').isVisible());
        record.recovered = true;
      }
      await choose('skin');
      record.returns.push(await page.evaluate(() => ({...live})));
    }
    record.skin = await page.evaluate(() => fms.modelSha256);
    assert.ok(record.returns[0].Buffer > 0 && record.returns[0].Texture > 0 && record.returns[0].VertexArray > 0);
    for (const current of record.returns) assert.deepEqual(current, record.returns[0]);
    await page.close();
  }
});
