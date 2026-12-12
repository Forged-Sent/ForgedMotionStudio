// Reopen two actual downloaded reviews repeatedly on a single page and renderer.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {studioJourney, trackResources} from './capture_evidence.mjs';

const [outDir, squatZip, carryZip] = process.argv.slice(2);
const packages = new Map([['air-squat',squatZip],['farmers-carry-two-dumbbells',carryZip]]);
const checksums = new Map();
for (const [id,path] of packages) checksums.set(id,createHash('sha256').update(await readFile(path)).digest('hex'));

await studioJourney(outDir, async ({origin,browser,report}) => {
  report.views = [];
  for (const width of [320,960]) {
    const page = await browser.newPage({viewport:{width,height:920}});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.addInitScript(trackResources);
    await page.goto(origin + '/studio/exercise_studio.html');
    let canvas;
    const results = {width, cycles:[]};
    report.views.push(results);
    for (let i=0; i<4; ++i) {
      const cycle = {};
      results.cycles.push(cycle);
      for (const [id,path] of packages) {
        await page.locator('#variations button[value="' + id + '"]').click();
        assert.ok(await page.locator('#result').isHidden());
        assert.equal(await page.evaluate(() => live.ObjectURL), 0);
        await page.locator('#import summary').click();
        await page.locator('#file').setInputFiles(path);
        await page.locator('#hash').fill(checksums.get(id));
        await page.locator('#receiver button').click();
        await page.waitForFunction(() => window.exerciseReview || document.querySelector('#status').textContent.startsWith('NOT VERIFIED'));
        assert.match(await page.locator('#status').textContent(), /files verified/);
        canvas ??= await page.locator('canvas').elementHandle();
        assert.ok(await canvas.evaluate(c => c.isConnected && c.width > 50));
        const state = await page.evaluate(() => exerciseReview.snapshot());
        assert.equal(state.variation,id);
        assert.equal(state.archive,checksums.get(id));
        cycle[id] = await page.evaluate(() => ({...live}));
        assert.ok(cycle[id].Buffer && cycle[id].Texture && cycle[id].VertexArray);
        assert.deepEqual(cycle[id],results.cycles[0][id]);
      }
    }
    await page.locator('#variations button[value="high-bar-barbell-back-squat"]').click();
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
    assert.ok(await page.locator('#result').isHidden());
    await page.close();
  }
});
