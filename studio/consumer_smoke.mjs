// Reopen an actual private ZIP from file:// with networking disabled.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from './capture_evidence.mjs';
import {watchFrames} from './exercise_playback_checks.mjs';

const [source, expectedCatalog, expectedPlayer, directory, pagePath] = process.argv.slice(2);
if (!source || !directory || ![expectedCatalog,expectedPlayer].every(s => /^[a-f0-9]{64}$/.test(s)))
  throw Error('Supply the export folder, trusted catalog and player SHA-256s, fresh evidence directory and optional HTML path');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const catalog = await readFile(join(source, 'catalog.json'));
assert.equal(hash(catalog), expectedCatalog);
const {films:[film]} = JSON.parse(catalog);
const {bundle, presentation:view, binding} = film;
assert.equal(film.public_ready, false);
assert.equal(film.status, 'TECHNICAL_PREVIEW');
assert.equal(binding.mapping, 'candidate');
assert.match(bundle.sha256, /^[a-f0-9]{64}$/);
assert.equal(bundle.path, bundle.sha256 + '.zip');
const zipPath = resolve(source, bundle.path);
const original = await readFile(zipPath);
assert.equal(hash(original), bundle.sha256);
const html = pagePath ? resolve(pagePath) : resolve(source, 'preview.html');
assert.equal(hash(await readFile(html)), expectedPlayer, 'Unverified player code');
const report = {status:'NOT VERIFIED', catalog_sha256:expectedCatalog, player_sha256:expectedPlayer,
  archive_sha256:bundle.sha256, film_id:film.film_id, binding, public_ready:false, errors:[], runs:[]};
const out = await beginCapture(directory);
let browser;

async function inspect(width) {
  const page = await browser.newPage({viewport:{width,height:width === 320 ? 640 : 768}, offline:true});
  page.on('pageerror', error => report.errors.push(error.message));
  page.on('request', request => {
    if (!/^(file|blob):/.test(request.url())) report.errors.push('External request during offline playback');
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  // Observe the actual blobs independently of the page's verification text.
  await page.addInitScript(() => {
    const create = URL.createObjectURL.bind(URL);
    window.openedMedia = [];
    URL.createObjectURL = blob => {
      openedMedia.push(blob.arrayBuffer().then(async bytes => ({
        mime:blob.type, bytes:bytes.byteLength,
        sha256:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
          n => n.toString(16).padStart(2,'0')).join('')
      })));
      return create(blob);
    };
  });
  await page.goto(pathToFileURL(html).href);
  const input = page.locator('#zip');
  const result = {width, frames:[], rgba:[], off_grid:[], controls:[]};
  report.runs.push(result);
  const status = async expected => {
    await page.locator('#status[data-state="verified"],#status[data-state="error"]').waitFor({timeout:25000});
    assert.equal(await page.locator('#status').getAttribute('data-state'), expected,
      await page.locator('#status').innerText());
    assert.equal(await page.locator('#screen').isVisible(), expected === 'verified');
    assert.equal(await page.evaluate(() => live.ObjectURL), expected === 'verified' ? 2 : 0);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  };
  const valid = async () => {
    await input.setInputFiles(zipPath);
    await status('verified');
    const media = await page.evaluate(() => Promise.all(openedMedia.splice(0)));
    assert.deepEqual(media.map(m => m.mime).sort(), ['image/png','video/mp4']);
    if (result.media) assert.deepEqual(media, result.media);
    else result.media = media;
  };
  const invalid = async (buffer, label) => {
    await input.setInputFiles({name:bundle.path, mimeType:'application/zip', buffer});
    await status('error');
    assert.ok(await page.evaluate(() => {
      const video = document.querySelector('video');
      return !openedMedia.length && !video.hasAttribute('src') && !video.hasAttribute('poster');
    }));
    result.controls.push(label);
  };
  await valid();
  assert.equal(await page.locator('#name').innerText(), binding.displayName);
  assert.equal(await page.locator('#movement').innerText(), binding.movementId);
  assert.equal(await page.locator('#setup').textContent(), binding.equipment);
  assert.match(await page.locator('#warning').innerText(), /Private/);
  assert.ok(await page.locator('#blocker').innerText());
  await page.locator('summary').click();
  assert.equal(await page.locator('#digest').innerText(), bundle.sha256);
  await page.locator('summary').click();
  await page.evaluate(() => scrollTo(0, 0));
  result.verified = await page.locator('#status').innerText();
  result.video = await page.locator('video').evaluate(v => [v.videoWidth, v.videoHeight, v.duration, v.loop]);
  assert.deepEqual(result.video, [view.width, view.height, view.duration_s, false]);
  result.layout = await page.evaluate(() => {
    const rect = id => document.querySelector(id).getBoundingClientRect();
    return {scrollWidth:document.documentElement.scrollWidth, videoWidth:rect('video').width,
      controlsBottom:rect('figcaption').bottom, height:innerHeight};
  });
  assert.ok(result.layout.videoWidth >= Math.min(width * .85, 440));
  assert.ok(result.layout.controlsBottom <= result.layout.height);

  // Independent compositor timestamps, including the first and final frames.
  const seek = async (index, fraction = 0) => {
    await page.evaluate(({index,fraction,fps}) => {
      if (fraction) document.querySelector('video').currentTime = (index + fraction) / fps;
      else {
        const input = document.getElementById('scrub');
        input.value = index;
        input.dispatchEvent(new Event('input'));
      }
    }, {index, fraction, fps:view.fps});
    await page.waitForFunction(({index,fps}) => {
      const movie = document.querySelector('video');
      return movie.paused && !movie.seeking && movie.readyState >= 2 &&
        window.lastPresented?.source === movie.currentSrc && Math.abs(lastPresented.mediaTime-index/fps) < 1e-5 &&
        Number(document.getElementById('scrub').value) === index &&
        document.getElementById('frame').textContent.endsWith((index/fps).toFixed(3) + ' s');
    }, {index, fps:view.fps}, {timeout:5000});
    return page.evaluate(() => lastPresented.mediaTime);
  };
  const pixels = () => page.evaluate(async () => {
    const video = document.querySelector('video');
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video,0,0);
    const bytes = ctx.getImageData(0,0,canvas.width,canvas.height).data;
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
      n => n.toString(16).padStart(2,'0')).join('');
  });
  for (let index = 0; index < view.frames; index++) {
    result.frames.push(await seek(index));
    result.rgba.push(await pixels());
    if (index === view.poster_frame)
      await page.screenshot({path:join(out, 'review-' + width + '.png'), fullPage:true});
  }
  result.midpoint_rgba = result.rgba[view.poster_frame];
  assert.notEqual(result.rgba[0], result.midpoint_rgba);
  for (const [index,fraction] of [[1,.25],[view.poster_frame,.5],[view.frames-2,.75]]) {
    const time = await seek(index,fraction);
    const rgba = await pixels();
    assert.equal(rgba, result.rgba[index], 'Fractional seek presented different pixels');
    result.off_grid.push({index,fraction,time,rgba});
  }
  await seek(0);
  await page.evaluate(() => {
    const movie = document.querySelector('video');
    window.played = [];
    const record = (_, frame) => {
      played.push(frame.mediaTime);
      if (!movie.ended) movie.requestVideoFrameCallback(record);
    };
    movie.requestVideoFrameCallback(record);
  });
  await page.locator('#play').click();
  await page.waitForFunction(() => document.querySelector('video').ended, null, {timeout:12000});
  result.played = await page.evaluate(() => played);
  // Frame zero is already presented by seek(0). A decoder may submit it once
  // more on play. After that, every frame through the endpoint must arrive.
  const first = result.played[0] === 0 ? 0 : 1;
  assert.equal(result.played.length, view.frames - first, 'Incomplete continuous playback');
  for (const [i, time] of result.played.entries())
    assert.ok(Math.abs(time - (i + first)/view.fps) < 1e-5, 'Unexpected continuous frame timestamp');
  await page.locator('#previous').click();
  await page.waitForFunction(n => Number(document.querySelector('#scrub').value) === n, view.frames-2);
  await page.locator('#next').click();
  await page.waitForFunction(n => Number(document.querySelector('#scrub').value) === n, view.frames-1);

  // Locate the real player blobs in the verified stored ZIP. A matching file
  // name and byte count must not allow even a single changed byte to play.
  for (const {mime,bytes,sha256} of result.media) {
    const index = mime === 'image/png' ? original.indexOf(Buffer.from('89504e470d0a1a0a','hex'))
      : original.indexOf('ftyp') - 4;
    assert.ok(index >= 0);
    assert.equal(hash(original.subarray(index,index+bytes)), sha256);
    const changed = Buffer.from(original);
    changed[index + Math.floor(bytes/2)] ^= 1;
    await invalid(changed, 'changed ' + mime);
  }
  const changed = Buffer.from(original);
  changed[Math.floor(changed.length/2)] ^= 1;
  await invalid(changed, 'changed archive midpoint');
  await invalid(original.subarray(1), 'truncated');
  await valid();
  await page.locator('#close').click();
  result.remaining_urls = await page.evaluate(() => live.ObjectURL);
  assert.equal(result.remaining_urls, 0);
  assert.ok(await page.locator('#screen').isHidden());
  result.controls.push('reopen', 'close');
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium'});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width);
  assert.deepEqual(report.runs[0].media, report.runs[1].media);
  assert.deepEqual(report.runs[0].rgba, report.runs[1].rgba);
  assert.deepEqual(report.errors, []);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.stack || error.message;
  throw error;
} finally {
  await finishCapture(out, report, browser);
}
console.log('PASS · ' + join(out, 'journey.json'));
