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
  muscle:'d8adfbb7fb20b83e89972f16fd7c912e46495fed9c62b8d617992476bde42acc',
  before:'60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c',
};
const route = '/studio/exercise_studio.html?athlete=back-print&fit='+revision+'&frame=48#air-squat';

await studioJourney(process.argv[2], async ({browser,origin,out,report}) => {
  report.route = route;
  report.views = [];
  for (const width of [960,320]) {
    const page = await browser.newPage({viewport:{width,height:1060}});
    page.on('pageerror', e => report.errors.push(e.message));
    page.on('console', m => {
      if (/WebGL: INVALID_|does not belong to this context/.test(m.text())) report.errors.push(m.text());
    });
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
      assert.equal(await page.evaluate(()=>window.athleteReview.appearance),id);
      assert.equal(Object.keys(state.joints).length,163);
      return state;
    };
    // Old v1 may be slow or absent. Neither the outfit nor the muscle
    // overlay should need this optional dependency of the wrist comparison.
    const old = '**/realistic-athlete/v1/athlete.glb';
    let resume;
    const hold = new Promise(resolve=>{ resume=resolve; });
    await page.route(old, async r=>{ await hold; await r.continue(); });
    await page.goto(origin+route);
    const start = await ready('fit');
    assert.equal(start.focus,'back-print');
    assert.equal(start.time,2);
    await mode.locator('option[value="muscle"]').waitFor({state:'attached'});
    assert.equal(await mode.locator('option[value="before"]').count(),0);
    resume();
    await mode.locator('option[value="before"]').waitFor({state:'attached'});
    await page.unroute(old);
    await mode.locator('option[value="clothed"]').waitFor({state:'attached'});
    assert.deepEqual(await mode.locator('option').evaluateAll(a=>a.map(o=>o.value)),Object.keys(models));
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    const row = {width,changes:[],refused:[]};
    report.views.push(row);
    await page.locator('#athlete').screenshot({path:join(out,'fit-'+width+'.png')});
    const canvas = page.locator('#athlete-view canvas');
    await canvas.evaluate(c=>{window.originalCanvas=c;});
    const live = () => page.evaluate(()=>({...window.live}));
    const baseline = {fit:await live()};
    // Compare before any context loss. Invalidating a context at teardown
    // can hide leaked objects during ordinary switches on a live canvas.
    for (let round=0;round<4;round++) {
      await page.click('#athlete-cameras [value="back-print"]');
      await page.click('#athlete-detail');
      await page.click('#athlete-unlit');
      for (const id of ['clothed','fit','gray','muscle','before','fit']) {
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
        } else {
          assert.equal(state.focus,'rear');
          assert.equal(await page.locator('#athlete-print').isVisible(),false);
          assert.equal(await page.locator('#athlete-measurements').getAttribute('href'),null);
        }
        if (id==='muscle' && !round) {
          row.overlay = await canvas.evaluate(async canvas=>{
            const THREE=await import('three');
            const {sha256}=await import('./review/packet.js');
            const proto=THREE.SkinnedMesh.prototype, original=proto.onAfterRender;
            const own=Object.hasOwn(proto,'onAfterRender');
            let paint;
            proto.onAfterRender=function(renderer,scene,camera,geo,material,...args) {
              if(renderer.domElement===canvas && material.name==='Muscle overlay' &&
                  material.vertexColors && !material.map) paint=geo.attributes.color;
              original.call(this,renderer,scene,camera,geo,material,...args);
            };
            try { document.querySelector('#athlete-time').dispatchEvent(new Event('input')); }
            finally { if(own)proto.onAfterRender=original;else delete proto.onAfterRender; }
            return {vertices:paint.count,sha:await sha256(paint.array)};
          });
          assert.equal(row.overlay.vertices,70325);
          assert.equal(row.overlay.sha,'e54812d4223057473fb46130dd323604221b5bd8b088cd81992d7a8b9450a643');
          await page.locator('#athlete').screenshot({path:join(out,'muscle-'+width+'.png')});
        }
        const resources = await live();
        assert.equal(resources.ImageBitmap,dressed ? 4 : id==='muscle' ? 0 : 2);
        assert.equal(resources.ObjectURL,0);
        assert.ok(await canvas.evaluate(c=>c===window.originalCanvas && !c.getContext('webgl2').isContextLost()));
        baseline[id] ??= resources;
        assert.deepEqual(resources,baseline[id],id+' round '+round);
        row.changes.push({round,id,model:state.model,focus:state.focus,resources});
      }
    }
    row.uninterrupted = await page.evaluate(()=>window.resourceTotals);
    assert.ok(Object.values(row.uninterrupted.invalidated).every(n=>n===0));
    assert.ok(row.uninterrupted.created.Buffer > baseline.fit.Buffer);
    assert.ok(row.uninterrupted.released.Texture > 0);
    await mode.selectOption('muscle');
    const muscle = await ready('muscle');
    await interrupt(canvas,false);
    await interrupt(canvas,true);
    assert.deepEqual(await ready('muscle'),muscle);
    await mode.selectOption('fit');
    await ready('fit');
    assert.deepEqual(await live(),baseline.fit);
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
