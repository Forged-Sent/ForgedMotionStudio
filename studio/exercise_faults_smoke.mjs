// Real loopback request failures, stale polling, and the three independently reissued curl packages.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney} from './capture_evidence.mjs';

const [outDir, controls] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const zip = process.env.FMS_CURL_REVIEW_ZIP;
const expected = process.env.FMS_CURL_REVIEW_SHA256;
assert.equal(hash(await readFile(zip)), expected);
const faults = [['stale','trusted'], ['index','index'], ['pose','authored']];
await studioJourney(outDir, async ({out, origin, browser, report}) => {
  report.refused = [];
  report.receiver = [];
  for (const width of [960,320]) {
    const page = await browser.newPage({viewport:{width,height:920}});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.goto(origin + '/studio/exercise_studio.html');
    await page.locator('#editor').waitFor();
    const catalog = await (await page.request.get(origin + '/api/exercises')).json();
    const [squat,carry,curl,planned] = catalog.variations;
    const route = origin + '/api/exercise-runs';
    const payload = (row, parameters) => ({schema:catalog.request_schema, variation_id:row.variation_id,
      parameters, equipment:row.equipment, capability_sha256:row.capability_sha256});
    const valid = payload(squat, {duration_s:3,arm_path:'low-arm'});
    if (width === 960) {
      for (const [label,data] of [
        ['unknown', {...valid, variation_id:'unknown'}], ['equipment', {...valid, equipment:{dumbbell:2}}],
        ['arm path', payload(squat, {duration_s:3,arm_path:'high-bar'})],
        ['squat time', payload(squat, {duration_s:2,arm_path:'low-arm'})],
        ['stride time', payload(carry, {duration_s:3})], ['curl',payload(curl,{})], ['planned',payload(planned,{})],
        ['promotion',{...valid, engineering:'PASS'}], ['stale capability',{...valid, capability_sha256:'0'.repeat(64)}],
        ['path',{...valid, out:'../work'}],
      ]) {
        const reply = await page.request.post(route, {headers:{Origin:origin}, data});
        assert.equal(reply.status(),400);
        const body = await reply.json();
        assert.equal(body.run, undefined);
        report.refused.push({label, error:body.error});
      }
      assert.equal((await page.request.get(route + '/' + '0'.repeat(32))).status(),404);
      assert.equal((await page.request.post(route, {headers:{Origin:'http://localhost'},data:valid})).status(),403);
      assert.equal((await page.request.post(origin + '/api/animation-builds', {headers:{Origin:origin},
        data:{variation:curl.variation_id,duration_s:2}})).status(),400);
    }

    // Substitute a foreign job on the first poll. This must never be a download.
    const queued = {schema:'fms-exercise-run/1',run:'1'.repeat(32),request:valid,state:'queued',stage:'Waiting'};
    await page.route(route, r => r.fulfill({status:202,json:queued}));
    await page.route(route + '/' + queued.run, r => r.fulfill({json:{...queued,state:'ready',run:'2'.repeat(32)}}));
    await page.locator('#generate').click();
    await page.locator('#status').filter({hasText:'different exercise run'}).waitFor();
    assert.equal(await page.locator('#result').isVisible(),false);
    assert.ok(await page.locator('#generate').isEnabled());
    report.refused.push({width, label:'stale result',error:await page.locator('#status').textContent()});
    await page.locator('#variations button[value="' + curl.variation_id + '"]').click();
    await page.locator('#diagnostic').click();
    await page.waitForURL('**/studio/curl_review.html');
    async function select(path, sha, allowed) {
      await page.locator('#review-file').setInputFiles(path);
      await page.locator('#review-sha').fill(sha);
      const response = page.waitForResponse(r => r.url().endsWith('/api/animation-reviews/curl'));
      await page.getByRole('button',{name:'Open package'}).click();
      const reply = await response;
      assert.equal(reply.status(),allowed ? 200 : 400);
      await page.waitForFunction(() => !document.querySelector('#receiver button').disabled);
      const status = await page.locator('#status').innerText();
      assert.equal(await page.locator('#result').isVisible(),allowed);
      assert.equal(await page.evaluate(() => !!window.curlReview),allowed);
      return status;
    }
    const opened = await select(zip,expected,true);
    assert.match(opened,/Engineering BLOCKED/);
    for (const [name,reason] of faults) {
      const path = join(controls,name+'.zip');
      const sha = hash(await readFile(path));
      const status = await select(path,sha,false);
      assert.match(status,new RegExp('NOT VERIFIED.*' + reason));
      assert.equal(await page.locator('canvas').count(),0);
      report.receiver.push({width,name,sha,status});
      await page.screenshot({path:join(out, name+'-'+width+'.png'),fullPage:true});
    }
    assert.match(await select(zip,expected,true),/integrity PASS.*Engineering BLOCKED/);
    await page.getByRole('link',{name:'Exercise Studio'}).click();
    await page.locator('#diagnostic').waitFor();
    assert.ok(await page.locator('#generate').isHidden());
    await page.close();
  }
});
