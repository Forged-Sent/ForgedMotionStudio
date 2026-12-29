// Manual, disconnected client check. Set the folder through a real directory
// input. The test fixture contains the trusted modules and no plan or media.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture, trackResources} from '../studio/capture_evidence.mjs';
import {watchFrames} from '../studio/exercise_playback_checks.mjs';
import {frameReader, checkPlayback, checkPausedFrames} from '../studio/consumer_frames.mjs';

const [folder, pin, request, directory, mode='stock'] = process.argv.slice(2);
if (!directory || !['stock','no-gpu'].includes(mode))
  throw Error('Supply cache folder, trusted SHA-256, exact planned row, fresh work directory and optional no-gpu.');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const catalog = await readFile(join(folder,'cache.json'));
assert.equal(hash(catalog),pin);
const row = JSON.parse(await readFile(request));
const out = await beginCapture(directory);
const report = {cache_sha256:pin, mode, status:'NOT VERIFIED', runs:[], errors:[], public_ready:false};
const fixture = join(out,'reader.html');
const source = pathToFileURL(fixture).href;
const code = name => readFile(new URL('../studio/' + name, import.meta.url),'utf8');
const adapter = (await code('consumer_cache.js')).replace(
  "import {activeDay, exactFilm, slotFilms} from './consumer_lookup.js';", await code('consumer_lookup.js'));
assert.doesNotMatch(adapter,/^import /m);
await writeFile(fixture,`<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; media-src blob:; img-src blob:">
<style>body{max-width:512px;margin:0 auto}video{width:100%;display:block}button,input{min-height:44px;max-width:100%}</style>
<input type="file" id="folder" webkitdirectory><div>Private playback test</div>
<video muted playsinline></video><figcaption>
<input type="range" id="scrub"><button id="previous">−</button><button id="play">Play</button>
<button id="next">+</button><output id="frame"></output></figcaption>
<button hidden id="midpoint"><img id="poster" alt=""></button>
<section id="timing"><button id="checkFrames">Check every frame</button>
<p id="continuous"></p><p id="scan"></p></section>
<script type="module">
${adapter}
${await code('exercise_recording.js')}
${await code('consumer_clock.js')}
window.openCache = openFilmCache;
const el = id => document.getElementById(id);
let clock, current, video, poster;
const player = recordingPlayer(() => el('scrub').setAttribute('aria-valuetext',el('frame').textContent),
  e => { throw e; }, frame => clock?.(frame));
window.openDirect = async (input,id) => {
  const {files,match} = window.cache.openFilm(input,id);
  const {presentation:view, request} = match.film;
  current = new AbortController();
  clock = filmClock(player,view,current.signal);
  el('timing').hidden = false;
  poster = URL.createObjectURL(files.get('poster.png'));
  el('poster').src = poster;
  await el('poster').decode();
  video = URL.createObjectURL(files.get('preview.mp4'));
  await player.load(video,{fps:view.fps,parameters:request.parameters});
  return {match, count:files.size, video:[player.movie.videoWidth,player.movie.videoHeight],
    poster:[el('poster').naturalWidth,el('poster').naturalHeight]};
};
window.closeDirect = () => {
  current.abort();
  player.clear();
  el('poster').removeAttribute('src');
  for (const url of [video,poster]) URL.revokeObjectURL(url);
};
</script>`,{flag:'wx'});

let browser;
async function inspect(width) {
  const touch = width === 320;
  const page = await browser.newPage({offline:true,viewport:{width,height:touch ? 640 : 768},
    isMobile:touch,hasTouch:touch});
  const result = {width,films:[]};
  report.runs.push(result);
  page.on('pageerror', e => report.errors.push(e.message));
  page.on('request', r => {
    if (r.url() !== source && !r.url().startsWith('blob:')) report.errors.push('Unexpected request');
  });
  await page.addInitScript(trackResources);
  await page.addInitScript(watchFrames);
  await page.goto(source);
  await page.locator('#folder').setInputFiles(resolve(folder));
  await page.waitForFunction(() => !!document.getElementById('folder').files.length);
  const choices = await page.evaluate(async ({row,pin}) => {
    const input = document.getElementById('folder');
    const entries = Array.from(input.files, file =>
      [file.webkitRelativePath.split('/').slice(1).join('/'),file]);
    window.cache = await window.openCache(entries,pin);
    input.value = '';
    input.hidden = true;
    return window.cache.resolve(row);
  },{row,pin});
  assert.equal(choices.decision,'CHOOSE_FILM');
  assert.deepEqual(choices.choices.map(c => c.film_id),JSON.parse(catalog).films
    .filter(f => f.binding.equipment === row.equipment && f.binding.movementId === row.movementId)
    .map(f => f.film_id));
  const press = selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  for (const choice of choices.choices) {
    const {film_id:id,presentation:view} = choice;
    const sample = {id,frames:[],off_grid:[],rgba:[]};
    result.films.push(sample);
    const observed = await page.evaluate(({row,id}) => window.openDirect(row,id), {row,id});
    assert.equal(observed.count,9);
    assert.equal(observed.match.selection.slot,row.position+1);
    assert.equal(observed.match.selection.day,row.day);
    assert.deepEqual(observed.match.film,JSON.parse(catalog).films.find(f => f.film_id === id));
    assert.deepEqual(observed.video,[view.width,view.height]);
    assert.deepEqual(observed.poster,observed.video);
    const {presented,seek,pixels} = frameReader(page,view);
    await presented(0);
    for (let i=0;i<view.frames;i++) {
      sample.frames.push(await seek(i));
      sample.rgba.push(await pixels());
    }
    for (const [index,fraction] of [[1,.25],[17,.413],[view.poster_frame,.5],[view.frames-2,.75]]) {
      sample.off_grid.push({index,fraction,time:await seek(index,fraction)});
      assert.equal(await pixels(),sample.rgba[index]);
    }
    try {
      await checkPlayback(page,view,seek,press,sample);
    } catch (error) {
      if (!(error instanceof assert.AssertionError)) throw error;
      sample.playFailure = error.message;
      report.errors.push({width,id,message:error.message});
    }
    await checkPausedFrames(page,view,press,sample);
    await page.evaluate(() => window.closeDirect());
    assert.equal(await page.evaluate(() => live.ObjectURL),0);
  }
  result.urls = await page.evaluate(() => [resourceTotals.created.ObjectURL,resourceTotals.released.ObjectURL]);
  assert.deepEqual(result.urls,[2*choices.choices.length,2*choices.choices.length]);
  await page.close();
}

try {
  browser = await chromium.launch({channel:'chromium',args:mode === 'no-gpu' ? ['--disable-gpu'] : []});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width);
  assert.deepEqual(report.runs[0].films.map(f => f.rgba),report.runs[1].films.map(f => f.rgba));
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  if (error instanceof assert.AssertionError) report.status = 'FAIL';
  report.failure = error.stack || error.message;
  throw error;
} finally {
  await finishCapture(out,report,browser);
}
