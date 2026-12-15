// Open actual downloads on a fresh server with no jobs or tab history.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney,trackResources} from './capture_evidence.mjs';
import {snapshot,watchFrames,atFrame,download,saveChecksum} from './exercise_playback_checks.mjs';

const [directory, source, earlier, mode] = process.argv.slice(2);
const offline = mode === '--without-inputs';
if (!directory || !source || !earlier || (mode && !offline))
  throw Error('Supply a new capture directory and two completed journey folders for the same settings.');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const squat = 'air-squat', carry = 'farmers-carry-two-dumbbells';
async function readJourney(folder) {
  const bytes = await readFile(join(folder,'journey.json'));
  const report = JSON.parse(bytes);
  assert.equal(report.status,'PASS');
  assert.deepEqual(report.errors,[]);
  assert.equal(report.runs.length,4);
  return {sha:hash(bytes),runs:report.runs};
}
const original = await readJourney(source), prior = await readJourney(earlier);

async function checkSelection(page, select, files, denied) {
  await page.locator('#download-files').setInputFiles(files);
  await select(page.locator('#download-form button'));
  const message = page.locator('#download-status');
  await message.filter({hasText:/NOT VERIFIED|packages verified/}).waitFor({timeout:60_000});
  const text = await message.innerText();
  if (denied) {
    assert.match(text,/^NOT VERIFIED/);
    assert.match(text,denied);
    assert.ok(await page.locator('#download-list').isHidden());
    assert.equal(await page.locator('#download-list button').count(),0);
  } else assert.match(text,/packages verified/);
  assert.ok(await page.locator('#result').isHidden());
  assert.equal(await page.locator('#result a[download][href]').count(),0);
  assert.equal(await page.evaluate(() => live.ObjectURL),0);
  return text;
}

async function fitBoth(page,select,stem,{front,side,index},fps) {
  const bounds = () => page.evaluate(() => {
    const [model,controls,movie,cameras] = ['canvas','#transport','video','#cameras'].map(key => {
      const {top,bottom,width,height} = document.querySelector(key).getBoundingClientRect();
      return {top,bottom,width,height};
    });
    return {model,controls,movie,cameras,visible:innerHeight,span:movie.bottom-model.top};
  });
  const before = await bounds();
  assert.ok(before.span > before.visible);
  const pose = await page.evaluate(() => exerciseReview.snapshot().pose);
  const fit = page.locator('#fit');
  await select(fit);
  assert.equal(await fit.getAttribute('aria-pressed'),'true');
  const after = await bounds();
  assert.ok(after.model.top >= 0 && after.movie.bottom <= after.cameras.top && after.cameras.bottom <= after.visible &&
    after.model.bottom <= after.controls.top && after.controls.bottom <= after.movie.top,JSON.stringify(after));
  for (const box of [after.model,after.movie]) assert.ok(box.width > 150 && box.width === box.height);
  assert.deepEqual(await atFrame(page,'front',index,fps),front);
  await page.screenshot({path:stem+'-fit.png'});
  await select(page.locator('#cameras button[value="side"]'));
  assert.deepEqual(await atFrame(page,'side',index,fps),side);
  await select(page.locator('#cameras button[value="front"]'));
  assert.deepEqual(await atFrame(page,'front',index,fps),front);
  await select(page.locator('#next'));
  await atFrame(page,'front',index+1,fps);
  await select(page.locator('#previous'));
  assert.deepEqual(await atFrame(page,'front',index,fps),front);
  await select(fit);
  assert.equal(await fit.getAttribute('aria-pressed'),'false');
  assert.deepEqual(await page.evaluate(() => exerciseReview.snapshot().pose),pose);
  assert.equal((await bounds()).span,before.span);
  return {before,after};
}

async function checkPlayer(page, select, run, out, view) {
  const {width} = view.viewport;
  const fps = run.result.fps;
  const focus = width===320 ? 'left' : 'right';
  await select(page.locator('#focus button[value="'+focus+'"]'));
  const comparisons = [];
  for (const pair of run.comparisons) {
    await snapshot(page,pair.index);
    const side = await atFrame(page,'side',pair.index,fps);
    assert.deepEqual(side,pair.side);
    await select(page.locator('#cameras button[value="front"]'));
    const front = await atFrame(page,'front',pair.index,fps);
    assert.deepEqual(front,pair.front);
    const pose = await page.evaluate(() => exerciseReview.snapshot().pose);
    assert.equal(pose.focus,focus);
    assert.deepEqual(pose.joints['wrist.R'],side.wrist);
    assert.equal(await page.locator('#hashes code').first().textContent(),front.archive);
    if (pair === run.comparisons[1]) {
      const stem = join(out,run.variation+'-'+width);
      await page.screenshot({path:stem+'.png',fullPage:true});
      if (view.touch) view.fit[run.variation] = await fitBoth(page,select,stem,pair,fps);
      else assert.ok(await page.locator('#fit').isHidden());
      assert.equal(await download(page,'archive',stem+'.zip'),front.archive);
      assert.equal(await saveChecksum(page,stem+'.zip.sha256',front.archive),run.front.checksum);
      assert.equal(await download(page,'video',stem+'.mp4'),front.video);
      assert.equal(await download(page,'glb',stem+'.glb'),run.downloads.glb);
      assert.equal(await page.locator('#frame-link').getAttribute('href'),run.bookmark.fragment);
    }
    await select(page.locator('#cameras button[value="side"]'));
    assert.deepEqual(await atFrame(page,'side',pair.index,fps),side);
    comparisons.push({index:pair.index,side,front});
  }
  assert.equal(comparisons.length,3);
  return comparisons;
}

await studioJourney(directory, async ({origin,browser,report,out}) => {
  report.source = original.sha;
  report.earlier = prior.sha;
  report.withoutInputs = offline;
  report.views = [];
  for (const width of [960,320]) {
    const touch = width===320;
    const viewport = {width,height:touch ? 568 : 900};
    const page = await browser.newPage({viewport,isMobile:touch,hasTouch:touch,acceptDownloads:true});
    const select = button => touch ? button.tap() : button.click();
    const fits = async () => assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
    const view = {viewport,touch,uploads:[],denials:[],cycles:[],frames:{},fit:{},sources:{}};
    report.views.push(view);
    page.on('pageerror', e => report.errors.push(e.message));
    await page.addInitScript(trackResources);
    await page.addInitScript(watchFrames);
    await page.goto(origin+'/studio/');
    await select(page.getByRole('link',{name:'Exercise Studio',exact:true}));
    await page.locator('#editor').waitFor();
    page.on('request',request => {
      const path = new URL(request.url()).pathname;
      if (path === '/api/exercise-reviews' && request.method()==='POST')
        view.uploads.push(request.headers()['x-review-sha256']);
      else if (request.method()==='POST' || /^\/(outputs\/|api\/exercise-runs)/.test(path))
        report.errors.push('Portable review contacted ' + path);
    });
    await select(page.locator('#downloads summary'));
    const side = join(source,'squat-'+width+'.zip'), front = join(source,'squat-'+width+'-front.zip');
    const both = join(source,'carry-'+width+'.zip');
    const files = [both+'.sha256',front,side+'.sha256',both,front+'.sha256',side];
    const task = (journey,id) => journey.runs.find(r => r.width === width && r.variation === id);
    const squatRun = task(original,squat), carryRun = task(original,carry);
    const old = task(prior,squat);
    assert.deepEqual(squatRun.settings,old.settings);
    assert.equal(squatRun.downloads.glb,old.downloads.glb);
    assert.notEqual(squatRun.front.zip,old.front.zip);
    await checkSelection(page,select,files);
    assert.deepEqual(view.uploads,[squatRun.front.zip,carryRun.reopened,squatRun.reopened]);
    const rows = page.locator('#download-list button');
    assert.equal(await rows.count(),2);
    assert.match(await rows.nth(0).innerText(),/both cameras.*Technical preview/);
    assert.match(await rows.nth(1).innerText(),/both cameras.*Engineering BLOCKED/);
    await fits();
    await page.screenshot({path:join(out,'selection-'+width+'.png'),fullPage:true});
    let canvas;
    for (let i=0; i<4; i++) {
      const cycle = {};
      view.cycles.push(cycle);
      for (const run of [squatRun,carryRun]) {
        await select(canvas ? page.locator('#other-download') : rows.first());
        await page.locator('#result').waitFor();
        await page.locator('#source-match[data-state="'+(offline?'unavailable':'checked')+'"]').waitFor();
        const id = run.variation;
        const state = await page.evaluate(() => exerciseReview.snapshot());
        assert.equal(state.variation,id);
        assert.deepEqual(state.parameters,run.settings);
        assert.equal(state.archive,run.reopened);
        const label = await page.locator('#source-match').innerText();
        assert.equal(run.inputs.state,'checked');
        if (offline) {
          assert.match(label,/Local match NOT VERIFIED.*could not be checked/);
          assert.ok(await page.locator('#generate').isDisabled());
        } else {
          assert.equal(label,'All ' + run.inputs.input_count + ' input records in this ZIP match this computer.');
          if ('portableMatch' in run) assert.equal(label,run.portableMatch);
        }
        view.sources[id] = label;
        assert.ok((await page.locator('#hashes code').allTextContents()).includes(run.inputs.inputs_sha256));
        assert.equal(await page.locator('#rights').innerText(),run.portableSources);
        assert.equal(await page.locator('#poster').isVisible(),id===carry);
        if (id===carry) assert.match(await page.locator('#verdict').innerText(),/Engineering BLOCKED/);
        assert.equal(await page.locator('#recent').isHidden(),true);
        await fits();
        canvas ??= await page.locator('canvas').elementHandle();
        assert.ok(await canvas.evaluate(c => c.isConnected && c === document.querySelector('canvas')));
        if (i===0) view.frames[id] = await checkPlayer(page,select,run,out,view);
        cycle[id] = await page.evaluate(() => ({...live}));
        assert.ok(cycle[id].Buffer && cycle[id].Texture && cycle[id].VertexArray);
        assert.deepEqual(cycle[id],view.cycles[0][id]);
      }
    }
    assert.equal(view.uploads.length,3);
    const oldFront = join(earlier,'squat-'+width+'-front.zip');
    const wrongLabel = join(out,'wrong-label-'+width+'.sha256');
    const pin = await readFile(side+'.sha256','utf8');
    await writeFile(wrongLabel,pin.replace('-side.zip','-front.zip'),{flag:'wx'});
    for (const [reason,picks,pattern,count] of [
      ['missing checksum',files.slice(1),/each ZIP/,0],
      ['wrong checksum',[side,front+'.sha256'],/matching checksum/,0],
      ['duplicate camera',[side,side+'.sha256',side,side+'.sha256'],/one squat/,0],
      ['mislabeled checksum',[side,wrongLabel],/camera on its checksum/,1],
      ['different evidence for the same model',[side,side+'.sha256',oldFront,oldFront+'.sha256'],/different evidence/,2]
    ]) {
      const before = view.uploads.length;
      const message = await checkSelection(page,select,picks,pattern);
      assert.equal(view.uploads.length-before,count);
      view.denials.push({reason,message,uploads:count});
    }
    // A valid first package must not survive a bad member range on the
    // second. Alter the response, leaving both original archives intact.
    const endpoint = origin+'/api/exercise-reviews';
    const reply = await page.request.post(endpoint,{data:await readFile(front),headers:{
      Origin:origin,'Content-Type':'application/zip','X-Exercise-Variation':squat,
      'X-Review-SHA256':squatRun.front.zip
    }});
    assert.equal(reply.status(),200);
    const broken = await reply.json();
    broken.members.video.start++;
    await page.route(endpoint,r => r.request().headers()['x-review-sha256'] === squatRun.front.zip
      ? r.fulfill({json:broken}) : r.continue());
    const before = view.uploads.length;
    const message = await checkSelection(page,select,[side,side+'.sha256',front,front+'.sha256'],/Changed package member video/);
    assert.equal(view.uploads.length-before,2);
    view.denials.push({reason:'inconsistent second video range',message,uploads:2});
    await page.unroute(endpoint);
    await checkSelection(page,select,[front+'.sha256',front]);
    assert.equal(await rows.count(),1);
    await select(rows.first());
    await page.locator('#result').waitFor();
    assert.ok(await page.locator('#other-download').isHidden());
    assert.ok(await page.locator('#cameras').isHidden());
    assert.equal(await page.evaluate(() => exerciseReview.snapshot().archive),squatRun.front.zip);
    await select(page.locator('#forget-files'));
    assert.equal(await rows.count(),0);
    assert.ok(await page.locator('#result').isHidden());
    view.cleared = await page.evaluate(() => ({...live}));
    assert.equal(view.cleared.ObjectURL,0);
    assert.equal(view.cleared.ImageBitmap,0);
    await select(page.locator('#import summary'));
    await page.locator('#file').setInputFiles(side);
    await page.locator('#checksum-file').setInputFiles(wrongLabel);
    await page.locator('#status').filter({hasText:'Expected checksum loaded'}).waitFor();
    await select(page.locator('#receiver button'));
    await page.locator('#status').filter({hasText:'NOT VERIFIED'}).waitFor();
    assert.match(await page.locator('#status').innerText(),/camera on the saved checksum/);
    assert.ok(await page.locator('#result').isHidden());
    view.denials.push({reason:'mislabeled single ZIP',message:await page.locator('#status').innerText()});
    await page.close();
  }
});
