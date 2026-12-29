// Manual proof for an independently pinned, private Forged squat library.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname, join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from './capture_evidence.mjs';
import {watchFrames} from './exercise_playback_checks.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from './consumer_frames.mjs';

const [catalog, pin, html, playerPin, directory, mode='stock'] = process.argv.slice(2);
if (!directory) throw Error('Supply library JSON, its SHA-256, player HTML, its SHA-256 and a new evidence directory.');
assert.ok(['stock','shell','no-gpu'].includes(mode), 'Expected stock, shell or no-gpu');
const hash = data => createHash('sha256').update(data).digest('hex');
const raw = await readFile(catalog);
assert.equal(hash(raw), pin);
assert.equal(hash(await readFile(html)), playerPin);
const {schema, archive, films, lookup, public_ready} = JSON.parse(raw);
assert.equal(schema, 'fms-consumer-library/1');
assert.equal(public_ready, false);
assert.match(archive.sha256, /^[a-f0-9]{64}$/);
assert.equal(archive.path, archive.sha256 + '.zip');
const zip = resolve(dirname(catalog), archive.path);
const bytes = await readFile(zip);
assert.equal(hash(bytes), archive.sha256);
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED', mode, library_sha256:pin, player_sha256:playerPin,
  archive_sha256:archive.sha256, runs:[], errors:[], public_ready:false};
const setup = 'Bodyweight Only';
const motion = 'Goblet Squat';
const expectedDays = [145,152,159,166,341,348,355,362];
const optionalDays = [6,13,20,27,146,153,160,167,286,293,300,307];
let browser;

async function inspect(width) {
  const touch = width === 320;
  const page = await browser.newPage({viewport:{width,height:touch ? 640 : 768},
    isMobile:touch, hasTouch:touch, offline:true});
  const row = {width,touch,films:[],controls:[]};
  report.runs.push(row);
  page.setDefaultTimeout(10000);
  const press = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  const choose = (id, value) => page.locator('#'+id).selectOption(String(value));
  const screenshot = (label, fullPage=true) => page.screenshot({path:join(out, label+'-'+width+'.png'),fullPage});
  const dayButtons = () => page.locator('#days button').evaluateAll(bs => bs.map(b => Number(b.value)));
  const cleared = async () => {
    assert.ok(await page.evaluate(() => {
      const movie = document.querySelector('video');
      return movie.paused && !movie.hasAttribute('src') && !document.querySelector('#poster').hasAttribute('src') &&
        document.querySelector('#screen').hidden && !document.querySelector('#filmId').textContent &&
        document.querySelector('#timing').hidden && !document.querySelector('#scan').textContent &&
        !document.querySelector('#continuous').textContent && !live.ObjectURL &&
        document.documentElement.scrollWidth <= innerWidth;
    }));
  };
  page.on('pageerror', error => report.errors.push(error.message));
  page.on('request', request => {
    if (!/^(file|blob):/.test(request.url())) report.errors.push('Unexpected network request');
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  await page.addInitScript(() => {
    const create = URL.createObjectURL.bind(URL);
    window.createdMedia = [];
    URL.createObjectURL = blob => {
      createdMedia.push(blob.arrayBuffer().then(async data => ({
        type:blob.type, size:blob.size, sha256:Array.from(
          new Uint8Array(await crypto.subtle.digest('SHA-256', data)), v => v.toString(16).padStart(2,'0')).join('')
      })));
      return create(blob);
    };
  });
  await page.goto(pathToFileURL(resolve(html)).href);
  const input = page.locator('#zip');
  await screenshot('open');
  for (const kind of ['truncated','tampered']) {
    const buffer = kind === 'truncated' ? bytes.subarray(1) : Buffer.from(bytes);
    if (kind === 'tampered') buffer[buffer.length-1300] ^= 1;
    await input.setInputFiles({name:archive.path, mimeType:'application/zip', buffer});
    await page.waitForFunction(() => document.getElementById('error').textContent.includes('Not verified'));
    await cleared();
    assert.ok(await page.locator('#workspace').isHidden());
    row.controls.push(kind);
  }
  const open = async () => {
    const chooser = page.waitForEvent('filechooser');
    await press('#zip');
    await (await chooser).setFiles(zip);
    await page.locator('#workspace').waitFor();
    assert.equal(await page.locator('#equipment').inputValue(), '');
    assert.ok(await page.locator('#day').isDisabled());
    assert.ok(!await page.locator('#fourth').isChecked());
    await cleared();
  };
  await open();
  await choose('equipment', setup);
  assert.deepEqual(await dayButtons(), expectedDays);
  for (const day of [7,6]) {
    await choose('day', day);
    assert.ok(await page.locator('#slot').isDisabled());
    await cleared();
  }
  await press('#fourth');
  assert.deepEqual(await dayButtons(), [...expectedDays,...optionalDays].sort((a,b) => a-b));
  await choose('slot', 1);
  assert.ok(await page.locator('#film').isEnabled());
  await press('#fourth');
  assert.ok(await page.locator('#film').isDisabled());
  await cleared();
  row.controls.push('optional off','rest','optional on','disable optional');
  const carry = lookup.days.findIndex(d => d.exercises.includes('Farmer Carry'));
  if (lookup.days[carry].templateDay === 6) await press('#fourth');
  await choose('day', carry+1);
  const position = lookup.days[carry].exercises.indexOf('Farmer Carry') + 1;
  for (const name of ['Dumbbells Only',setup]) {
    await choose('equipment', name);
    await choose('slot', position);
    assert.ok(await page.locator('#film').isDisabled());
    const message = await page.locator('#status').innerText();
    assert.match(message, name === setup ? /No mapping/ : /DIAGNOSTIC/);
    await cleared();
    row.controls.push(message);
  }
  if (await page.locator('#fourth').isChecked()) await press('#fourth');
  for (const name of ['Full Gym', 'Home Gym (Barbell + Dumbbells)', 'Dumbbells Only']) {
    await choose('equipment', name);
    assert.deepEqual(await dayButtons(), []);
    await choose('day',145);
    await choose('slot',2);
    assert.ok(await page.locator('#film').isDisabled());
    await cleared();
    row.controls.push('loaded ' + name);
  }
  await choose('equipment',setup);
  await press('#days button[value="145"]');
  await choose('slot',2);
  assert.equal(await page.locator('#film').inputValue(), '');
  assert.equal(await page.locator('#name').innerText(), 'Bodyweight Squat');
  assert.equal(await page.locator('#film option').count(), films.length + 1);
  await screenshot('selection');
  const verified = async film => {
    await choose('film',film.film_id);
    await page.locator('#status[data-state=verified]').waitFor();
    assert.equal(await page.locator('#filmId').textContent(), film.film_id);
    assert.equal(await page.locator('#bundleId').textContent(), film.bundle.sha256);
    assert.equal(await page.evaluate(() => live.ObjectURL), 2);
    assert.ok(await page.locator('#blocker').textContent());
  };
  for (const [i, film] of films.entries()) {
    const result = {id:film.film_id, frames:[], rgba:[], off_grid:[]};
    row.films.push(result);
    assert.equal(film.binding.movementId, motion);
    assert.equal(film.binding.equipment, setup);
    const view = film.presentation;
    await verified(film);
    result.media = await page.evaluate(() => Promise.all(createdMedia.splice(0)));
    assert.deepEqual(result.media.map(m => m.type), ['image/png','video/mp4']);
    const start = bytes.indexOf(film.bundle.path) + film.bundle.path.length;
    const inner = bytes.subarray(start, start + film.bundle.bytes);
    assert.equal(hash(inner),film.bundle.sha256);
    for (const media of result.media) {
      const at = media.type === 'video/mp4' ? inner.indexOf('ftyp') - 4 :
        inner.indexOf(Buffer.from('89504e470d0a1a0a','hex'));
      assert.ok(at > 0);
      assert.equal(hash(inner.subarray(at,at+media.size)),media.sha256);
    }
    const {presented, seek, pixels} = frameReader(page, view);
    await presented(0);
    await press('#midpoint');
    await presented(view.poster_frame);
    if (!touch) await page.evaluate(() => scrollTo(0,0));
    // Full-page capture can temporarily zoom the emulated phone out and
    // restore a different scroll position. Check the actual touch viewport.
    await screenshot('film-'+i, !touch);
    result.layout = await page.evaluate(() => {
      const box = key => document.querySelector(key).getBoundingClientRect();
      return {scrollWidth:document.documentElement.scrollWidth, videoWidth:box('video').width,
        videoTop:box('video').top, controlsBottom:box('figcaption').bottom, height:innerHeight,
        minTarget:Math.min(...['#play','#previous','#next','#day','#equipment','#film','#midpoint','#scrub']
          .map(key => Math.min(box(key).width,box(key).height)))};
    });
    assert.ok(result.layout.scrollWidth === width && result.layout.videoWidth >= Math.min(width*.85,440));
    assert.ok(result.layout.minTarget >= 44);
    assert.ok(result.layout.videoTop >= 0 && result.layout.controlsBottom <= result.layout.height);
    for (let frame=0; frame<view.frames; frame++) {
      result.frames.push(await seek(frame));
      result.rgba.push(await pixels());
    }
    assert.notEqual(result.rgba[0],result.rgba[view.poster_frame]);
    for (const [frame,fraction] of [[1,.25],[view.poster_frame,.5],[view.frames-2,.75]]) {
      const time = await seek(frame,fraction);
      assert.equal(await pixels(), result.rgba[frame]);
      result.off_grid.push({frame,fraction,time});
    }
    try {
      await checkPlayback(page, view, seek, press, result);
    } catch (error) {
      // Preserve a failed continuous gate, but collect the other clocks and
      // exercise replacement and cancellation before failing the journey.
      if (!(error instanceof assert.AssertionError)) throw error;
      result.playFailure = error.message;
      report.errors.push({width, film:result.id, message:error.message,
        actual:error.actual, expected:error.expected});
    }
    await checkPausedFrames(page, view, press, result);
    if (i === 1) await screenshot('checked');
    await press('#previous');
    await presented(view.frames-2);
    await seek(0);
  }
  await press('#play');
  await page.waitForFunction(() => !document.querySelector('video').paused);
  await choose('equipment','Full Gym');
  await cleared();
  assert.ok(await page.locator('#film').isDisabled());
  await choose('equipment',setup);
  await choose('slot',2);
  await verified(films[0]);
  await press('#checkFrames');
  await page.waitForFunction(() => document.querySelector('#scan').dataset.state === 'running');
  await choose('day',152);
  await cleared();
  await choose('slot',2);
  await verified(films[0]);
  await choose('slot',1);
  await cleared();
  row.controls.push('setup during play','day change during frame check','same key on another day','switch slot');
  await choose('slot',2);
  // Delay an actual digest, change the effective day, then finish the stale read.
  await page.evaluate(() => {
    const original = crypto.subtle.digest.bind(crypto.subtle);
    crypto.subtle.digest = async (...args) => {
      crypto.subtle.digest = original;
      const result = await original(...args);
      await new Promise(resolve => { window.finishDigest = resolve; });
      return result;
    };
  });
  await choose('film',films[0].film_id);
  await page.waitForFunction(() => window.finishDigest);
  await choose('day',145);
  await page.evaluate(() => finishDigest());
  await cleared();
  await choose('slot',2);
  await verified(films.at(-1));
  await press('#close');
  await cleared();
  await open();
  await press('#close');
  await cleared();
  row.controls.push('superseded digest','reopen');
  row.resources = await page.evaluate(() => resourceTotals);
  assert.equal(row.resources.created.ObjectURL, row.resources.released.ObjectURL);
  await page.close();
}

try {
  browser = await chromium.launch(mode === 'shell' ? {} :
    {channel:'chromium', args:mode === 'no-gpu' ? ['--disable-gpu'] : []});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width);
  for (const [i, film] of report.runs[0].films.entries()) {
    assert.deepEqual(film.rgba,report.runs[1].films[i].rgba);
    assert.deepEqual(film.media,report.runs[1].films[i].media);
  }
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  if (error instanceof assert.AssertionError) report.status = 'FAIL';
  report.failure = error.stack || error.message;
  throw error;
} finally {
  await finishCapture(out,report,browser);
}
