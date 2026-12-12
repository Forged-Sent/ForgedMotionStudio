// Run against the real builders. Arguments: new evidence directory, optional width, variation and arm path.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {readFile} from 'node:fs/promises';
import {studioJourney} from './capture_evidence.mjs';

const [directory, mode, onlyVariation, arm] = process.argv.slice(2);
const alternate = mode === '--swap-arms';
const onlyWidth = alternate ? null : mode;
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const squat = 'air-squat', carry = 'farmers-carry-two-dumbbells';
const curl = 'standing-single-arm-dumbbell-supinated-biceps-curl';
const planned = 'high-bar-barbell-back-squat';
if (!directory || alternate && onlyVariation || onlyWidth && !['320','960'].includes(onlyWidth) || onlyVariation && ![squat,carry].includes(onlyVariation)
    || arm && (onlyVariation !== squat || !['low-arm','counterbalance'].includes(arm)))
  throw Error('Use a new directory and optionally --swap-arms or 960 or 320 followed by the variation ID');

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
  assert.equal(file.suggestedFilename(), await page.locator('#' + link).getAttribute('download'));
  await file.saveAs(path);
  return hash(await readFile(path));
}

async function saveChecksum(page, path, sha) {
  const name = await page.locator('#archive').getAttribute('download');
  assert.equal(await page.locator('#checksum').getAttribute('download'),name + '.sha256');
  const digest = await download(page,'checksum',path);
  assert.equal(await readFile(path,'utf8'),sha + '  ' + name + '\n');
  return digest;
}

function handPosition(state, focus) {
  const {pose} = state;
  const side = focus === 'right' ? 'R' : 'L';
  const knuckle = pose.joints['finger3-1.' + side];
  assert.equal(pose.focus,focus);
  assert.ok(Math.hypot(...pose.target.map((v,i) => v-knuckle[i])) < 1e-8);
  assert.ok((pose.camera[0] - pose.target[0]) * (side === 'L' ? 1 : -1) > .4);
  return {focus,time:pose.time,knuckle,wrist:pose.joints['wrist.' + side],target:pose.target,camera:pose.camera};
}

async function inspectHands(page, run, out, id, frames) {
  run.hands = [];
  const canvas = page.locator('canvas');
  for (const focus of ['left','right']) {
    await page.locator('#focus button[value="' + focus + '"]').click();
    for (const frame of frames) {
      const state = await snapshot(page,frame);
      run.hands.push({frame,...handPosition(state,focus)});
      if (frame === frames[1]) {
        await canvas.screenshot({path:join(out,id+'-'+focus+'.png')});
        if (run.variation === carry) assert.match(await page.locator('#focus-note').innerText(),/miss the handle/);
      }
    }
  }
  assert.notDeepEqual(run.hands[0].target,run.hands[1].target);
  assert.notDeepEqual(run.hands[3].target,run.hands[4].target);
  await page.locator('#reset').click();
  assert.equal(await page.evaluate(() => exerciseReview.snapshot().pose.focus),'body');
}

// Observe the compositor independently of the app's slider and media clock.
function watchFrames() {
  document.addEventListener('loadedmetadata', event => {
    const movie = event.target;
    if (!(movie instanceof HTMLVideoElement)) return;
    window.lastPresented = null;
    const source = movie.currentSrc;
    function observe(_, {mediaTime}) {
      if (movie.currentSrc !== source) return;
      window.lastPresented = {source, mediaTime};
      movie.requestVideoFrameCallback(observe);
    }
    movie.requestVideoFrameCallback(observe);
  }, true);
}

async function atFrame(page, camera, index, fps) {
  await page.waitForFunction(({camera,index,fps}) => {
    const movie = document.querySelector('video'), state = window.exerciseReview?.snapshot();
    return state?.camera === camera && !movie.seeking && movie.paused && movie.readyState >= 2 &&
      window.lastPresented?.source === movie.currentSrc && Math.abs(lastPresented.mediaTime - index/fps) < 1e-5 &&
      Math.abs(state.pose.time - lastPresented.mediaTime) < 1e-5 && Number(document.querySelector('#scrub').value) === index;
  }, {camera,index,fps});
  return page.evaluate(async () => {
    const movie = document.querySelector('video');
    const canvas = document.createElement('canvas');
    const w = canvas.width = movie.videoWidth, h = canvas.height = movie.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(movie, 0, 0);
    const pixels = new Uint8Array(await crypto.subtle.digest('SHA-256', ctx.getImageData(0,0,w,h).data));
    const {camera,archive,video,pose} = exerciseReview.snapshot();
    return {camera,archive,video, time:lastPresented.mediaTime, pose:pose.time, wrist:pose.joints['wrist.R'],
      rgba:Array.from(pixels, b => b.toString(16).padStart(2,'0')).join('')};
  });
}

async function reopenFrame(page, run, out, id, index, expected) {
  const link = page.locator('#frame-link');
  const fragment = await link.getAttribute('href');
  const focus = run.width === 960 ? 'right' : 'left';
  assert.equal(fragment,'#' + [run.variation,'zip',expected.archive,'front',index,focus].join('/'));
  const pending = page.waitForEvent('popup');
  await link.click();
  const tab = await pending;
  const errors = [];
  tab.on('pageerror', e => errors.push(e.message));
  tab.on('request', req => { if (req.url().includes('/api/exercise-runs')) errors.push(req.url()); });
  await tab.locator('#linked').waitFor();
  assert.equal(await tab.locator('#hash').inputValue(), expected.archive);
  assert.ok(await tab.locator('#hash').evaluate(input => input.readOnly));
  assert.ok(await tab.locator('#checksum-file').isHidden());
  assert.ok(await tab.locator('#generate').isHidden());
  await tab.locator('#file').setInputFiles(join(out,id+'-front.zip'));
  await tab.locator('#receiver button').click();
  await waitForResult(tab);
  const frame = await atFrame(tab,'front',index,run.result.fps);
  assert.deepEqual(frame,expected);
  const hand = handPosition(await tab.evaluate(() => exerciseReview.snapshot()),focus);
  assert.deepEqual(hand.knuckle,run.hands.find(h => h.focus===focus && h.frame===index).knuckle);
  if (run.variation === carry) assert.match(await tab.locator('#verdict').innerText(),/BLOCKED/);
  await tab.screenshot({path:join(out,id+'-linked.png'),fullPage:true});
  await tab.locator('#leave-link').click();
  assert.ok(await tab.locator('#generate').isVisible());
  assert.ok(await tab.locator('#result').isHidden());
  assert.equal(await tab.locator('#hash').inputValue(),'');
  assert.deepEqual(errors,[]);
  await tab.close();
  run.bookmark = {fragment,frame,hand};
}

async function checkCameras(page, run, out, id, frames, shot) {
  const {fps, alternate} = run.result;
  const separate = run.variation === squat;
  const switchTo = name => page.locator('#cameras button[value="' + name + '"]').click();
  const view = (name,index) => atFrame(page,name,index,fps);
  const canvas = await page.locator('canvas').elementHandle();
  assert.ok(await page.locator('#cameras').isVisible());
  assert.equal(alternate.camera,'front');
  assert.equal(alternate.archive_sha256 !== run.result.archive_sha256,separate);
  assert.notEqual(alternate.video.sha256,run.result.members.video.sha256);
  const comparisons = run.comparisons = [];
  for (const index of frames) {
    await snapshot(page,index);
    const side = await view('side',index);
    await switchTo('front');
    const front = await view('front',index);
    assert.notEqual(side.rgba,front.rgba);
    assert.deepEqual(side.wrist,front.wrist);
    assert.equal(side.video,run.downloads.video);
    assert.equal(front.archive,alternate.archive_sha256);
    assert.equal(front.video,alternate.video.sha256);
    assert.equal(await page.locator('#hash').inputValue(),front.archive);
    assert.equal(await page.locator('#hashes code').first().textContent(),front.archive);
    assert.match(await page.locator('#contents').textContent(),separate ? /front/ : /both/);
    assert.equal(await page.locator('#previous').isDisabled(),index === 0);
    assert.equal(await page.locator('#next').isDisabled(),index === frames.at(-1));
    if (index === frames[1]) {
      await shot(id + '-front');
      await page.locator('#next').click();
      await view('front',index+1);
      await page.locator('#previous').click();
      assert.deepEqual(await view('front',index),front);
      assert.match(await page.locator('#video').getAttribute('download'),/-front\.mp4$/);
      assert.match(await page.locator('#archive').getAttribute('download'),separate ? /-front\.zip$/ : /-both\.zip$/);
      const focus = run.width === 960 ? 'right' : 'left';
      await page.locator('#focus button[value="' + focus + '"]').click();
      const mp4 = await download(page,'video',join(out,id+'-front.mp4'));
      const zip = await download(page,'archive',join(out,id+'-front.zip'));
      assert.equal(mp4,front.video);
      assert.equal(zip,front.archive);
      run.front = {mp4,zip,checksum:await saveChecksum(page,join(out,id+'-front.zip.sha256'),zip)};
      await reopenFrame(page,run,out,id,index,front);
    }
    await switchTo('side');
    assert.deepEqual(await view('side',index),side);
    if (index === frames[1]) {
      handPosition(await page.evaluate(() => exerciseReview.snapshot()),run.bookmark.hand.focus);
      await page.locator('#reset').click();
    }
    assert.equal(await page.locator('#frame-link').getAttribute('href'),null);
    comparisons.push({index,side,front});
  }
  assert.ok(await canvas.evaluate(c => c.isConnected && c === document.querySelector('canvas')));
  await page.locator('video').evaluate(v => { v.playbackRate = .5; return v.play(); });
  await switchTo('front');
  await page.waitForFunction(() => {
    const video = document.querySelector('video');
    return !video.paused && video.playbackRate === .5 && exerciseReview.snapshot().camera === 'front' &&
      lastPresented?.source === video.currentSrc && lastPresented.mediaTime > .05;
  });
  await page.locator('video').evaluate(v => { v.pause(); v.playbackRate = 1; });
  run.playingSwitch = true;
  await switchTo('side');
  await page.locator('#cameras button[value="side"][aria-pressed="true"]').waitFor();
}

await studioJourney(directory, async ({out, browser, origin, report}) => {
  report.runs = [];
  let retained;
  for (const width of onlyWidth ? [Number(onlyWidth)] : [960,320]) {
    // In the alternate run, keep the same tab when narrowing the viewport.
    // Both clocks for each exercise must remain individually reachable.
    const page = retained ?? await browser.newPage({viewport:{width,height:940},acceptDownloads:true});
    if (retained) await page.setViewportSize({width,height:940});
    else {
      page.on('pageerror', error => report.errors.push(error.message));
      await page.context().addInitScript(watchFrames);
      await page.goto(origin + '/studio/');
    }
    const received = page.waitForResponse(r => r.url() === origin + '/api/exercises');
    if (retained) await page.reload();
    else await page.getByRole('link', {name:'Exercise Studio', exact:true}).click();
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
      assert.ok(await page.locator('#settings').isHidden());
      assert.equal(await page.locator('#diagnostic').isVisible(), variation === curl);
      assert.equal(await page.locator('#gate').innerText().then(s => s.toUpperCase()),
        variation === curl ? 'GENERATION BLOCKED' : 'PENDING');
      await fits();
      await shot(variation === curl ? 'curl' : 'pending');
    }
    for (const variation of onlyVariation ? [onlyVariation] : [squat,carry]) {
      await choose(variation);
      const isSquat = variation === squat;
      const settings = isSquat ? {duration_s:width===960?3:4, arm_path:arm || ((width===960)!==alternate?'counterbalance':'low-arm')}
        : {duration_s:width===960?1.6:2};
      const id = (isSquat ? 'squat' : 'carry') + '-' + width;
      const run = {width, variation, settings, stages:[], progress:[], poses:[]};
      run.submissions = 0;
      const track = req => { if (req.method() === 'POST' && req.url() === origin + '/api/exercise-runs') run.submissions++; };
      page.on('request',track);
      report.runs.push(run);
      for (const [name,value] of Object.entries(settings))
        await page.locator('input[name="' + name + '"][value="' + value + '"]').check();
      // Exercise the same saved request against the other form. Loading
      // validates and restores choices without starting a build.
      await page.locator('#settings summary').click();
      const saved = join(out, id + '-request.json');
      run.requestSha256 = await download(page, 'save-settings', saved);
      const input = JSON.parse(await readFile(saved, 'utf8'));
      await choose(isSquat ? carry : squat);
      await page.locator('#settings summary').click();
      const checking = page.waitForResponse(r => r.url() === origin + '/api/exercise-requests' &&
        r.request().method() === 'POST');
      const sources = page.waitForResponse(r => r.url() === origin + '/api/exercises/' + variation + '/sources');
      await page.locator('#settings-file').setInputFiles(saved);
      const checked = await checking;
      assert.equal(checked.status(), 200);
      await page.locator('#status').filter({hasText:'Settings loaded'}).waitFor();
      for (const [name,value] of Object.entries(settings))
        assert.equal(await page.locator('input[name="' + name + '"]:checked').inputValue(), String(value));
      assert.equal(run.submissions, 0);
      assert.equal(new URL(page.url()).hash, '#' + variation);
      assert.ok(await page.locator('#result').isHidden());
      const inspected = await (await sources).json();
      assert.equal(inspected.schema,'fms-exercise-sources/1');
      assert.equal(inspected.variation_id,variation);
      assert.equal(inspected.capability_sha256,input.capability_sha256);
      run.inputs = inspected.checks.find(check => check.arm_path === (settings.arm_path ?? null));
      assert.ok(['checked','prepare'].includes(run.inputs.state));
      await page.locator('#source-state[data-state="' + run.inputs.state + '"]').waitFor();
      if (run.inputs.state === 'checked')
        assert.match(await page.locator('#source-state').innerText(),new RegExp(run.inputs.input_count + ' records'));
      assert.ok(await page.locator('#generate').isEnabled());
      await fits();
      await shot(id + '-settings');
      const response = page.waitForResponse(r => r.url() === origin + '/api/exercise-runs');
      await page.locator('#generate').click();
      const initial = await response;
      assert.equal(initial.status(), 202);
      const job = await initial.json();
      assert.deepEqual(job.request, input);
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
        if (state.progress) {
          const {label, count} = state.progress;
          if (run.progress.at(-1)?.count !== count || run.progress.at(-1)?.label !== label)
            run.progress.push(state.progress);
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
      await page.waitForFunction(() => {
        const bar = document.querySelector('progress');
        return bar.value > 0 && bar.value < bar.max || document.querySelector('#status').dataset.failed === 'true';
      }, null, {timeout:10*60_000});
      run.progressShown = await page.locator('#progress').evaluate(p => ({
        label:p.querySelector('progress').getAttribute('aria-label'),
        count:p.querySelector('progress').value, total:p.querySelector('progress').max,
        text:p.querySelector('#counts').textContent
      }));
      const {label,count,total,text} = run.progressShown;
      assert.ok(count > 0 && count < total && text.includes(count+' of '+total));
      assert.ok(run.progress.some(s => s.label===label && s.count===count && s.total===total));
      await shot(id + '-progress');
      if (label === 'Base models on file') {
        assert.ok(isSquat && total === (settings.arm_path === 'counterbalance' ? 3 : 2));
        await page.waitForFunction(() => {
          const bar = document.querySelector('progress');
          return bar.getAttribute('aria-label') === 'Camera frames' && bar.value > 0 && bar.value < bar.max ||
            document.querySelector('#status').dataset.failed === 'true';
        }, null, {timeout:10*60_000});
        const frames = await page.locator('progress').evaluate(bar => ({
          label:bar.getAttribute('aria-label'),count:bar.value,total:bar.max
        }));
        assert.equal(frames.label,'Camera frames');
        assert.ok(run.progress.some(s => s.label === frames.label && s.count === frames.count && s.total === frames.total));
        run.cameraProgressShown = frames;
        await shot(id + '-camera-progress');
      }
      await waitForResult(page);
      page.off('response', progress);
      run.sources = await page.locator('#rights').textContent();
      assert.match(run.sources,/Local sources and packaged notices checked.*CC0-1.0.*Redistribution unreviewed/);
      const match = page.locator('#source-match[data-state="checked"]');
      await match.waitFor();
      run.generatedMatch = await match.innerText();
      if (run.inputs.state === 'checked') assert.ok(run.generatedMatch.includes(run.inputs.input_count + ' input records'));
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
      await inspectHands(page,run,out,id,frames);
      await snapshot(page,0);
      await page.locator('#play').click();
      await page.waitForFunction(() => {const s=exerciseReview.snapshot();return s.mediaTime>.15 && s.mediaTime<.7 && Math.abs(s.pose.time-s.mediaTime)<.08;});
      await page.locator('#play').filter({hasText:'Pause'}).click();
      await page.waitForFunction(() => document.querySelector('video').paused);
      const path = join(out, id + '.zip');
      const sha = await download(page, 'archive', path);
      assert.equal(sha, run.result.archive_sha256);
      run.downloads = {archive:sha,checksum:await saveChecksum(page,path+'.sha256',sha)};
      for (const [name, ext] of [['glb','glb'],['video','mp4'],['poster','png']]) {
        const actual = await download(page, name, join(out,id+'.'+ext));
        assert.equal(actual, (run.result.members[name] ?? run.result.poster).sha256);
        run.downloads[name] = actual;
      }
      await checkCameras(page,run,out,id,frames,shot);
      await page.locator('#import summary').click();
      await page.locator('#file').setInputFiles(path);
      await page.locator('#hash').fill('0'.repeat(64));
      await page.locator('#receiver button').click();
      await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
      assert.ok(await page.locator('#result').isHidden());
      assert.equal(await page.evaluate(() => typeof window.exerciseReview), 'undefined');
      run.denied = await page.locator('#status').textContent();
      await page.locator('#checksum-file').setInputFiles(path+'.sha256');
      await page.locator('#status').filter({hasText:'Expected checksum loaded'}).waitFor();
      assert.equal(await page.locator('#hash').inputValue(),sha);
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
      run.portableSources = await page.locator('#rights').textContent();
      assert.match(run.portableSources,/^Packaged notices checked.*Redistribution unreviewed/);
      await match.waitFor();
      run.portableMatch = await match.innerText();
      assert.equal(run.portableMatch,run.generatedMatch);
      await fits();
      await shot(id + '-reopened');
      run.reopened = sha;
      assert.equal(await page.locator('#cameras').isHidden(),isSquat);
      await page.locator('#file').setInputFiles(join(out,id+'-front.zip'));
      await page.locator('#hash').fill(run.front.zip);
      await page.locator('#receiver button').click();
      await waitForResult(page);
      if (isSquat) {
        assert.ok(await page.locator('#cameras').isHidden());
        assert.match(await page.locator('#camera').textContent(), /Front/);
      } else {
        await page.locator('#cameras button[value="front"]').click();
        await page.locator('#cameras button[value="front"][aria-pressed="true"]').waitFor();
      }
      for (const {index,front} of run.comparisons) {
        await snapshot(page,index);
        assert.deepEqual(await atFrame(page,'front',index,row.fps),front);
      }
      await fits();
      await shot(id + '-front-reopened');
      run.front.reopened = run.front.zip;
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
    // Start from a clean page in this tab. No media, source verdict or
    // review is restored from history. Reopen both exercises via live GETs.
    const completed = report.runs.filter(run => retained || run.width === width);
    const posts = [];
    const countPosts = req => {
      if (req.method() === 'POST' && req.url() === origin + '/api/exercise-runs') posts.push(req.url());
    };
    page.on('request',countPosts);
    await page.reload();
    await page.locator('#recent summary').click();
    assert.equal(await page.locator('#recent-list button').count(), completed.length);
    assert.ok(await page.locator('#result').isHidden());
    await fits();
    await shot('recent');
    for (const run of completed) {
      const row = catalog.variations.find(r => r.variation_id === run.variation);
      const url = origin + '/api/exercise-runs/' + run.id;
      const polled = page.waitForResponse(r => r.url() === url && r.request().method() === 'GET');
      const settings = [run.settings.arm_path?.replaceAll('-',' '),run.settings.duration_s + ' s'].filter(Boolean).join(' · ');
      await page.locator('#recent-list button').filter({hasText:row.display_name}).filter({hasText:settings}).click();
      const response = await polled;
      assert.equal(response.status(),200);
      assert.deepEqual((await response.json()).review,run.result);
      await waitForResult(page);
      const restored = await snapshot(page,run.poses[1].frame);
      assert.equal(restored.archive,run.reopened);
      assert.deepEqual(restored.parameters,run.settings);
      assert.equal(new URL(page.url()).hash,'#' + run.variation);
      assert.equal(await page.locator('#source-match').innerText(),run.generatedMatch);
      assert.equal(posts.length,0);
      const event = {run:run.id,archive:restored.archive,parameters:restored.parameters,submissions:posts.length};
      if (run.width === width) run.recent = event;
      (report.tabRechecks ??= []).push({width,...event});
      await fits();
      await shot((run.variation === squat ? 'squat' : 'carry') + '-recent' + (run.width !== width ? '-prior' : ''));
    }
    page.off('request',countPosts);
    if (alternate && width === 960) retained = page;
    else await page.close();
  }
});
