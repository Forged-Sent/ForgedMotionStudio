import {sha256} from './review/packet.js';
import {createPreview} from './exercise_preview.js';

const $ = id => document.getElementById(id);
const movie = document.querySelector('video');
const runPath = '/api/exercise-runs';
const fingerprint = /^[a-f0-9]{64}$/;
const formats = {glb:'model/gltf-binary', video:'video/mp4', poster:'image/png',
  evidence:'application/json', recipe:'application/json', provenance:'application/json'};
let catalog, selected, current, preview, callback, busy = false;
const urls = new Map();

function status(text, failed = false) {
  $('status').textContent = text;
  $('status').dataset.failed = String(failed);
}

async function request(path, options = {}) {
  const response = await fetch(path, {cache:'no-store', ...options});
  if (!response.headers.get('content-type')?.includes('application/json'))
    throw Error('Open Exercise Studio from the local Studio server.');
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'The Studio server could not verify this review.');
  return data;
}

function clear() {
  current = null;
  delete window.exerciseReview;
  movie.pause();
  if (callback != null) movie.cancelVideoFrameCallback(callback);
  callback = null;
  movie.removeAttribute('src');
  movie.removeAttribute('poster');
  movie.load();
  preview?.clear();
  for (const [name, url] of urls) {
    URL.revokeObjectURL(url);
    $(name).removeAttribute('href');
  }
  urls.clear();
  $('result').hidden = true;
  $('proof').open = false;
}

function choose(variation) {
  if (busy) return;
  clear();
  selected = variation;
  history.replaceState(null, '', '#' + selected.variation_id);
  for (const button of $('variations').querySelectorAll('button'))
    button.setAttribute('aria-pressed', String(button.value === selected.variation_id));
  $('name').textContent = selected.display_name;
  $('gate').textContent = selected.status;
  $('gate').dataset.warning = String(/BLOCKED|PENDING/.test(selected.status));
  const equipment = Object.entries(selected.equipment).map(([item, count]) =>
    count === 1 ? '1 ' + item : count + ' ' + item + 's').join(', ');
  $('kind').textContent = equipment || 'Bodyweight';
  $('source').textContent = [selected.rig, selected.source].filter(Boolean).join(' · ');
  $('blocker').textContent = selected.blocker;
  $('builder').hidden = $('import').hidden = selected.action !== 'generate';
  $('diagnostic').hidden = selected.action !== 'review_only';
  $('receiver').reset();
  $('import').open = false;
  $('parameters').replaceChildren();
  for (const [name, spec] of Object.entries(selected.parameters)) {
    const group = document.createElement('fieldset');
    const legend = document.createElement('legend');
    legend.textContent = spec.label;
    group.append(legend);
    for (const [i, value] of spec.choices.entries()) {
      const label = document.createElement('label');
      const input = document.createElement('input');
      Object.assign(input, {type:'radio', name, value, checked:i === 0});
      const text = document.createElement('span');
      text.textContent = spec.unit ? value + ' ' + spec.unit :
        value.replaceAll('-', ' ').replace(/^./, first => first.toUpperCase());
      label.append(input, text);
      group.append(label);
    }
    $('parameters').append(group);
  }
  $('editor').hidden = false;
  status('');
}

function parameters() {
  const form = new FormData($('builder'));
  return Object.fromEntries(Object.entries(selected.parameters).map(([name, spec]) =>
    [name, spec.choices.find(value => String(value) === form.get(name))]));
}

function sameSettings(actual, wanted) {
  return actual && Object.keys(actual).length === Object.keys(wanted).length &&
    Object.entries(wanted).every(([key,value]) => actual[key] === value);
}

async function checkedFile(path, expected) {
  if (!/^\/outputs\/(?:squat-builds\/runs|animation-recipes)\/[a-z0-9/-]+\.(?:zip|png)$/.test(path) ||
      !fingerprint.test(expected)) throw Error('Invalid local delivery address.');
  const response = await fetch(path, {cache:'no-store', redirect:'error'});
  if (!response.ok) throw Error('A generated file is missing.');
  const file = await response.blob();
  if (await sha256(await file.arrayBuffer()) !== expected) throw Error('The generated file changed. Build again.');
  return file;
}

async function generate(settings) {
  const payload = {schema:catalog.request_schema, variation_id:selected.variation_id, equipment:selected.equipment,
    parameters:settings, capability_sha256:selected.capability_sha256};
  let job = await request(runPath, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  const run = job.run;
  if (!/^[a-f0-9]{32}$/.test(run)) throw Error('Invalid run ID.');
  for (;;) {
    if (job.schema !== 'fms-exercise-run/1' || job.run !== run || job.request?.schema !== payload.schema ||
        job.request.variation_id !== payload.variation_id || job.request.capability_sha256 !== payload.capability_sha256 ||
        !sameSettings(job.request.parameters, settings) || !sameSettings(job.request.equipment, selected.equipment))
      throw Error('The server returned a different exercise run.');
    status(job.stage);
    if (job.state === 'failed') throw Error(job.stage);
    if (job.state === 'ready') break;
    if (!['queued','building'].includes(job.state)) throw Error('Unknown run state.');
    await new Promise(resolve => setTimeout(resolve, 850));
    job = await request(runPath + '/' + run);
  }
  const review = job.review;
  if (review?.variation_id !== selected.variation_id || !sameSettings(review.parameters, settings) ||
      !review.download.includes(run + '/')) throw Error('The result belongs to a different recipe.');
  status('Checking the generated ZIP and preview files…');
  const file = await checkedFile(review.download, review.archive_sha256);
  const poster = review.poster && await checkedFile(review.poster.url, review.poster.sha256);
  return {review, file, poster};
}

async function reopen() {
  const file = $('file').files[0];
  const expected = $('hash').value.trim().toLowerCase();
  if (!file?.size || file.size > 32 * 1024 * 1024 || !fingerprint.test(expected))
    throw Error('Choose a ZIP up to 32 MiB and enter the supplied SHA-256.');
  const review = await request('/api/exercise-reviews', {method:'POST', body:file, headers:{
    'Content-Type':'application/zip', 'X-Exercise-Variation':selected.variation_id, 'X-Review-SHA256':expected}});
  if (review.archive_sha256 !== expected || await sha256(await file.arrayBuffer()) !== expected)
    throw Error('The selected ZIP differs from the expected SHA-256.');
  return {review, file};
}

function seek(time) {
  const frame = Math.min(Number($('scrub').max), Math.round(time * current.fps));
  $('scrub').value = frame;
  $('frame').textContent = 'Frame ' + (frame+1) + ' of ' + (Number($('scrub').max)+1) + ' · ' + time.toFixed(3) + ' s';
  preview.seek(time);
}

function presented(_, {mediaTime}) {
  if (!current) return;
  seek(mediaTime);
  callback = movie.requestVideoFrameCallback(presented);
}

$('scrub').oninput = () => {
  movie.pause();
  const time = Number($('scrub').value) / current.fps;
  movie.currentTime = time + .0001;
  seek(time);
};
$('reset').onclick = () => preview.reset();

async function show({review, file, poster}) {
  if (review.variation_id !== selected.variation_id || review.public_ready !== false ||
      review.status !== selected.status || !fingerprint.test(review.archive_sha256))
    throw Error('The archive has a different variation or review status.');
  for (const [name, spec] of Object.entries(selected.parameters)) {
    const value = review.parameters[name];
    if (!spec.choices.includes(value)) throw Error('Unsupported settings in the review.');
    $('builder').elements.namedItem(name).value = String(value);
  }
  const blobs = {archive:file};
  if (poster) blobs.poster = poster;
  for (const [name, {start, bytes, sha256:hash}] of Object.entries(review.members)) {
    if (!Object.hasOwn(formats, name) || !Number.isSafeInteger(start) || !Number.isSafeInteger(bytes) ||
        start < 0 || bytes < 1 || start + bytes > file.size) throw Error('Invalid packaged ' + name);
    const blob = file.slice(start, start + bytes, formats[name]);
    if (await sha256(await blob.arrayBuffer()) !== hash) throw Error('Changed package member ' + name);
    blobs[name] = blob;
  }
  for (const name of ['glb','video','recipe','provenance','evidence'])
    if (!blobs[name]) throw Error('Missing package member ' + name);
  const filename = selected.variation_id + '-' + review.archive_sha256.slice(0, 12);
  for (const [name, blob] of Object.entries(blobs)) {
    const url = URL.createObjectURL(blob);
    urls.set(name, url);
    $(name).href = url;
    $(name).download = filename + '-' + name + '.' + ({archive:'zip', glb:'glb', video:'mp4', poster:'png'}[name] ?? 'json');
  }
  $('poster').hidden = !blobs.poster;
  if (blobs.poster) movie.poster = urls.get('poster');
  await new Promise((resolve,reject) => {
    const timer = setTimeout(() => finish(Error('Recording timed out.')), 20000);
    function finish(error) {
      movie.onloadeddata = movie.onerror = null;
      clearTimeout(timer);
      if (error) reject(error); else resolve();
    }
    movie.onloadeddata = () => finish();
    movie.onerror = () => finish(Error('Recording cannot be decoded.'));
    movie.src = urls.get('video');
  });
  if (Math.abs(movie.duration - review.parameters.duration_s) > .001 || !movie.videoWidth)
    throw Error('The video clock differs from the package.');
  preview ??= createPreview($('model-view'));
  await preview.load(await blobs.glb.arrayBuffer(), review);
  current = review;
  $('scrub').max = Math.round(review.parameters.duration_s * review.fps) - 1;
  $('review-title').textContent = selected.display_name;
  $('camera').textContent = review.camera === 'side' ? 'Side recording' : 'Front recording';
  $('verdict').textContent = review.status + ' · ' + review.parameters.duration_s + ' s · ' + review.fps + ' fps · Human review pending';
  $('checks').replaceChildren(...review.checks.map(text => {
    const item = document.createElement('li');
    item.textContent = text;
    return item;
  }));
  $('hashes').replaceChildren();
  for (const [name, hash] of [['ZIP', review.archive_sha256], ...Object.entries(review.members).map(([k,v]) => [k,v.sha256])]) {
    const code = document.createElement('code');
    code.textContent = hash;
    $('hashes').append(name + ' SHA-256', code);
  }
  $('hash').value = review.archive_sha256;
  $('result').hidden = false;
  seek(0);
  if (movie.requestVideoFrameCallback) callback = movie.requestVideoFrameCallback(presented);
  else movie.ontimeupdate = () => { if (current) seek(movie.currentTime); };
  window.exerciseReview = {snapshot:() => ({variation:review.variation_id, archive:review.archive_sha256,
    parameters:review.parameters, pose:preview.pose(), mediaTime:movie.currentTime})};
  status('ZIP and preview files verified. ' + review.status + '.');
  $('review-title').focus({preventScroll:true});
  $('result').scrollIntoView({block:'start'});
}

async function work(build) {
  if (busy || selected?.action !== 'generate') return;
  const settings = parameters();
  busy = true;
  clear();
  $('progress').hidden = false;
  for (const control of document.querySelectorAll('fieldset,form button,#receiver input')) control.disabled = true;
  status(build ? 'Requesting a local build…' : 'Checking the selected archive…');
  try {
    await show(await (build ? generate(settings) : reopen()));
  } catch (error) {
    clear();
    status('NOT VERIFIED. ' + error.message, true);
  } finally {
    $('progress').hidden = true;
    for (const control of document.querySelectorAll('fieldset,form button,#receiver input')) control.disabled = false;
    busy = false;
  }
}

$('builder').onsubmit = event => { event.preventDefault(); work(true); };
$('receiver').onsubmit = event => { event.preventDefault(); work(false); };
$('builder').onchange = () => { clear(); status('Settings changed. Generate a new review.'); };
$('file').onchange = () => { clear(); status('Open the selected ZIP to check its contents.'); };
window.addEventListener('pagehide', event => { if (!event.persisted) { clear(); preview?.dispose(); } });

try {
  catalog = await request('/api/exercises');
  if (catalog.schema !== 'fms-exercise-catalog/1' || catalog.request_schema !== 'fms-exercise-request/1')
    throw Error('Unsupported exercise catalog.');
  for (const [i, row] of catalog.variations.entries()) {
    const button = document.createElement('button');
    button.type = 'button';
    button.value = row.variation_id;
    button.dataset.number = String(i+1).padStart(2, '0');
    const note = document.createElement('small');
    note.textContent = {generate:'Generate', review_only:'Review ZIP only', planned:'Pending'}[row.action];
    button.append(row.display_name, note);
    button.onclick = () => choose(row);
    $('variations').append(button);
  }
  choose(catalog.variations.find(row => row.variation_id === location.hash.slice(1)) ?? catalog.variations[0]);
} catch (error) { status(error.message, true); }
