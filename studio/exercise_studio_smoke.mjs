// Run against the real builders. Arguments: new evidence directory, optional width, variation and arm path.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {readFile} from 'node:fs/promises';
import {studioJourney} from './capture_evidence.mjs';

const [directory, onlyWidth, onlyVariation, arm] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const squat = 'air-squat', carry = 'farmers-carry-two-dumbbells';
const curl = 'standing-single-arm-dumbbell-supinated-biceps-curl';
const planned = 'high-bar-barbell-back-squat';
if (!directory || onlyWidth && !['320','960'].includes(onlyWidth) || onlyVariation && ![squat,carry].includes(onlyVariation)
    || arm && (onlyVariation !== squat || !['low-arm','counterbalance'].includes(arm)))
  throw Error('Use a new directory and optionally 960 or 320 followed by the variation ID');

async function snapshot(page, frame) {
  await page.locator('#scrub').evaluate((input, value) => {
    input.value = value;
    input.dispatchEvent(new Event('input', {bubbles:true}));
  }, frame);
  await page.waitForFunction(frame => {
    const video = document.querySelector('video');
    const state = window.exerciseReview.snapshot();
    const time = frame * state.parameters.duration_s / (Number(document.querySelector('#scrub').max)+1);
    return !video.seeking && video.readyState >= 2 && Math.abs(state.mediaTime-time) < .001 &&
      Math.abs(state.pose.time-time) < .00001 && Object.keys(state.pose.joints).length >= 163;
  }, frame);
  return page.evaluate(() => window.exerciseReview.snapshot());
}

async function waitForResult(page) {
  await page.waitForFunction(() => window.exerciseReview ||
    document.querySelector('#status').textContent.startsWith('NOT VERIFIED'), null, {timeout:45*60_000});
  const message = await page.locator('#status').textContent();
  assert.match(message, /ZIP and preview files verified/);
  await page.waitForFunction(() => document.querySelector('canvas')?.width > 50);
}

async function download(page, link, path) {
  const pending = page.waitForEvent('download');
  await page.locator('#' + link).click();
  const file = await pending;
  await file.saveAs(path);
  return hash(await readFile(path));
}

await studioJourney(directory, async ({out, browser, origin, report}) => {
  report.runs = [];
  for (const width of onlyWidth ? [Number(onlyWidth)] : [960,320]) {
    const page = await browser.newPage({viewport:{width,height:940},acceptDownloads:true});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.goto(origin + '/studio/');
    const received = page.waitForResponse(r => r.url() === origin + '/api/exercises');
    await page.getByRole('link', {name:'Exercise Studio', exact:true}).click();
    const catalog = await (await received).json();
    assert.equal(catalog.schema, 'fms-exercise-catalog/1');
    report.catalog ??= catalog;
    assert.deepEqual(catalog, report.catalog);
    await page.locator('#editor').waitFor();
    const choose = id => page.locator('#variations button[value="' + id + '"]').click();
    const shot = name => page.screenshot({path:join(out, name + '-' + width + '.png'), fullPage:true});
    const fits = async () => assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    await fits();
    await shot('studio');
    for (const variation of [planned,curl]) {
      await choose(variation);
      assert.ok(await page.locator('#generate').isHidden());
      assert.equal(await page.locator('#diagnostic').isVisible(), variation === curl);
      assert.equal(await page.locator('#gate').innerText().then(s => s.toUpperCase()),
        variation === curl ? 'GENERATION BLOCKED' : 'PENDING');
      await fits();
      await shot(variation === curl ? 'curl' : 'pending');
    }
    for (const variation of onlyVariation ? [onlyVariation] : [squat,carry]) {
      await choose(variation);
      const isSquat = variation === squat;
      const settings = isSquat ? {duration_s:width===960?3:4, arm_path:arm || (width===960?'counterbalance':'low-arm')}
        : {duration_s:width===960?1.6:2};
      const id = (isSquat ? 'squat' : 'carry') + '-' + width;
      const run = {width, variation, settings, stages:[], poses:[]};
      run.submissions = 0;
      const track = req => { if (req.method() === 'POST' && req.url() === origin + '/api/exercise-runs') run.submissions++; };
      page.on('request',track);
      report.runs.push(run);
      for (const [name,value] of Object.entries(settings))
        await page.locator('input[name="' + name + '"][value="' + value + '"]').check();
      const response = page.waitForResponse(r => r.url() === origin + '/api/exercise-runs');
      await page.locator('#generate').click();
      const initial = await response;
      assert.equal(initial.status(), 202);
      const job = await initial.json();
      run.id = job.run;
      const row = catalog.variations.find(item => item.variation_id === variation);
      assert.equal(job.schema, catalog.run_schema);
      assert.deepEqual(job.request, {schema:catalog.request_schema, variation_id:variation,
        equipment:row.equipment, parameters:settings, capability_sha256:row.capability_sha256});
      console.log(id, job.run);
      assert.deepEqual(job.request.parameters, settings);
      assert.ok(await page.locator('#generate').isDisabled());
      assert.ok(await page.locator('#variations button').first().isDisabled());
      const progress = async response => {
        if (!response.url().endsWith('/api/exercise-runs/' + job.run)) return;
        const state = await response.json();
        if (run.stages.at(-1) !== state.stage) {
          console.log(id, state.stage);
          run.stages.push(state.stage);
        }
        if (state.state === 'ready') run.result = state.review;
      };
      await shot(id + '-building');
      await page.locator('#resume').waitFor();
      await page.reload();
      await page.locator('#resume').waitFor();
      await shot(id + '-return');
      page.on('response', progress);
      await page.locator('#resume').click();
      await page.locator('#progress').waitFor();
      assert.ok(await page.locator('#generate').isDisabled());
      await waitForResult(page);
      page.off('response', progress);
      assert.ok(run.stages.length >= 2 && run.result);
      assert.equal(run.result.schema, catalog.review_schema);
      assert.equal(run.result.capability_sha256, row.capability_sha256);
      assert.equal(run.result.run, job.run);
      assert.deepEqual(run.result.parameters, settings);
      assert.equal(run.result.public_ready, false);
      if (!isSquat) assert.match(await page.locator('#verdict').textContent(), /BLOCKED/);
      await fits();
      const last = Number(await page.locator('#scrub').getAttribute('max'));
      assert.equal(last + 1, settings.duration_s * (isSquat ? 30 : 25));
      const frames = [0, (last+1)/2, last];
      const poses = [];
      for (const frame of frames) {
        const state = await snapshot(page, frame);
        assert.equal(state.archive, run.result.archive_sha256);
        assert.deepEqual(state.parameters, settings);
        if (!isSquat) assert.ok(state.pose.joints['Dumbbell.R'] && state.pose.joints['Dumbbell.L']);
        poses.push(state);
        if (frame === frames[1]) {
          await shot(id + '-preview');
          await page.locator('canvas').screenshot({path:join(out,id+'-3d.png')});
          await page.locator('video').screenshot({path:join(out,id+'-video.png')});
        }
      }
      assert.notDeepEqual(poses[0].pose.joints, poses[1].pose.joints);
      await page.locator('video').evaluate(v => v.play());
      await page.waitForFunction(() => {const s=exerciseReview.snapshot();return s.mediaTime>.15 && s.mediaTime<.7 && Math.abs(s.pose.time-s.mediaTime)<.08;});
      await page.locator('video').evaluate(v => v.pause());
      const path = join(out, id + '.zip');
      const sha = await download(page, 'archive', path);
      assert.equal(sha, run.result.archive_sha256);
      run.downloads = {archive:sha};
      for (const [name, ext] of [['glb','glb'],['video','mp4'],['poster','png']]) {
        const actual = await download(page, name, join(out,id+'.'+ext));
        assert.equal(actual, (run.result.members[name] ?? run.result.poster).sha256);
        run.downloads[name] = actual;
      }
      await page.locator('#import summary').click();
      await page.locator('#file').setInputFiles(path);
      await page.locator('#hash').fill('0'.repeat(64));
      await page.locator('#receiver button').click();
      await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
      assert.ok(await page.locator('#result').isHidden());
      assert.equal(await page.evaluate(() => typeof window.exerciseReview), 'undefined');
      run.denied = await page.locator('#status').textContent();
      await page.locator('#hash').fill(sha);
      await page.locator('#receiver button').click();
      await waitForResult(page);
      for (const [i, frame] of frames.entries()) {
        const saved = await snapshot(page, frame);
        assert.equal(saved.archive, sha);
        const errors = Object.entries(poses[i].pose.joints).map(([name,p]) =>
          Math.hypot(...p.map((x,k) => x-saved.pose.joints[name][k])));
        assert.ok(Math.max(...errors) < .00001);
        run.poses.push({frame, media:saved.mediaTime, time:saved.pose.time, joints:errors.length,
          maximum_m:Math.max(...errors), wrist:saved.pose.joints['wrist.R']});
      }
      await page.locator('#proof summary').click();
      await fits();
      await shot(id + '-reopened');
      run.reopened = sha;
      await choose(planned);
      assert.ok(await page.locator('#resume').isHidden());
      await choose(variation);
      await page.locator('#resume').click();
      await waitForResult(page);
      const resumed = await snapshot(page, frames[1]);
      assert.deepEqual(resumed.parameters, settings);
      assert.equal(resumed.archive, sha);
      run.returned = resumed.archive;
      assert.equal(run.submissions,1);
      page.off('request',track);
      console.log('Reopened', sha);
    }
    await page.close();
  }
});
