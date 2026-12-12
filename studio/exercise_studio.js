import {sha256} from './review/packet.js';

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
  const response = await fetch(path, {cache:'no-store', redirect:'error', ...options});
  if (!response.headers.get('content-type')?.includes('application/json'))
    throw Error('Open Exercise Studio from the local Studio server.');
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'The Studio server could not verify this review.');
  return data;
}

// The server independently validates every request. Check this snapshot before
// rendering any actions, including when a stale tab receives a newer catalog.
async function verifyCatalog(data) {
  if (data.schema !== 'fms-exercise-catalog/1' || data.request_schema !== 'fms-exercise-request/1' ||
      data.run_schema !== 'fms-exercise-run/1' || data.review_schema !== 'fms-exercise-review/1' ||
      !Array.isArray(data.variations) || !data.variations.length)
    throw Error('Unsupported exercise catalog.');
  const seen = new Set();
  const sorted = (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]])) : value;
  for (const {capability_sha256, ...row} of data.variations) {
    const json = JSON.stringify([data.schema, data.request_schema, row], sorted);
    if (await sha256(new TextEncoder().encode(json)) !== capability_sha256 ||
        seen.has(row.variation_id) || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(row.variation_id) ||
        row.public_ready !== false || row.movement_approved !== false || row.appearance_approved !== false ||
        !['generate','review_only','planned'].includes(row.action) ||
        (row.action === 'generate') !== Boolean(Object.keys(row.parameters).length) ||
        (row.action === 'review_only') !== (row.variation_id === 'standing-single-arm-dumbbell-supinated-biceps-curl') ||
        (row.action === 'planned' && (row.formats.length || row.receipts.length)))
      throw Error('The exercise catalog changed or contains unsupported actions. Reload Studio.');
    seen.add(row.variation_id);
  }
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
  history.replaceState(history.state, '', '#' + selected.variation_id);
  for (const button of $('variations').querySelectorAll('button'))
    button.setAttribute('aria-pressed', String(button.value === selected.variation_id));
  $('name').textContent = selected.display_name;
  $('gate').textContent = selected.status;
  $('gate').dataset.warning = String(/BLOCKED|PENDING/.test(selected.status));
  const equipment = Object.entries(selected.equipment).map(([item, count]) =>
    count === 1 ? '1 ' + item : count + ' ' + item + 's').join(', ');
  $('kind').textContent = equipment || 'Bodyweight';
  const rig = selected.rig === 'mpfb-default-163' ? 'MPFB athlete' : selected.rig;
  $('source').textContent = [rig, selected.source].filter(Boolean).join(' · ');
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
  updateResume();
  status('');
}

function parameters() {
  const form = new FormData($('builder'));
  return Object.fromEntries(Object.entries(selected.parameters).map(([name, spec]) =>
    [name, spec.choices.find(value => String(value) === form.get(name))]));
}

function sameSettings(actual, wanted) {
  return actual && typeof actual === 'object' && !Array.isArray(actual) &&
    Object.keys(actual).length === Object.keys(wanted).length &&
    Object.entries(wanted).every(([key,value]) => actual[key] === value);
}

function supportedParameters(values) {
  return values && typeof values === 'object' && !Array.isArray(values) &&
    Object.keys(values).length === Object.keys(selected.parameters).length &&
    Object.entries(selected.parameters).every(([name, spec]) => spec.choices.includes(values[name]));
}

// Remember only an opaque job reference in this history entry. Neither files
// nor verdicts come from browser storage. Returning always checks the server.
function lastRun() {
  const saved = history.state?.runs?.[selected.variation_id];
  if (selected.action !== 'generate' || !saved || typeof saved.run !== 'string' ||
      !/^[a-f0-9]{32}$/.test(saved.run) || saved.capability !== selected.capability_sha256 ||
      !supportedParameters(saved.parameters) || (saved.archive && !fingerprint.test(saved.archive))) return null;
  return saved;
}

function updateResume() {
  const saved = lastRun();
  $('resume').hidden = !saved;
  if (!saved) return;
  const values = Object.entries(selected.parameters).map(([name,spec]) =>
    spec.unit ? saved.parameters[name] + ' ' + spec.unit : saved.parameters[name].replaceAll('-', ' '));
  $('resume').textContent = 'Return to last run · ' + values.join(' · ');
}

function remember(run, parameters, archive = null) {
  const runs = {...history.state?.runs};
  runs[selected.variation_id] = {run, parameters, capability:selected.capability_sha256, archive};
  history.replaceState({runs}, '');
  updateResume();
}

function verifyReview(review) {
  if (review?.schema !== catalog.review_schema || review.variation_id !== selected.variation_id ||
      review.capability_sha256 !== selected.capability_sha256 || review.public_ready !== false ||
      review.status !== selected.status || !fingerprint.test(review.archive_sha256) ||
      review.fps !== selected.fps || !selected.cameras.includes(review.camera) ||
      !Number.isFinite(review.travel_m) || !Array.isArray(review.checks) || !review.checks.length ||
      !supportedParameters(review.parameters))
    throw Error('The archive has a different variation, settings or review status.');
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

async function buildReview(settings, saved) {
  const payload = {schema:catalog.request_schema, variation_id:selected.variation_id, equipment:selected.equipment,
    parameters:settings, capability_sha256:selected.capability_sha256};
  let job = saved ? await request(runPath + '/' + saved.run) :
    await request(runPath, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  const run = saved ? saved.run : job.run;
  if (typeof run !== 'string' || !/^[a-f0-9]{32}$/.test(run)) throw Error('Invalid run ID.');
  let first = true;
  for (;;) {
    if (job.schema !== catalog.run_schema || job.run !== run || job.request?.schema !== payload.schema ||
        Object.keys(job.request).length !== Object.keys(payload).length ||
        job.request.variation_id !== payload.variation_id || job.request.capability_sha256 !== payload.capability_sha256 ||
        !sameSettings(job.request.parameters, settings) || !sameSettings(job.request.equipment, selected.equipment))
      throw Error('The server returned a different exercise run.');
    status(job.stage);
    if (job.state === 'failed') throw Error(job.stage);
    if (job.state === 'ready') break;
    if (!['queued','building'].includes(job.state)) throw Error('Unknown run state.');
    if (first && !saved) remember(run, settings);
    first = false;
    await new Promise(resolve => setTimeout(resolve, 850));
    job = await request(runPath + '/' + run);
  }
  const review = job.review;
  verifyReview(review);
  if (review.run !== run || !sameSettings(review.parameters, settings) ||
      (saved?.archive && review.archive_sha256 !== saved.archive))
    throw Error('The result belongs to a different recipe.');
  if (selected.variation_id === 'air-squat') {
    const base = '/outputs/squat-builds/runs/' + run + '/';
    const folder = review.download.slice(0, review.download.lastIndexOf('/') + 1);
    if (!folder.startsWith(base) || !fingerprint.test(folder.slice(base.length, -1)) ||
        review.download !== folder + 'air-squat-side-' + review.archive_sha256.slice(0,16) + '.zip' ||
        review.poster?.url !== folder + 'squat-technical.png' || review.camera !== 'side')
      throw Error('The squat files belong to a different run.');
  } else if (review.download !== '/outputs/animation-recipes/carry-' + run + '/review.zip' || review.poster) {
    throw Error('The carry files belong to a different run.');
  }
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
  verifyReview(review);
  if ('run' in review || 'download' in review || 'poster' in review)
    throw Error('Expected a portable review from the selected file.');
  if (review.archive_sha256 !== expected || await sha256(await file.arrayBuffer()) !== expected)
    throw Error('The selected ZIP differs from the expected SHA-256.');
  return {review, file};
}

function seek(time) {
  const frame = Math.min(Number($('scrub').max), Math.round(time * current.fps));
  $('scrub').value = frame;
  $('frame').textContent = 'Frame ' + (frame+1) + ' of ' + (Number($('scrub').max)+1) + ' · ' + time.toFixed(3) + ' s';
  preview?.seek(time);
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
  // A missing Three.js install or WebGL context must not prevent local ZIP
  // review. Once a renderer exists any model or clock mismatch is still fatal.
  if (!preview) {
    try {
      const {createPreview} = await import('./exercise_preview.js');
      preview = createPreview($('model-view'));
    } catch (error) {
      console.warn('3D preview unavailable', error);
    }
  }
  if (preview) await preview.load(await blobs.glb.arrayBuffer(), review);
  $('interactive').hidden = !preview;
  $('inspect').textContent = preview ? 'Inspect both views' : 'Inspect recording';
  current = review;
  for (const [name, value] of Object.entries(review.parameters))
    $('builder').elements.namedItem(name).value = String(value);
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
  const hashes = [['ZIP', review.archive_sha256], ...Object.entries(review.members).map(([k,v]) => [k,v.sha256])];
  if (poster) hashes.push(['poster',review.poster.sha256]);
  for (const [name, hash] of hashes) {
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
    parameters:review.parameters, pose:preview?.pose() ?? null, mediaTime:movie.currentTime})};
  const scope = preview ? 'ZIP and preview files verified.' :
    'ZIP and recording verified. Interactive 3D unavailable. Check WebGL and the local Three.js installation.';
  status(scope + ' ' + review.status + '.');
  $('review-title').focus({preventScroll:true});
  $('result').scrollIntoView({block:'start'});
}

async function work(mode) {
  if (busy || selected?.action !== 'generate') return;
  const saved = mode === 'resume' ? lastRun() : null;
  const settings = saved?.parameters ?? parameters();
  busy = true;
  clear();
  $('progress').hidden = false;
  for (const control of document.querySelectorAll('fieldset,form button,#receiver input')) control.disabled = true;
  status(mode === 'open' ? 'Checking the selected archive…' :
    saved ? 'Checking the previous run…' : 'Requesting a local build…');
  try {
    if (mode === 'resume' && !saved) throw Error('The previous run is unavailable.');
    if (saved) {
      for (const [name, value] of Object.entries(settings))
        $('builder').elements.namedItem(name).value = String(value);
    }
    const delivery = mode === 'open' ? await reopen() : await buildReview(settings, saved);
    await show(delivery);
    if (mode !== 'open') remember(delivery.review.run, settings, delivery.review.archive_sha256);
  } catch (error) {
    clear();
    status('NOT VERIFIED. ' + error.message, true);
  } finally {
    $('progress').hidden = true;
    for (const control of document.querySelectorAll('fieldset,form button,#receiver input')) control.disabled = false;
    busy = false;
  }
}

$('builder').onsubmit = event => { event.preventDefault(); work('generate'); };
$('resume').onclick = () => work('resume');
$('receiver').onsubmit = event => { event.preventDefault(); work('open'); };
$('builder').onchange = () => { clear(); status('Settings changed. Generate a new review.'); };
$('file').onchange = () => { clear(); status('Open the selected ZIP to check its contents.'); };
window.addEventListener('pagehide', event => { if (!event.persisted) { clear(); preview?.dispose(); } });

try {
  catalog = await request('/api/exercises');
  await verifyCatalog(catalog);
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
  const initial = location.hash ? catalog.variations.find(row => row.variation_id === location.hash.slice(1)) :
    catalog.variations[0];
  if (initial) choose(initial);
  else status('Unknown exercise. Choose a supported variation.', true);
} catch (error) { status('NOT VERIFIED. ' + error.message, true); }
