// Exercise an opt-in comparison without switching the ordinary v11 default.
import assert from 'node:assert/strict';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown, interrupt} from './preview_lifecycle_checks.mjs';

const revision = process.argv[3] ?? 'v13';
const studies = {
  v13:'a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7',
  v14:'4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6',
  v15:'e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd',
  v16:'ee38a48ad3036c3cd7331f117fb259f7f8d740a4b3a588418716ddd9f6610fbb'
};
assert.ok(Object.hasOwn(studies,revision));
const models = {
  fit:studies[revision],
  clothed:'1d8627330bf8adf70d9ab67a2344f8258b0370d127474b6ce528b1d7fe5f7eaa',
  gray:'d8adfbb7fb20b83e89972f16fd7c912e46495fed9c62b8d617992476bde42acc',
  before:'60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c',
};
const route = '/studio/exercise_studio.html?athlete=back-print&fit='+revision+'&frame=48#air-squat';

await studioJourney(process.argv[2], async ({browser,origin,out,report}) => {
  report.route = route;
  report.views = [];
  for (const width of [960,320]) {
    const page = await browser.newPage({viewport:{width,height:1060}});
    page.on('pageerror', e => report.errors.push(e.message));
    await page.addInitScript(trackResources);
    const mode = page.locator('#athlete-mode');
    const snapshot = () => page.evaluate(()=>window.athleteReview.snapshot());
    const ready = async id => {
      await page.waitForFunction(id => {
        const mode = document.querySelector('#athlete-mode:enabled');
        return mode && ((mode.value === id && window.athleteReview) ||
          document.querySelector('#athlete-status').textContent.includes('NOT VERIFIED'));
      },id);
      assert.equal(await mode.inputValue(),id,await page.innerText('#athlete-status'));
      const state = await snapshot();
      assert.equal(state.model,models[id]);
      assert.equal(Object.keys(state.joints).length,163);
      return state;
    };
    await page.goto(origin+route);
    const start = await ready('fit');
    assert.equal(start.focus,'back-print');
    assert.equal(start.time,2);
    assert.deepEqual(await mode.locator('option').evaluateAll(a=>a.map(o=>o.value)),Object.keys(models));
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    const row = {width,changes:[],refused:[]};
    report.views.push(row);
    await page.locator('#athlete').screenshot({path:join(out,'fit-'+width+'.png')});
    await page.click('#athlete-detail');
    await page.click('#athlete-unlit');
    for (const id of ['clothed','fit','gray','before','fit','clothed','fit']) {
      await mode.selectOption(id);
      const state = await ready(id);
      assert.deepEqual(state.joints,start.joints);
      assert.equal(state.time,2);
      const dressed = id==='clothed' || id==='fit';
      assert.equal(await page.locator('#athlete-owner').isVisible(),dressed);
      if (dressed) {
        const version = id==='fit' ? revision : 'v11';
        const proof = await page.locator('#athlete-measurements').getAttribute('href');
        assert.ok(proof.endsWith('apparel-'+version+'-proof/geometry.json'));
      }
      row.changes.push({id,model:state.model,focus:state.focus});
    }
    const canvas = page.locator('#athlete-view canvas');
    await interrupt(canvas,false);
    await interrupt(canvas,true);
    await ready('fit');
    await page.click('#athlete-play');
    await page.waitForFunction(()=>window.athleteReview.snapshot().time>3.5);
    await page.waitForFunction(()=>window.athleteReview.snapshot().time<.8);
    await page.click('#athlete-play');
    row.wrapped = (await snapshot()).time;
    assert.ok(row.wrapped < 1.5);

    // Only the in-browser response is changed. A rejected candidate must
    // leave the older verified clothing available before any skin debug.
    const checks = ['bind-'+revision+'.json','prints.json','native.json'];
    if (revision==='v14') checks.push('panel.json','corners.json');
    if (revision==='v15') checks.push('paired.json','corners.json');
    if (revision==='v16') checks.push('profile.json','corners.json');
    const folder = 'apparel-'+revision;
    for (const file of [...checks.map(name=>folder+'-proof/'+name),folder+'/apparel.glb']) {
      const pattern = '**/'+file;
      await page.route(pattern,r=>r.fulfill({status:200,body:'corrupt'}));
      await page.click('#athlete-return');
      await page.click('#athlete-open');
      await page.locator('#athlete-fallback').waitFor({state:'visible',timeout:10000});
      assert.match(await page.innerText('#athlete-status'),/NOT VERIFIED/);
      assert.equal(await canvas.count(),0);
      assert.equal(await mode.locator('option[value="fit"]').count(),0);
      assert.equal(await mode.inputValue(),'clothed');
      await page.click('#athlete-fallback');
      await ready('clothed');
      row.refused.push(file);
      await page.unroute(pattern);
    }
    row.teardown = await checkTeardown(page);
    await page.close();
  }
});
