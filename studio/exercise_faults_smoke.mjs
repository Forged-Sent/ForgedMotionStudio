// Real loopback request failures, stale polling, and the three independently reissued curl packages.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney} from './capture_evidence.mjs';

const [outDir, controls, shortSquat, carryZip] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const zip = process.env.FMS_CURL_REVIEW_ZIP;
const expected = process.env.FMS_CURL_REVIEW_SHA256;
assert.equal(hash(await readFile(zip)), expected);
const faults = [['stale','trusted'], ['index','index'], ['pose','authored']];

// Issue a consistent new hash, so a refusal cannot be attributed to a
// checksum error. No real build is submitted with the substituted catalog.
function reissue(catalog, {capability_sha256, ...row}) {
  const sorted = (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(key => [key,value[key]])) : value;
  const raw = JSON.stringify([catalog.schema,catalog.request_schema,row],sorted);
  return {...row,capability_sha256:hash(raw)};
}

async function sourceFaults(page, origin, squat, carry, width, report) {
  const url = origin + '/api/exercises/' + squat.variation_id + '/sources';
  const original = await (await page.request.get(url)).json();
  const [low,counter] = original.checks;
  const unavailable = {...counter,state:'unavailable',input_count:0,inputs_sha256:null,problem:'counterbalance'};
  const choose = key => page.locator('#variations button[value="' + key + '"]').click();
  const button = page.locator('#generate');
  const state = text => page.locator('#source-state[data-state="' + text + '"]').waitFor();
  const built = req => {
    if (req.url().includes('/api/exercise-runs')) report.errors.push('Unexpected job during input checks');
  };
  page.on('request',built);
  for (const [label,changes] of [
    ['foreign sources',{variation_id:carry.variation_id}],
    ['unrecognized build tool',{missing_tools:['../private']}],
    ['duplicate build tool',{missing_tools:['blender','blender']}],
    ['wrong source revision',{capability_sha256:carry.capability_sha256}],
    ['duplicate input check',{checks:[low,low]}],
    ['missing input digest',{checks:[{...low,inputs_sha256:null},counter]}],
    ['invented source approval',{checks:[{...low,state:'PASS'},counter]}],
    ['foreign recovery group',{checks:[low,{...unavailable,problem:'grip'}]}],
    ['untrusted recovery text',{checks:[low,{...unavailable,problem:'../private'}]}],
    ['contradictory source check',{checks:[{...low,problem:'contact'},counter]}]
  ]) {
    await page.route(url,r => r.fulfill({json:{...original,...changes}}));
    await choose(squat.variation_id);
    await state('unavailable');
    assert.ok(await button.isDisabled());
    await page.locator('#builder').evaluate(form => form.requestSubmit());
    assert.ok(await page.locator('#result').isHidden());
    report.refused.push({width,label,error:await page.locator('#source-state').innerText()});
    await page.unroute(url);
  }
  await page.route(url,r => r.fulfill({json:{...original,checks:[low,unavailable]}}));
  await choose(squat.variation_id);
  await state('checked');
  assert.ok(await button.isEnabled());
  await page.locator('input[value="counterbalance"]').check();
  await state('unavailable');
  assert.ok(await button.isDisabled());
  assert.ok(await page.locator('#import summary').isVisible());
  await page.locator('#recovery summary').click();
  assert.match(await page.locator('#recovery-step').innerText(),/bodyweight-counterbalance/);
  await page.locator('#use-low-arm').click();
  assert.ok(await page.locator('input[value="low-arm"]').isChecked());
  assert.ok(await button.isEnabled());
  assert.ok(await page.locator('#recovery').isHidden());
  await page.locator('input[value="counterbalance"]').check();
  await page.unroute(url);
  await page.locator('#recheck').click();
  await state('checked');
  assert.ok(await button.isEnabled());
  assert.ok(await page.locator('input[value="counterbalance"]').isChecked());
  // Return a valid but late response after switching to a non-builder.
  let finish;
  const slow = new Promise(resolve => { finish = resolve; });
  await page.route(url,async r => { await slow; await r.fulfill({json:original}); });
  const started = page.waitForRequest(url);
  await choose(squat.variation_id);
  await started;
  await state('pending');
  assert.ok(await button.isDisabled());
  await choose('high-bar-barbell-back-squat');
  const received = page.waitForResponse(url);
  finish();
  await (await received).finished();
  await page.unroute(url);
  assert.ok(await button.isHidden());
  assert.ok(await button.isDisabled());
  await choose(squat.variation_id);
  await state('checked');
  assert.ok(await page.locator('input[value="counterbalance"]').isChecked());
  await page.locator('input[value="low-arm"]').check();
  page.off('request',built);
  (report.sourceRecovery ??= []).push({width,retry:true,lateResponseIgnored:true});
}

async function settingsFaults(page, origin, valid, width, report) {
  const raw = JSON.stringify(valid);
  const file = page.locator('#settings-file');
  let posts = 0;
  const track = request => {
    if (request.url() === origin + '/api/exercise-runs' && request.method() === 'POST') ++posts;
  };
  page.on('request',track);
  await page.locator('#settings summary').click();
  for (const [label,body] of [
    ['duplicate variation',raw.replace('{','{"variation_id":"air-squat",')],
    ['changed revision',raw.replace(valid.capability_sha256,'0'.repeat(64))],
    ['overclaimed approval',JSON.stringify({...valid,public_ready:true})],
    ['unrecognized path',JSON.stringify({...valid,path:'../other'})],
    ['wrong equipment',JSON.stringify({...valid,equipment:{dumbbell:2}})],
  ]) {
    const reply = page.waitForResponse(r => r.url() === origin + '/api/exercise-requests');
    await file.setInputFiles({name:'settings.json',mimeType:'application/json',buffer:Buffer.from(body)});
    assert.equal((await reply).status(),400);
    await page.waitForFunction(() => !document.querySelector('#settings-file').disabled &&
      document.querySelector('#status').textContent.startsWith('NOT VERIFIED'));
    assert.ok(await page.locator('#result').isHidden());
    assert.equal(await page.locator('#archive').getAttribute('href'),null);
    assert.equal(new URL(page.url()).hash,'#' + valid.variation_id);
    report.refused.push({width,label:'settings ' + label,error:await page.locator('#status').textContent()});
  }
  assert.equal(posts,0);
  page.off('request',track);
  await page.locator('#settings summary').click();
}

async function cameraFaults(page, studio, squat, carry, report, width) {
  const sha = hash(await readFile(shortSquat));
  const carryHash = hash(await readFile(carryZip));
  const address = (id,digest,camera,index) => studio + '#' + [id,'zip',digest,camera,index].join('/');
  const submit = async path => {
    await page.locator('#file').setInputFiles(path);
    await page.locator('#receiver button').click();
  };
  const denied = async label => {
    await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
    assert.ok(await page.locator('#result').isHidden());
    assert.equal(await page.locator('#archive').getAttribute('href'),null);
    assert.equal(await page.locator('#frame-link').getAttribute('href'),null);
    assert.equal(await page.locator('#checksum').getAttribute('href'),null);
    assert.ok(await page.locator('#rebuild').isHidden());
    assert.equal(await page.locator('#save-comparison').getAttribute('href'),null);
    assert.equal(await page.evaluate(() => !!window.exerciseReview),false);
    report.refused.push({width,label,error:await page.locator('#status').textContent()});
  };
  for (const [camera, frame, file, reason] of [['front',20,shortSquat,'missing camera'],
    ['side',90,shortSquat,'past the three-second recording'],['side',21,carryZip,'wrong linked ZIP']]) {
    await page.goto(address(squat.variation_id,sha,camera,frame));
    await page.locator('#linked').filter({hasText:(frame/30).toFixed(3)}).waitFor();
    assert.ok(await page.locator('#generate').isHidden());
    await submit(file);
    await denied(reason);
  }
  const url = address(carry.variation_id,carryHash,'front',14);
  await page.goto(url);
  await page.locator('#linked').filter({hasText:'0.560'}).waitFor();
  await submit(carryZip);
  await page.waitForFunction(() => window.exerciseReview?.snapshot().camera === 'front');
  assert.match(await page.locator('#verdict').textContent(),/BLOCKED/);
  assert.ok(await page.locator('#rebuild').isHidden());
  // Obtain an independent copy of the real receiver response. The Chromium
  // inspector can evict bodies of requests with a large binary upload.
  const origin = new URL(studio).origin;
  const response = await page.request.post(origin+'/api/exercise-reviews', {
    data:await readFile(carryZip), headers:{Origin:origin,'Content-Type':'application/zip',
      'X-Exercise-Variation':carry.variation_id,'X-Review-SHA256':carryHash}
  });
  assert.equal(response.status(),200);
  const checked = await response.json();
  const alt = checked.alternate;
  for (const [label, change] of [
    ['stale camera hash',{archive_sha256:sha}],
    ['swapped camera',{camera:'side'}],
    ['same MP4 twice',{video:checked.members.video}],
    ['wrong front offset',{video:{...alt.video,start:alt.video.start+1}}],
    ['foreign camera URL',{download:'/outputs/other.zip'}],
  ]) {
    await page.route('**/api/exercise-reviews', route => route.fulfill({json:{...checked, alternate:{...alt,...change}}}));
    await submit(carryZip);
    await denied(label);
    await page.unroute('**/api/exercise-reviews');
  }
  await page.locator('#leave-link').click();
  await page.locator('#import summary').click();
  await page.locator('#hash').fill(carryHash);
  await submit(carryZip);
  await page.locator('#result').waitFor();
  await page.locator('#source-match:not([data-state="pending"])').waitFor();
  if (await page.locator('#rebuild').isVisible()) {
    // Even with a real verified baseline, the server must acknowledge its
    // input pin on every poll. Never give the simulated worker a result.
    const url = origin + '/api/exercise-runs';
    const run = 'e'.repeat(32);
    let queued;
    await page.route(url, async route => {
      const request = route.request();
      const pin = await request.headerValue('X-Exercise-Inputs-SHA256');
      assert.match(pin,/^[a-f0-9]{64}$/);
      queued = {schema:'fms-exercise-run/1',run,request:request.postDataJSON(),
        inputs_sha256:pin,state:'queued',stage:'Waiting'};
      await route.fulfill({status:202,json:queued});
    });
    await page.route(url+'/'+run, route => route.fulfill({json:{...queued,inputs_sha256:'0'.repeat(64)}}));
    await page.locator('#rebuild').click();
    await denied('rebuild input changed on poll');
    await page.unroute(url);
    await page.unroute(url+'/'+run);
    await page.locator('#hash').fill(carryHash);
    await submit(carryZip);
    await page.locator('#result').waitFor();
  }
  await page.locator('#hash').fill(sha);
  assert.ok(await page.locator('#result').isHidden());
  assert.equal(await page.locator('#video').getAttribute('href'),null);
  // A different exercise, a list or a path cannot supply an expected
  // checksum. These controls must fail locally before any upload.
  const line = carryHash + '  ' + carry.variation_id + '-' + carryHash.slice(0,12) + '-both.zip';
  const pin = text => page.locator('#checksum-file').setInputFiles({
    name:'saved.sha256',mimeType:'text/plain',buffer:Buffer.from(text)
  });
  const unexpected = request => {
    if (request.url().endsWith('/api/exercise-reviews')) report.errors.push('Unrequested ZIP verification');
  };
  page.on('request',unexpected);
  for (const [label,bad] of [['wrong exercise checksum',line.replace(carry.variation_id,squat.variation_id)],
    ['two checksums',line+'\n'+line],['path in checksum',line.replace('  ','  ../')],
    ['oversized checksum',line.padEnd(257)]]) {
    await page.locator('#hash').fill(sha);
    await pin(bad);
    await denied(label);
    assert.equal(await page.locator('#hash').inputValue(),'');
  }
  await pin(line);
  await page.locator('#status').filter({hasText:'Expected checksum loaded'}).waitFor();
  assert.equal(await page.locator('#hash').inputValue(),carryHash);
  page.off('request',unexpected);
  // Change a byte in the verified recording in memory. A newly supplied
  // outer checksum must not repair the broken member either.
  const changed = await readFile(carryZip);
  changed[alt.video.start + Math.floor(alt.video.bytes/2)] ^= 1;
  for (const [label,expected] of [['changed ZIP',carryHash],['changed ZIP with new checksum',hash(changed)]]) {
    await page.locator('#hash').fill(expected);
    const response = page.waitForResponse(r => r.url().endsWith('/api/exercise-reviews'));
    await submit({name:'changed.zip',mimeType:'application/zip',buffer:changed});
    assert.equal((await response).status(),400);
    await denied(label);
  }
}

await studioJourney(outDir, async ({out, origin, browser, report}) => {
  report.refused = [];
  report.receiver = [];
  report.loadFailures = [];
  for (const width of [960,320]) {
    const page = await browser.newPage({viewport:{width,height:920}});
    page.on('pageerror', error => report.errors.push(error.message));
    page.on('requestfailed', r => report.loadFailures.push({width,url:r.url(),error:r.failure()?.errorText}));
    await page.goto(origin + '/studio/exercise_studio.html');
    await page.locator('#editor').waitFor();
    const catalog = await (await page.request.get(origin + '/api/exercises')).json();
    const [squat,carry,curl,planned] = catalog.variations;
    const route = origin + '/api/exercise-runs';
    const lookup = origin + '/api/exercises';
    const payload = (row, parameters) => ({schema:catalog.request_schema, variation_id:row.variation_id,
      parameters, equipment:row.equipment, capability_sha256:row.capability_sha256});
    const valid = payload(squat, {duration_s:3,arm_path:'low-arm'});
    if (width === 960) {
      report.lookups = [];
      for (const row of catalog.variations) {
        const url = lookup + '/' + row.variation_id;
        const reply = await page.request.get(url);
        assert.equal(reply.status(),200);
        assert.equal(reply.headers()['cache-control'],'no-store');
        assert.deepEqual(await reply.json(),row);
        const head = await page.request.head(url);
        assert.equal(head.status(),200);
        assert.equal(head.headers()['content-length'],reply.headers()['content-length']);
        assert.equal((await page.request.post(url, {headers:{Origin:origin},data:valid})).status(),404);
        const urlSources = url + '/sources';
        const sources = await page.request.get(urlSources);
        const code = row.action === 'generate' ? 200 : 404;
        assert.equal(sources.status(),code);
        assert.equal(sources.headers()['cache-control'],'no-store');
        assert.equal((await page.request.head(urlSources)).status(),code);
        assert.equal((await page.request.post(urlSources, {headers:{Origin:origin},data:valid})).status(),404);
        assert.equal((await page.request.get(urlSources + '?state=checked')).status(),400);
        const inputs = await sources.json();
        if (code === 200) {
          assert.equal(inputs.variation_id,row.variation_id);
          assert.equal(inputs.capability_sha256,row.capability_sha256);
          assert.ok(inputs.checks.every(c => c.state === 'checked' && c.input_count > 0));
        }
        report.lookups.push({id:row.variation_id,action:row.action,revision:row.capability_sha256,code,inputs});
      }
      assert.equal((await page.request.post(lookup, {headers:{Origin:origin},data:valid})).status(),404);
      const counter = report.lookups.find(r => r.id === squat.variation_id).inputs.checks
        .find(c => c.arm_path === 'counterbalance');
      for (const [label,endpoint,data,pin] of [
        ['invalid input fingerprint',route,valid,'PASS'],
        ['stale build inputs',route,valid,'0'.repeat(64)],
        ['counterbalance inputs on low arm',route,valid,counter.inputs_sha256],
        ['squat inputs on carry',route,payload(carry,{duration_s:2}),counter.inputs_sha256],
        ['pin on legacy build',origin+'/api/squat-builds',{variation:squat.variation_id,duration_s:3},counter.inputs_sha256],
        ['pin on settings',origin+'/api/exercise-requests',valid,counter.inputs_sha256]
      ]) {
        const reply = await page.request.post(endpoint,{headers:{Origin:origin,'X-Exercise-Inputs-SHA256':pin},data});
        assert.equal(reply.status(),400);
        const body = await reply.json();
        assert.equal(body.run,undefined);
        report.refused.push({label,error:body.error});
      }
      for (const [suffix,status] of [['/unknown',404],['/air-squat/extra',404],['/air-squat%2f..',404],
        ['?action=generate',400],['/' + planned.variation_id + '?engineering=PASS',400]])
        assert.equal((await page.request.get(lookup + suffix)).status(),status);
      for (const [label,data] of [
        ['unknown', {...valid, variation_id:'unknown'}], ['equipment', {...valid, equipment:{dumbbell:2}}],
        ['arm path', payload(squat, {duration_s:3,arm_path:'high-bar'})],
        ['squat time', payload(squat, {duration_s:2,arm_path:'low-arm'})],
        ['stride time', payload(carry, {duration_s:3})], ['curl',payload(curl,{})], ['planned',payload(planned,{})],
        ['promotion',{...valid, engineering:'PASS'}], ['stale capability',{...valid, capability_sha256:'0'.repeat(64)}],
        ['path',{...valid, out:'../work'}], ['action',{...payload(curl,{}), action:'generate'}],
        ['planned with squat fingerprint',{...valid, variation_id:planned.variation_id}],
        ['query status',{...valid, public_ready:true}], ['extra parameter',payload(carry,{duration_s:2, count:2})],
        ['wrong type',payload(squat,{duration_s:'3',arm_path:'low-arm'})],
        ['unknown rig',{...valid,rig:'unverified'}], ['client run',{...valid,run:'3'.repeat(32)}],
        ['substituted equipment',{...payload(carry,{duration_s:1.6}),equipment:{barbell:1}}],
      ]) {
        const reply = await page.request.post(route, {headers:{Origin:origin}, data});
        assert.equal(reply.status(),400);
        const body = await reply.json();
        assert.equal(body.run, undefined);
        report.refused.push({label, error:body.error});
      }
      assert.equal((await page.request.get(route + '/' + '0'.repeat(32))).status(),404);
      assert.equal((await page.request.get(route + '/' + '0'.repeat(32) + '?state=ready')).status(),400);
      const raw = JSON.stringify(valid).replace('{','{"variation_id":"high-bar-barbell-back-squat",');
      assert.equal((await page.request.post(route, {headers:{Origin:origin,'Content-Type':'application/json'},data:raw})).status(),400);
      for (const endpoint of ['/api/exercise-requests','/api/exercise-runs','/api/animation-builds']) {
        const request = endpoint === '/api/animation-builds' ? {variation:carry.variation_id,duration_s:1.6} :
          payload(carry,{duration_s:1.6});
        for (const token of ['1.6000000000000001','1.9999999999999999']) {
          const data = JSON.stringify(request).replace('1.6',token);
          const response = await page.request.post(origin+endpoint, {headers:{Origin:origin,'Content-Type':'application/json'},data});
          assert.equal(response.status(),400);
          const body = await response.json();
          assert.equal(body.run,undefined);
          assert.match(body.error,/exact supported duration_s/);
          report.refused.push({label:endpoint+' '+token,error:body.error});
        }
      }
      assert.equal((await page.request.post(route, {headers:{Origin:'http://localhost'},data:valid})).status(),403);
      assert.equal((await page.request.post(origin + '/api/animation-builds', {headers:{Origin:origin},
        data:{variation:curl.variation_id,duration_s:2}})).status(),400);
    }

    // A corrupted catalog must never create even a transient Generate control.
    const studio = origin + '/studio/exercise_studio.html';
    for (const [row,override] of [[planned,{action:'generate'}],[curl,{action:'generate'}],
      [carry,{public_ready:true}],[squat,{parameters:{}}],
      [planned,reissue(catalog,{...squat,variation_id:planned.variation_id,display_name:planned.display_name})],
      [curl,reissue(catalog,{...carry,variation_id:curl.variation_id,display_name:curl.display_name})],
      [squat,reissue(catalog,{...squat,status:'PASS'})],
      [carry,reissue(catalog,{...carry,equipment:{barbell:1}})],
      [carry,reissue(catalog,{...carry,parameters:{duration_s:{...carry.parameters.duration_s,choices:[1.6,2,3]}}})]]) {
      const corrupt = {...catalog,variations:catalog.variations.map(item => item === row ? {...item,...override} : item)};
      await page.route(lookup, r => r.fulfill({json:corrupt}));
      await page.reload();
      await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
      assert.equal(await page.locator('#variations button').count(), 0);
      assert.ok(await page.locator('#generate').isHidden());
      report.refused.push({width,label:(override.capability_sha256 ? 'reissued ' : 'corrupt ') + row.variation_id,
        revision:override.capability_sha256,error:await page.locator('#status').textContent()});
      await page.unroute(lookup);
    }
    await page.goto(studio + '#not-an-exercise');
    await page.reload();
    await page.locator('#status').filter({hasText:'Unknown exercise'}).waitFor();
    assert.ok(await page.locator('#generate').isHidden());
    await page.locator('#variations button[value="' + squat.variation_id + '"]').click();
    await sourceFaults(page,origin,squat,carry,width,report);
    await settingsFaults(page,origin,valid,width,report);

    // Substitute a foreign job on the first poll. This must never be a download.
    const sourcePath = origin + '/api/exercises/' + squat.variation_id + '/sources';
    const checked = await (await page.request.get(sourcePath)).json();
    const pin = checked.checks.find(c => c.arm_path === valid.parameters.arm_path).inputs_sha256;
    const queued = {schema:'fms-exercise-run/1',run:'1'.repeat(32),request:valid,state:'queued',stage:'Waiting',inputs_sha256:pin};
    for (const [label,change] of [['ignored input pin',{inputs_sha256:undefined}],['old ready job',{state:'ready'}]]) {
      await page.route(route, r => r.fulfill({status:202,json:{...queued,...change}}));
      const posted = page.waitForRequest(route);
      await page.locator('#generate').click();
      assert.equal(await (await posted).headerValue('X-Exercise-Inputs-SHA256'),pin);
      await page.locator('#status').filter({hasText:'different exercise run'}).waitFor();
      assert.ok(await page.locator('#result').isHidden());
      assert.ok(await page.locator('#resume').isHidden());
      report.refused.push({width,label,error:await page.locator('#status').textContent()});
      await page.unroute(route);
    }
    // Simulate a failed attempt after a tool disappears while a job waits.
    // It must never become a saved review.
    await page.route(route, r => r.fulfill({status:202,json:queued}));
    await page.route(sourcePath,r => r.fulfill({json:{...checked,missing_tools:['blender']}}));
    await page.route(route + '/' + queued.run, r => r.fulfill({json:{...queued,state:'failed',stage:'Worker stopped'}}));
    await page.locator('#generate').click();
    await page.locator('#status').filter({hasText:'NOT VERIFIED. Worker stopped'}).waitFor();
    assert.match(await page.locator('#source-state').innerText(),/records checked.*Missing build tools.*Blender/);
    for (const id of ['result','resume','recent','use-low-arm']) assert.ok(await page.locator('#'+id).isHidden());
    assert.ok(await page.locator('#generate').isDisabled());
    assert.equal(await page.locator('#archive').getAttribute('href'), null);
    report.refused.push({width,label:'inputs lost in queue',error:await page.locator('#source-state').innerText()});
    await page.unroute(sourcePath);
    await page.unroute(route + '/' + queued.run);
    await page.locator('#recheck').click();
    await page.locator('#source-state[data-state="checked"]').waitFor();
    await page.route(route + '/' + queued.run, r => r.fulfill({json:{...queued,state:'ready',run:'2'.repeat(32)}}));
    await page.locator('#generate').click();
    await page.locator('#status').filter({hasText:'different exercise run'}).waitFor();
    assert.equal(await page.locator('#result').isVisible(),false);
    assert.ok(await page.locator('#generate').isEnabled());
    report.refused.push({width, label:'stale result',error:await page.locator('#status').textContent()});
    await page.unroute(route + '/' + queued.run);
    const review = {schema:catalog.review_schema, variation_id:squat.variation_id, parameters:valid.parameters,
      capability_sha256:squat.capability_sha256, archive_sha256:'0'.repeat(64), checks:['stale'],
      public_ready:false, camera:'side', travel_m:0, status:squat.status, fps:squat.fps, run:queued.run};
    for (const [label,changes,reason] of [
      ['foreign receipt',{run:'2'.repeat(32)},'different recipe'],
      ['promoted review',{status:'PASS'},'review status'],
      ['stale file',{download:'/outputs/animation-recipes/carry-' + queued.run + '/review.zip'},'different run'],
      ['stale preview',{capability_sha256:carry.capability_sha256},'review status'],
    ]) {
      const reply = {...queued,state:'ready',review:{...review,...changes}};
      await page.route(route + '/' + queued.run, r => r.fulfill({json:reply}));
      await page.locator('#generate').click();
      await page.locator('#status').filter({hasText:reason}).waitFor();
      assert.ok(await page.locator('#archive').isHidden());
      assert.equal(await page.locator('#archive').getAttribute('href'),null);
      report.refused.push({width,label,error:await page.locator('#status').textContent()});
      await page.unroute(route + '/' + queued.run);
    }
    // The fake job now has no corresponding local worker. A reload must
    // recheck its identity, and must never turn Resume into a second POST.
    await page.unroute(route);
    let resubmitted = false;
    await page.route(route, r => { resubmitted = true; return r.abort(); });
    await page.reload();
    await page.locator('#resume').click();
    await page.locator('#status').filter({hasText:'Unknown or expired exercise run'}).waitFor();
    assert.equal(resubmitted,false);
    assert.ok(await page.locator('#result').isHidden());
    assert.ok(await page.locator('#resume').isHidden());
    report.refused.push({width,label:'expired resume',error:await page.locator('#status').textContent()});
    await page.unroute(route);
    if (shortSquat && carryZip) await cameraFaults(page,studio,squat,carry,report,width);
    await page.locator('#variations button[value="' + curl.variation_id + '"]').click();
    assert.ok(await page.locator('#resume').isHidden());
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
    async function cleared(field) {
      assert.match(await page.locator('#status').innerText(),/^NOT VERIFIED/);
      assert.ok(await page.locator('#result').isHidden());
      assert.equal(await page.locator('#result a[download][href],canvas').count(),0);
      assert.equal(await page.evaluate(() => typeof window.curlReview),'undefined');
      (report.cleared ??= []).push({width,field});
    }
    await page.locator('#review-sha').fill('0'.repeat(64));
    await cleared('checksum');
    assert.match(await select(zip,expected,true),/Engineering BLOCKED/);
    await page.locator('#review-file').setInputFiles(join(controls,'stale.zip'));
    await cleared('ZIP');
    for (const [name,reason] of faults) {
      const path = join(controls,name+'.zip');
      const sha = hash(await readFile(path));
      const status = await select(path,sha,false);
      assert.match(status,new RegExp('NOT VERIFIED.*' + reason));
      assert.equal(await page.locator('canvas').count(),0);
      assert.equal(await page.locator('#result a[download][href]').count(),0);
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
