// Run on an installed squat proof and two genuine downloaded ZIPs. Faults
// change browser responses only. The measured files stay untouched.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney,trackResources} from './capture_evidence.mjs';
import {holdImage,interrupt,checkTeardown} from './preview_lifecycle_checks.mjs';

const [out, counterbalance, other] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const model = '1d8627330bf8adf70d9ab67a2344f8258b0370d127474b6ce528b1d7fe5f7eaa';
async function ready(page, id = 'clothed') {
  await page.waitForFunction(id => {
    const mode = document.querySelector('#athlete-mode:enabled');
    return mode && ((mode.value === id && window.athleteReview?.snapshot()) ||
      (document.querySelector('#athlete').open && !document.querySelector('#athlete-retry').hidden));
  },id);
  assert.equal(await page.locator('#athlete-mode').inputValue(),id,await page.innerText('#athlete-status'));
  assert.ok(await page.evaluate(() => window.athleteReview?.snapshot()),await page.innerText('#athlete-status'));
}

async function reopen(page, file) {
  const sha = hash(await readFile(file));
  if (!await page.locator('#import').evaluate(node => node.open)) await page.click('#import summary');
  await page.setInputFiles('#file',file);
  await page.fill('#hash',sha);
  await page.click('#receiver button');
  await page.waitForFunction(sha => window.exerciseReview?.snapshot().archive === sha,sha);
  return sha;
}

async function faults(page, row) {
  row.refused = [];
  const mode = page.locator('#athlete-mode');
  const cases = [
    ['apparel-v11-proof/manifest.json'], ['apparel-v11-proof/v11-native.json'],
    ['apparel-v11-proof/geometry.json'], ['apparel-v11-proof/quality.json'],
    ['apparel-v11-proof/screens.json'], ['apparel-v11-proof/v11.glb.gltf.json'],
    ['apparel-v11-proof/coverage.json'], ['apparel-v11-proof/openings.json'], ['apparel-v11-proof/witness.json'],
    ['graphite-v3/graphite.glb','before'], ['graphite-v3/provenance.json','before'],
    ['apparel-v11/provenance.json'], ['apparel-v11/ATTRIBUTION.md'],
    ['apparel-v11/licenses/MPFB-ASSETS-CC0.md'], ['apparel-v11/apparel.glb'],
    ['squat-counterbalance.json'], ['squat-technical.glb'],
    ['graphite-v1/graphite.glb','before'],
    ['apparel-v11/apparel.glb','none','wrist-distal-cycle011/geometry.json']
  ];
  for (const [file, expected = 'gray', second] of cases) {
    const damaged = [file,second].filter(Boolean).map(path => '**/' + path);
    for (const url of damaged) await page.route(url,async route => {
      const response = await route.fetch();
      const body = await response.body();
      body[body.length-1] ^= 1;
      await route.fulfill({response,body});
    });
    await page.click(row.refused.length ? '#athlete-retry' : '#athlete-open');
    await page.locator('#athlete-retry').waitFor();
    const status = await page.innerText('#athlete-status');
    assert.match(status,/NOT VERIFIED/);
    assert.equal(await page.locator('#athlete-view canvas,#athlete-tools a[href]').count(),0);
    assert.equal(await mode.locator('option[value="clothed"]').count(),0);
    assert.equal(await page.locator('#athlete-fallback').isVisible(),expected !== 'none');
    const choices = await mode.locator('option').evaluateAll(nodes => nodes.map(n => n.value));
    assert.equal(choices[0] ?? 'none',expected);
    row.refused.push({damaged,choices,status});
    for (const url of damaged) await page.unroute(url);
  }
  // A valid GLB with an undecodable tee must also be withheld.
  await page.evaluate(() => {
    const create = window.createImageBitmap;
    window.createImageBitmap = async (blob,...rest) => {
      if (blob.size !== 179879) return create(blob,...rest);
      window.createImageBitmap = create;
      throw Error('Injected tee decode failure');
    };
  });
  await page.click('#athlete-retry');
  await page.locator('#athlete-fallback').waitFor();
  row.decode = await page.innerText('#athlete-status');
  assert.match(row.decode,/NOT VERIFIED.*textures/);
  assert.equal(await page.locator('#athlete-view canvas,#athlete-mode option[value="clothed"]').count(),0);
  await page.waitForFunction(() => Object.values(live).every(n => n === 0));
  // Even a resolved, correctly sized bitmap can lack the owner's artwork.
  await page.evaluate(() => {
    const create = window.createImageBitmap;
    window.createImageBitmap = async (blob,...rest) => {
      if (blob.size !== 179879) return create(blob,...rest);
      window.createImageBitmap = create;
      return create(new ImageData(2048,1024));
    };
  });
  await page.click('#athlete-retry');
  await page.locator('#athlete-fallback').waitFor();
  row.substitution = await page.innerText('#athlete-status');
  assert.match(row.substitution,/NOT VERIFIED.*decoded shirt albedo/);
  assert.equal(await page.locator('#athlete-view canvas,#athlete-mode option[value="clothed"]').count(),0);
  await page.waitForFunction(() => Object.values(live).every(n => n === 0));
  await page.locator('#athlete').screenshot({path:join(out,'fallback-' + row.width + '.png')});
  await page.click('#athlete-fallback');
  await ready(page,'gray');
  await page.click('#athlete-return');
}

await studioJourney(out, async ({browser,origin,report}) => {
  report.views = [];
  for (const width of [960,320]) {
    const row = {width, frames:[]};
    report.views.push(row);
    const page = await browser.newPage({viewport:{width,height:width===320 ? 700 : 900}});
    page.on('pageerror', error => report.errors.push(error.message));
    page.on('console', msg => {
      if (/WebGL: INVALID_|does not belong to this context/.test(msg.text())) report.errors.push(msg.text());
    });
    page.on('request',req => {
      if (/\/(work|api\/exercise-runs)\//.test(req.url())) report.errors.push(req.url());
    });
    await page.addInitScript(trackResources);
    await page.goto(origin + '/studio/exercise_studio.html');
    await page.locator('#generate:enabled').waitFor();
    await page.screenshot({path:join(out,'settings-' + width + '.png'),fullPage:true});
    await faults(page,row);
    await page.click('#athlete-open');
    await ready(page);
    const live = () => page.evaluate(() => ({...window.live}));
    const baseline = await live();
    const canvas = page.locator('#athlete-view canvas');
    for (let i=0; i<3; i++) {
      await page.click('#athlete-cameras [value="back-print"]');
      await page.click('#athlete-detail');
      await page.click('#athlete-unlit');
      const before = await page.evaluate(() => athleteReview.snapshot());
      await interrupt(canvas,false);
      await interrupt(canvas,true);
      assert.deepEqual(await page.evaluate(() => athleteReview.snapshot()),before);
      assert.equal(await page.locator('#athlete-unlit').getAttribute('aria-pressed'),'true');
      if (i===1) await page.click('#athlete-unlit');
      for (const choice of ['gray','clothed']) {
        await page.selectOption('#athlete-mode',choice);
        await ready(page,choice);
        assert.ok(await page.locator('#athlete-print').isHidden());
      }
      assert.deepEqual(await live(),baseline);
    }
    row.recovered = await live();
    await page.click('#athlete-return');
    await page.waitForFunction(() => Object.values(live).every(n => n === 0));
    row.other = await reopen(page,other);
    assert.ok(await page.locator('#athlete-compare').isHidden());
    row.archive = await reopen(page,counterbalance);
    await page.locator('#athlete-compare').waitFor();
    const original = await live();
    const snapshot = () => page.evaluate(() => exerciseReview.snapshot());
    for (const [focus,index] of [['body',37],['left',60],['right',119]]) {
      await page.locator('#focus [value="' + focus + '"]').click();
      await page.locator('#scrub').evaluate((s,n) => {
        s.value = n;
        s.dispatchEvent(new Event('input'));
      },index);
      const before = await snapshot();
      const links = () => page.locator('#result a[download]').evaluateAll(nodes => nodes.map(n => n.href));
      const saved = await links();
      await page.click('#athlete-compare');
      await ready(page);
      const pose = await page.evaluate(() => athleteReview.snapshot());
      assert.equal(pose.model,model);
      assert.equal(pose.focus,focus === 'body' ? before.camera : focus);
      assert.equal(pose.time,index / 30);
      assert.equal(pose.time,before.pose.time);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      assert.equal(await page.locator('#athlete-match').isVisible(),true);
      await page.locator('#athlete').screenshot({path:join(out,focus+'-'+width+'.png')});
      await page.click('#athlete-next');
      await page.click('#athlete-return');
      await page.waitForFunction(n => live.Buffer === n,original.Buffer);
      const after = await snapshot();
      assert.equal(after.archive,row.archive);
      assert.deepEqual(after.pose,before.pose);
      assert.deepEqual(await links(),saved);
      assert.deepEqual(await live(),original);
      row.frames.push({index,focus:pose.focus,seconds:pose.time,model:pose.model,recording:before.video});
    }
    // Enter from live playback too. Capture the actual displayed frame at
    // the click, before network and decode time can advance the recording.
    await page.click('#play');
    await page.waitForFunction(() => !document.querySelector('video').paused &&
      exerciseReview.snapshot().pose.time > .2 && exerciseReview.snapshot().pose.time < 3);
    const playing = await page.evaluate(() => {
      const before = exerciseReview.snapshot().pose;
      document.querySelector('#athlete-compare').click();
      return before;
    });
    await ready(page);
    row.frozen = await page.evaluate(() => ({
      paused:document.querySelector('video').paused,
      time:athleteReview.snapshot().time,
      focus:athleteReview.snapshot().focus
    }));
    assert.deepEqual(row.frozen,{paused:true,time:playing.time,focus:playing.focus});
    await page.click('#athlete-return');
    assert.deepEqual((await snapshot()).pose,playing);
    assert.deepEqual(await live(),original);
    const resume = await holdImage(page, () => page.click('#athlete-compare'));
    row.teardown = await checkTeardown(page,resume);
    assert.equal(await page.locator('canvas,#athlete a[href]').count(),0);
    await page.close();
  }
});
