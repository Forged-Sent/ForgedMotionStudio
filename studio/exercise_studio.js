import {sha256} from './review/packet.js';
import {archiveName, recordingPlayer, reviewChecksum, reviewLink, savedChecksum} from './exercise_recording.js';
import {inputsMatch, recordedInputs, recoveryFor, sourceChecksFor, toolRecovery} from './exercise_sources.js';
import {buildSnapshot, compareBuilds, sameRequest, sameSettings, supportedSettings, tabRuns} from './exercise_runs.js';
import {groupDownloads, matchDownloads} from './exercise_downloads.js';
import {filmControls} from './exercise_films.js';
import {athletePreview} from './athlete_preview.js';

const $ = id => document.getElementById(id);
const lifetime = new AbortController();
const films = filmControls(selection => work('film',selection),() => { clear(); status(''); },lifetime.signal,
  () => player.movie.paused ? player.presentedFrame() : null);
const athlete = athletePreview(lifetime.signal);
const player = recordingPlayer(time => preview?.seek(time), fail);
const runPath = '/api/exercise-runs';
const fingerprint = /^[a-f0-9]{64}$/;
const fileLabels = {glb:'3D model',side:'side MP4',front:'front MP4',poster:'poster'};
const formats = {glb:'model/gltf-binary', video:'video/mp4', poster:'image/png',
  evidence:'application/json', recipe:'application/json', provenance:'application/json'};
let catalog, selected, current, preview, target, busy = false, pendingLink = false;
let sourceChecks, toolsNeeded, sourceQuery = 0;
const urls = new Map();
const drafts = new Map();

function status(text, failed = false) {
  if ($('status').textContent !== text) $('status').textContent = text;
  $('status').dataset.failed = String(failed);
}

function progress(step) {
  const bar = $('progress').querySelector('progress');
  if (step && Number.isSafeInteger(step.total) && step.total > 0 &&
      Number.isSafeInteger(step.count) && step.count >= 0 && step.count <= step.total) {
    bar.max = step.total;
    bar.value = step.count;
    const remaining = step.count === step.total ? ' · Checks still running' : '';
    $('counts').textContent = step.label + ' · ' + step.count + ' of ' + step.total + remaining;
    bar.setAttribute('aria-label', step.label);
  } else {
    bar.removeAttribute('value');
    bar.setAttribute('aria-label', 'Current stage');
    $('counts').textContent = '';
  }
}

async function request(path, options = {}) {
  const response = await fetch(path, {cache:'no-store', redirect:'error', ...options});
  if (!response.headers.get('content-type')?.includes('application/json'))
    throw Error('Open Exercise Studio from the local Studio server.');
  const data = await response.json();
  if (!response.ok) {
    const error = Error(data.error || 'The Studio server could not verify this review.');
    error.status = response.status;
    throw error;
  }
  return data;
}

// The server independently validates every request. Check this snapshot before
// rendering any actions, including when a stale tab receives a newer catalog.
async function verifyCatalog(data) {
  // Only these adapters exist in this client. A recomputed catalog digest
  // alone must never turn a reference or an unfamiliar ID into a builder.
  const adapters = new Map([
    ['air-squat', 'separate'], ['farmers-carry-two-dumbbells', 'shared'],
    ['standing-single-arm-dumbbell-supinated-biceps-curl', 'review_only'],
    ['high-bar-barbell-back-squat', 'planned']
  ]);
  if (data.schema !== 'fms-exercise-catalog/1' || data.request_schema !== 'fms-exercise-request/1' ||
      data.run_schema !== 'fms-exercise-run/1' || data.review_schema !== 'fms-exercise-review/1' ||
      !Array.isArray(data.variations) || data.variations.length !== adapters.size)
    throw Error('Unsupported exercise catalog.');
  const seen = new Set();
  const sorted = (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]])) : value;
  for (const {capability_sha256, ...row} of data.variations) {
    const json = JSON.stringify([data.schema, data.request_schema, row], sorted);
    const adapter = adapters.get(row.variation_id);
    if (!adapter || seen.has(row.variation_id) ||
        await sha256(new TextEncoder().encode(json)) !== capability_sha256 ||
        row.public_ready !== false || row.movement_approved !== false || row.appearance_approved !== false ||
        !['generate','review_only','planned'].includes(row.action) ||
        (row.action === 'generate') !== Boolean(Object.keys(row.parameters).length) ||
        (row.action === 'generate' ? row.camera_archives : row.action) !== adapter ||
        (row.action === 'generate' && (!['shared','separate'].includes(adapter) || row.cameras?.join(',') !== 'side,front')) ||
        (row.action === 'planned' && (row.formats.length || row.receipts.length)))
      throw Error('The exercise catalog changed or contains unsupported actions. Reload Studio.');
    seen.add(row.variation_id);
  }
  await Promise.all(data.variations.map(async row => {
    const exact = await request('/api/exercises/' + row.variation_id);
    if (JSON.stringify(exact, sorted) !== JSON.stringify(row, sorted))
      throw Error('The exercise list differs from the current settings. Reload Studio.');
  }));
}

function displaySources() {
  if (current) {
    const path = current.review.parameters.arm_path ?? null;
    const check = sourceChecks?.find(item => item.arm_path === path);
    const match = inputsMatch(check,current.inputs);
    const label = $('source-match');
    label.dataset.state = sourceChecks === null ? 'pending' : match ? 'checked' : 'unavailable';
    label.textContent = sourceChecks === null ? 'Comparing ZIP inputs with this computer…' :
      match ? 'All ' + check.input_count + ' input records in this ZIP match this computer.' :
      'Local match NOT VERIFIED. ' + (check?.state === 'checked' ?
        'This ZIP lists different build inputs. You can review the saved recording here. Rebuild is unavailable.' :
        'The local build inputs could not be checked.');
    $('repeat').hidden = !!target || !match || !!toolsNeeded;
    $('rebuild').disabled = busy || $('repeat').hidden;
  }
  const button = $('generate');
  button.disabled = true;
  if ($('builder').hidden) return;
  // Read the checked radio even when an in-flight operation disables its fieldset.
  const path = $('parameters').querySelector('[name="arm_path"]:checked')?.value ?? null;
  const match = sourceChecks?.find(item => item.arm_path === path);
  const state = sourceChecks === null ? 'pending' : toolsNeeded ? 'unavailable' : match?.state ?? 'unavailable';
  const toolsOnly = toolsNeeded && match && match.state !== 'unavailable';
  const recovery = toolsOnly ? toolsNeeded : recoveryFor(match);
  const message = {
    pending:'Checking local build inputs…',
    checked:'Local inputs checked · ' + match?.input_count + ' records',
    prepare:'Studio will prepare and check the missing squat model during generation.',
    unavailable:toolsOnly ? (match.input_count ? match.input_count + ' input records checked. ' : '') + toolsNeeded[0] + '.' :
      'Local inputs NOT VERIFIED. ' + (recovery ? recovery[0] + ' missing or changed.' :
        'Studio could not confirm the inputs. Check the local server and try again.')
  };
  $('source-state').textContent = message[state];
  $('source-state').dataset.state = state;
  $('recovery').hidden = !recovery;
  if (!recovery) $('recovery').open = false;
  $('recovery-step').textContent = recovery?.[1] ?? '';
  $('recheck').hidden = $('use-zip').hidden = state !== 'unavailable';
  $('use-low-arm').hidden = state !== 'unavailable' || !!toolsNeeded || path !== 'counterbalance' ||
    !sourceChecks?.some(item => item.arm_path === 'low-arm' && item.state === 'checked');
  button.disabled = busy || !['checked','prepare'].includes(state);
}

async function checkSources() {
  const query = ++sourceQuery;
  const row = selected;
  sourceChecks = null;
  toolsNeeded = null;
  displaySources();
  if (row.action !== 'generate') return;
  try {
    const result = await request('/api/exercises/' + row.variation_id + '/sources');
    if (query !== sourceQuery) return;
    sourceChecks = sourceChecksFor(result,row);
    toolsNeeded = toolRecovery(result);
  } catch {
    if (query !== sourceQuery) return;
    sourceChecks = [];
  }
  displaySources();
}

function clear() {
  films.reset();
  athlete.close();
  $('athlete-compare').hidden = true;
  current = null;
  $('repeat').hidden = $('comparison').hidden = true;
  $('comparison-result').textContent = '';
  $('fit').setAttribute('aria-pressed','false');
  $('other-download').hidden = true;
  $('other-download').onclick = null;
  $('source-match').textContent = '';
  clearBookmark();
  delete window.exerciseReview;
  player.clear();
  preview?.clear();
  for (const url of urls.values()) URL.revokeObjectURL(url);
  urls.clear();
  for (const link of $('result').querySelectorAll('a[download]')) link.removeAttribute('href');
  $('result').hidden = true;
  $('proof').open = false;
}

function fail(error) {
  if (lifetime.signal.aborted) return;
  clear();
  status('NOT VERIFIED. ' + error.message, true);
  $('status').scrollIntoView({block:'nearest'});
}

function working(active, switching = false) {
  busy = active;
  if (switching) films.reset();
  films.working(active);
  progress();
  $('progress').hidden = !active || switching;
  $('result').setAttribute('aria-busy', String(active));
  for (const control of document.querySelectorAll('fieldset,form button,#receiver input,#settings-file,#cameras button,#focus button,#leave-link,#fit,#download-files,#other-download,#forget-files'))
    control.disabled = active;
  $('save-settings').hidden = active;
  $('athlete-open').disabled = $('athlete-compare').disabled = active;
  displaySources();
  if (!active && pendingLink) followLink();
}

function choose(variation, point = null) {
  if (busy) return;
  clear();
  selected = variation;
  target = point;
  films.choose(selected,target);
  athlete.offer(!target && selected.variation_id === 'air-squat');
  $('downloads').hidden = !!target;
  if (!target) history.replaceState(history.state, '', '#' + selected.variation_id);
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
  $('import').hidden = selected.action !== 'generate';
  $('builder').hidden = $('import').hidden || !!target;
  $('settings').hidden = $('builder').hidden;
  $('settings').open = false;
  $('settings-file').value = '';
  $('diagnostic').hidden = selected.action !== 'review_only';
  $('receiver').reset();
  $('import').open = !!target;
  $('hash').readOnly = !!target;
  $('saved-checksum').hidden = !!target;
  $('linked').hidden = $('leave-link').hidden = !target;
  if (target) {
    $('hash').value = target.zip;
    const focus = target.focus ? ' with the ' + target.focus + ' hand in 3D' : '';
    $('linked').textContent = 'Choose the ZIP for the ' + target.camera + ' recording at ' +
      (target.index / selected.fps).toFixed(3) + ' s' + focus + '. The expected SHA-256 comes from this link.';
  }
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
  updateSettings(!target && (drafts.get(selected.variation_id) ?? lastRun()?.parameters));
  updateResume();
  if (!target) checkSources();
  status('');
}

function parameters() {
  const form = new FormData($('builder'));
  return Object.fromEntries(Object.entries(selected.parameters).map(([name, spec]) =>
    [name, spec.choices.find(value => String(value) === form.get(name))]));
}

function buildRequest(row, settings) {
  return {schema:catalog.request_schema, variation_id:row.variation_id, equipment:row.equipment,
    parameters:settings, capability_sha256:row.capability_sha256};
}

function updateSettings(values) {
  const link = $('save-settings');
  link.removeAttribute('href');
  if (values) {
    for (const [name, value] of Object.entries(values))
      $('builder').elements.namedItem(name).value = String(value);
  }
  displaySources();
  if ($('settings').hidden) return;
  // Disabled fieldsets are absent from FormData during resume and ZIP open.
  const settings = values ?? parameters();
  if (!supportedSettings(settings,selected)) return;
  drafts.set(selected.variation_id,settings);
  const json = JSON.stringify(buildRequest(selected,settings), null, 2) + '\n';
  link.href = 'data:application/json;charset=utf-8,' + encodeURIComponent(json);
  link.download = [selected.variation_id,settings.arm_path,settings.duration_s + 's'].filter(Boolean).join('-') + '.json';
}

function runs() {
  return tabRuns(history.state,catalog.variations);
}

function lastRun() {
  const matches = runs().filter(item => item.row === selected);
  return (matches.find(item => !item.saved.archive) ?? matches[0])?.saved;
}

function settingsLabel(row, saved) {
  return Object.entries(row.parameters).map(([name,spec]) =>
    spec.unit ? saved.parameters[name] + ' ' + spec.unit : saved.parameters[name].replaceAll('-', ' ')).join(' · ');
}

function updateResume() {
  const saved = lastRun();
  $('resume').hidden = !saved;
  if (saved) $('resume').textContent = 'Return to last run · ' + settingsLabel(selected,saved);
  const completed = runs().filter(item => item.saved.archive);
  $('recent').hidden = !!target || !completed.length;
  $('recent-count').textContent = completed.length;
  $('recent-list').replaceChildren(...completed.map(({row,saved}) => {
    const button = document.createElement('button');
    button.type = 'button';
    const settings = document.createElement('small');
    settings.textContent = settingsLabel(row,saved);
    button.append(row.display_name,settings);
    button.onclick = () => {
      if (busy || target) return;
      choose(row);
      work('resume',saved);
    };
    return button;
  }));
}

function updateRuns(jobs) {
  const next = tabRuns({jobs},catalog.variations);
  history.replaceState({jobs:next.map(item => item.saved)}, '');
  updateResume();
}

function remember(run, parameters, archive = null, alternate = null) {
  const saved = {run, parameters, capability:selected.capability_sha256, archive, alternate};
  updateRuns([saved,...runs().map(item => item.saved)]);
}

async function pollRun(run) {
  try {
    return await request(runPath + '/' + run);
  } catch (error) {
    if (error.status === 404) updateRuns(runs().map(item => item.saved).filter(item => item.run !== run));
    throw error;
  }
}

function verifyReview(review, row = selected) {
  if (review?.schema !== catalog.review_schema || review.variation_id !== row.variation_id ||
      review.capability_sha256 !== row.capability_sha256 || review.public_ready !== false ||
      review.status !== row.status || !fingerprint.test(review.archive_sha256) ||
      review.fps !== row.fps || !row.cameras.includes(review.camera) ||
      !Number.isFinite(review.travel_m) || !Array.isArray(review.checks) || !review.checks.length ||
      !supportedSettings(review.parameters,row))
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

async function buildReview(settings, saved, original) {
  const payload = buildRequest(selected, settings);
  const headers = {'Content-Type':'application/json'};
  const source = sourceChecks?.find(item => item.arm_path === (settings.arm_path ?? null));
  if (!saved && !['checked','prepare'].includes(source?.state)) throw Error('Check the local build inputs again.');
  if (original && (!sameRequest(payload,original.request) || source.inputs_sha256 !== original.inputs_sha256 ||
      source.input_count !== original.input_count))
    throw Error('The selected settings or inputs changed before rebuilding.');
  // Only a cold parent has no pre-build fingerprint. Resuming a job
  // rechecks its original server record without submitting a new request.
  const pin = !saved && source?.state === 'checked' ? source.inputs_sha256 : null;
  if (pin) headers['X-Exercise-Inputs-SHA256'] = pin;
  let job = saved ? await pollRun(saved.run) :
    await request(runPath, {method:'POST', headers, body:JSON.stringify(payload)});
  const run = saved ? saved.run : job.run;
  if (typeof run !== 'string' || !/^[a-f0-9]{32}$/.test(run)) throw Error('Invalid run ID.');
  let first = true;
  for (;;) {
    if (job.schema !== catalog.run_schema || job.run !== run || !sameRequest(job.request, payload) ||
        (pin && job.inputs_sha256 !== pin) || (original && job.run === original.run) ||
        (first && !saved && job.state !== 'queued'))
      throw Error('The server returned a different exercise run.');
    status(job.stage);
    progress(job.progress);
    if (job.state === 'failed') {
      // A failed new attempt must not replace an earlier completed run.
      // Keep completed references in case their local inputs are restored.
      updateRuns(runs().map(item => item.saved).filter(item => item.run !== run || item.archive));
      // Inputs can disappear between the form check and the queued worker.
      // Keep Generate disabled until the installed files are checked again.
      await checkSources();
      throw Error(job.stage);
    }
    if (job.state === 'ready') break;
    if (!['queued','building'].includes(job.state)) throw Error('Unknown run state.');
    if (first && !saved) remember(run, settings);
    first = false;
    await new Promise(resolve => setTimeout(resolve, 850));
    job = await pollRun(run);
  }
  const review = job.review;
  verifyReview(review);
  if (review.run !== run || !sameSettings(review.parameters, settings) ||
      (saved?.archive && review.archive_sha256 !== saved.archive))
    throw Error('The result belongs to a different recipe.');
  const other = review.alternate;
  if (selected.camera_archives === 'separate') {
    const base = '/outputs/squat-builds/runs/' + run + '/';
    const folder = review.download.slice(0, review.download.lastIndexOf('/') + 1);
    if (!folder.startsWith(base) || !fingerprint.test(folder.slice(base.length, -1)) ||
        review.download !== folder + 'air-squat-side-' + review.archive_sha256.slice(0,16) + '.zip' ||
        review.poster?.url !== folder + 'squat-technical.png' || review.camera !== 'side' ||
        !fingerprint.test(other?.archive_sha256) || other.archive_sha256 === review.archive_sha256 ||
        other.download !== folder + 'air-squat-front-' + other.archive_sha256.slice(0,16) + '.zip')
      throw Error('The squat files belong to a different run.');
  } else if (review.download !== '/outputs/animation-recipes/carry-' + run + '/review.zip' || review.poster) {
    throw Error('The carry files belong to a different run.');
  }
  if (saved?.alternate && other?.archive_sha256 !== saved.alternate)
    throw Error('The second camera differs from the previous run.');
  status('Checking the ZIP, both recordings and preview files…');
  const file = await checkedFile(review.download, review.archive_sha256);
  const alternate = selected.camera_archives === 'separate' && await checkedFile(other.download, other.archive_sha256);
  const poster = review.poster && await checkedFile(review.poster.url, review.poster.sha256);
  return {review, file, poster, alternate};
}

async function reopen() {
  const file = $('file').files[0];
  const expected = $('hash').value.trim().toLowerCase();
  if (target && target.zip !== expected) throw Error('The checksum differs from the saved frame.');
  const review = await portableReview(file,expected,selected);
  const checksum = $('checksum-file').files[0];
  if (checksum) {
    const pin = savedChecksum(await checksum.text(),[selected]);
    if (pin.sha !== expected || pin.camera !== review.camera)
      throw Error('The recording differs from the camera on the saved checksum.');
  }
  return {review,file};
}

async function portableReview(file, expected, row) {
  if (!file?.size || file.size > 32 * 1024 * 1024 || !fingerprint.test(expected))
    throw Error('Choose a ZIP up to 32 MiB and enter the supplied SHA-256.');
  const review = await request('/api/exercise-reviews', {method:'POST', body:file, headers:{
    'Content-Type':'application/zip', 'X-Exercise-Variation':row.variation_id, 'X-Review-SHA256':expected}});
  verifyReview(review,row);
  if ('run' in review || 'download' in review || 'poster' in review)
    throw Error('Expected a portable review from the selected file.');
  if (review.archive_sha256 !== expected || await sha256(await file.arrayBuffer()) !== expected)
    throw Error('The selected ZIP differs from the expected SHA-256.');
  return review;
}

async function checkedMember(file, name, {start, bytes, sha256:hash}) {
  if (!Object.hasOwn(formats, name) || !Number.isSafeInteger(start) || !Number.isSafeInteger(bytes) ||
      start < 0 || bytes < 1 || start + bytes > file.size) throw Error('Invalid packaged ' + name);
  const blob = file.slice(start, start + bytes, formats[name]);
  if (await sha256(await blob.arrayBuffer()) !== hash) throw Error('Changed package member ' + name);
  return blob;
}

function link(name, url, filename) {
  $(name).href = url;
  $(name).download = filename;
}

function clearBookmark() {
  $('bookmark').hidden = true;
  $('frame-link').removeAttribute('href');
}

// Snapshot the presented frame at download time. A moving clock, an in-flight
// seek or a camera change must never relabel a previously downloaded file.
$('archive').onclick = event => {
  clearBookmark();
  if (busy || !current) return event.preventDefault();
  const index = player.presentedFrame();
  if (index == null) return;
  const {camera, archive_sha256} = current.view;
  const parts = [selected.variation_id, 'zip', archive_sha256, camera, index];
  const hand = current.focus !== 'body' ? current.focus : null;
  if (hand) parts.push(hand);
  $('frame-link').href = '#' + parts.join('/');
  $('frame-link').textContent = 'Reopen ' + camera + ' at ' + (index / current.review.fps).toFixed(3) +
    ' s from ZIP' + (hand ? ' · ' + hand + ' hand in 3D' : '');
  $('bookmark').hidden = false;
};

function describeCamera(view) {
  const {review, views} = current;
  clearBookmark();
  current.view = view;
  films.show(review,view,current.originalFilm);
  const label = view.camera === 'front' ? 'Front' : 'Side';
  const combined = selected.camera_archives === 'shared';
  const filename = selected.variation_id + '-' + view.archive_sha256.slice(0, 12);
  $('camera').textContent = views.length === 1 ? label + ' recording' : 'Recording';
  $('cameras').hidden = views.length === 1;
  for (const button of $('cameras').children)
    button.setAttribute('aria-pressed', String(button.value === view.camera));
  $('contents').textContent = combined ? 'Includes both recordings' : 'Includes the ' + view.camera + ' recording';
  link('archive', urls.get(view.archive_sha256), archiveName(selected, view.archive_sha256, view.camera));
  // A plain SHA256SUMS line for this exact download, independent of the
  // current server address. Never use an archive's own claims as its pin.
  const entry = view.archive_sha256 + '  ' + $('archive').download + '\n';
  link('checksum', 'data:text/plain;charset=utf-8,' + encodeURIComponent(entry), $('archive').download + '.sha256');
  link('video', urls.get(view.camera), filename + '-' + view.camera + '.mp4');
  $('video').textContent = label + ' MP4';
  $('hash').value = view.archive_sha256;
  $('hashes').replaceChildren();
  const hashes = [['ZIP', view.archive_sha256], [label + ' MP4', view.video.sha256]];
  if (current.inputs) hashes.push(['Recorded build inputs',current.inputs.inputs_sha256]);
  for (const [key, member] of Object.entries(review.members)) {
    if (key !== 'video') hashes.push([key, member.sha256]);
  }
  if (review.poster) hashes.push(['poster',review.poster.sha256]);
  for (const [name, hash] of hashes) {
    const code = document.createElement('code');
    code.textContent = hash;
    $('hashes').append(name + ' SHA-256', code);
  }
}

function ready() {
  if (!current) return;
  const interactive = preview?.available();
  $('interactive').hidden = !interactive;
  if (!interactive) $('fit').setAttribute('aria-pressed','false');
  $('inspect').textContent = interactive ? 'Inspect both views' : 'Inspect recording';
  const scope = interactive ? 'ZIP and preview files verified.' :
    'ZIP and recording verified. Interactive 3D unavailable. ' +
    (preview ? 'Playback continues on the recording while WebGL recovers.' : 'Check WebGL and the local Three.js installation.');
  status(scope + ' ' + current.review.status + '.');
}

$('fit').onclick = () => {
  if (busy || !current || !preview?.available()) return;
  const fit = $('fit').getAttribute('aria-pressed') !== 'true';
  $('fit').setAttribute('aria-pressed',String(fit));
  $(fit ? 'model-view' : 'interactive').scrollIntoView({block:'start'});
};

// Only this exact timed parent shares the athlete benchmark's clock.
// The independently corrected wrist tracks must never replace the ZIP GLB.
function matchesAthlete(review) {
  return !target && review.variation_id === 'air-squat' && review.fps === 30 &&
    review.parameters.arm_path === 'counterbalance' && review.parameters.duration_s === 4 &&
    review.members.glb.sha256 === '1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf';
}

$('athlete-compare').onclick = () => {
  if (busy || !current || !matchesAthlete(current.review)) return;
  // Freeze the recording on its displayed 30 fps frame, including a pending
  // scrub. Pass seconds directly, without rounding to the preview's 24 fps.
  const camera = current.focus === 'body' ? current.view.camera : current.focus;
  athlete.launch(camera, player.freeze(), true);
};

for (const button of $('cameras').children) {
  button.onclick = async () => {
    if (busy || !current || current.view.camera === button.value) return;
    const view = current.views.find(item => item.camera === button.value);
    if (!view) return;
    working(true, true);
    try {
      await player.switchTo(urls.get(view.camera), current.review);
      describeCamera(view);
      ready();
    } catch (error) {
      fail(error);
    } finally {
      working(false);
    }
  };
}
function focusView(name) {
  current.focus = name;
  if (!preview) return;
  preview.view(name);
  for (const button of $('focus').children)
    button.setAttribute('aria-pressed', String(button.value === name));
  $('focus-note').textContent = name === 'body' ? 'Drag to orbit. Select a hand to follow it.' :
    'Following the athlete’s ' + name + ' hand.' + (selected.equipment.dumbbell ?
      ' Index and middle fingers miss the handle.' : ' Drag to inspect the wrist.');
}
for (const button of $('focus').children) {
  button.onclick = () => {
    if (!busy && current && preview) focusView(button.value);
  };
}

async function checkMedia(row, review, file, alternate) {
  const shared = row.camera_archives === 'shared';
  const other = review.alternate;
  const views = [{camera:review.camera, archive_sha256:review.archive_sha256, video:review.members.video}];
  if (shared || alternate) {
    if (review.camera !== 'side' || other?.camera !== 'front' || !row.cameras.includes(other.camera) ||
        other.video?.sha256 === review.members.video.sha256 ||
        (shared && ('download' in other || other.archive_sha256 !== review.archive_sha256)))
      throw Error('The recordings do not match the selected cameras.');
    views.push(other);
  } else if (other) throw Error('Unexpected camera in a single-recording ZIP.');
  const blobs = {};
  const roles = ['glb','video','recipe','provenance','evidence'];
  if (shared) roles.push('poster');
  if (Object.keys(review.members).length !== roles.length) throw Error('Unexpected set of package members.');
  for (const name of roles) {
    if (!review.members[name]) throw Error('Missing package member ' + name);
    blobs[name] = await checkedMember(file, name, review.members[name]);
  }
  const second = other && await checkedMember(alternate || file, 'video', other.video);
  return {views,blobs,second};
}

async function show({review, file, poster, alternate, originalFilm, filmFrame}) {
  const {views,blobs,second} = await checkMedia(selected,review,file,alternate);
  const other = review.alternate;
  const initial = target ? views.find(view => view.camera === target.camera) : views[0];
  if (target && (!initial || target.zip !== initial.archive_sha256 ||
      target.index >= Math.round(review.parameters.duration_s * review.fps)))
    throw Error('The selected ZIP does not contain this camera and frame.');
  const inputs = await recordedInputs(review,JSON.parse(await blobs.provenance.text()));
  if (review.run) {
    const path = review.parameters.arm_path ?? null;
    const check = () => sourceChecks?.find(item => item.arm_path === path);
    if (check()?.state !== 'checked') await checkSources();
    if (!inputsMatch(check(),inputs)) throw Error('The generated ZIP differs from the local build inputs. Check again.');
  }
  if (poster) blobs.poster = poster;
  lifetime.signal.throwIfAborted();
  // A carry ZIP supplies both recordings. A second squat recording always
  // has its own independently verified archive.
  urls.set(review.archive_sha256, URL.createObjectURL(file));
  urls.set(review.camera, URL.createObjectURL(blobs.video));
  if (other) {
    if (alternate) urls.set(other.archive_sha256, URL.createObjectURL(alternate));
    urls.set(other.camera, URL.createObjectURL(second));
  }
  const filename = selected.variation_id + '-' + review.members.glb.sha256.slice(0, 12);
  for (const [name, blob] of Object.entries(blobs)) {
    if (name === 'video') continue;
    urls.set(name, URL.createObjectURL(blob));
    link(name, urls.get(name), filename + '-' + name + '.' + ({glb:'glb', poster:'png'}[name] ?? 'json'));
  }
  // The build poster can show a different camera and phase. Keep it as a download only.
  $('poster').hidden = !blobs.poster;

  // A missing Three.js install or WebGL context must not prevent local ZIP
  // review. Once a renderer exists any model or clock mismatch is still fatal.
  if (!preview) {
    try {
      const {createPreview} = await import('./exercise_preview.js');
      if (lifetime.signal.aborted) return;
      preview = createPreview($('model-view'), ready);
    } catch (error) {
      console.warn('3D preview unavailable', error);
    }
  }
  if (preview) await preview.load(await blobs.glb.arrayBuffer(), review, lifetime.signal);
  lifetime.signal.throwIfAborted();
  await player.load(urls.get(initial.camera), review, target?.index ?? filmFrame);
  lifetime.signal.throwIfAborted();
  current = {review, views, inputs, originalFilm};
  $('athlete-compare').hidden = !matchesAthlete(review);
  const recordings = views.length === 2 ? 'both recordings' : 'the ' + views[0].camera + ' recording';
  $('repeat-scope').textContent = 'Keep this tab open while Studio compares the 3D model' +
    (blobs.poster ? ', ' + recordings + ' and poster.' : ' and ' + recordings + '.');
  focusView(preview ? target?.focus ?? 'body' : 'body');
  updateSettings(review.parameters);
  $('review-title').textContent = selected.display_name;
  const path = review.parameters.arm_path?.replaceAll('-', ' ');
  $('verdict').textContent = [review.status, path, review.parameters.duration_s + ' s', review.fps + ' fps',
    'Human review pending'].filter(Boolean).join(' · ');
  $('rights').textContent = (review.run ? 'Local sources and packaged notices checked' : 'Packaged notices checked') +
    ' · Motion ' + selected.motion_license + ' · Athlete CC0-1.0 · Redistribution unreviewed';
  $('checks').replaceChildren(...review.checks.map(text => {
    const item = document.createElement('li');
    item.textContent = text;
    return item;
  }));
  describeCamera(initial);
  $('result').hidden = false;
  window.exerciseReview = {snapshot:() => ({variation:review.variation_id, archive:current.view.archive_sha256,
    camera:current.view.camera, video:current.view.video.sha256, parameters:review.parameters,
    pose:preview?.pose() ?? null, mediaTime:player.movie.currentTime})};
  ready();
  $('review-title').focus({preventScroll:true});
  $('result').scrollIntoView({block:'start'});
}

function downloadStatus(message, failed = false) {
  $('download-status').textContent = message;
  $('download-status').dataset.failed = String(failed);
}

function resetDownloads() {
  // The buttons own the only references to inactive files. No media, URLs
  // or verification results are stored in history or browser storage.
  $('download-list').replaceChildren();
  $('download-list').hidden = $('forget-files').hidden = true;
  downloadStatus('');
}

async function openDownload(group, groups) {
  if (busy || target) return;
  const {row,review,file,alternate} = group;
  choose(row);
  working(true);
  status('Checking saved files…');
  try {
    // A selected disk file may no longer be readable when revisited.
    if (await sha256(await file.arrayBuffer()) !== review.archive_sha256 ||
        (alternate && await sha256(await alternate.arrayBuffer()) !== review.alternate.archive_sha256))
      throw Error('The selected files changed. Choose them again.');
    await show(group);
    const other = groups.find(item => item !== group);
    if (other) {
      const button = $('other-download');
      button.textContent = 'Switch to ' + other.row.display_name;
      button.onclick = () => openDownload(other,groups);
      button.hidden = false;
    }
  } catch (error) {
    resetDownloads();
    fail(error);
  } finally {
    working(false);
  }
}

$('forget-files').onclick = () => {
  $('download-form').reset();
  resetDownloads();
  clear();
  status('');
  $('download-files').focus();
};
$('download-files').onchange = () => {
  resetDownloads();
  clear();
  status('');
};
$('download-form').onsubmit = async event => {
  event.preventDefault();
  if (busy || target) return;
  clear();
  resetDownloads();
  working(true);
  status('');
  downloadStatus('Matching ZIPs to checksums…');
  try {
    const pairs = await matchDownloads([...$('download-files').files],catalog.variations);
    const checked = [];
    for (const pair of pairs) {
      downloadStatus('Checking ZIP ' + (checked.length+1) + ' of ' + pairs.length + '…');
      const review = await portableReview(pair.file,pair.sha,pair.row);
      // Verify the receiver's ranges even for the files the user hasn't
      // opened. A failure must withhold the entire new selection.
      await checkMedia(pair.row,review,pair.file);
      checked.push({...pair,review});
    }
    const groups = groupDownloads(checked,catalog.variations);
    const buttons = groups.map(group => {
      const {row,review} = group;
      const button = document.createElement('button');
      button.type = 'button';
      const detail = document.createElement('small');
      const cameras = review.alternate ? 'both cameras' : review.camera;
      detail.textContent = settingsLabel(row,review) + ' · ' + cameras + ' · ' + row.status;
      button.append(row.display_name,detail);
      button.onclick = () => openDownload(group,groups);
      return button;
    });
    $('download-list').replaceChildren(...buttons);
    $('download-list').hidden = $('forget-files').hidden = false;
    downloadStatus('Checksums and packages verified. Choose a review to open.');
  } catch (error) {
    downloadStatus('NOT VERIFIED. ' + error.message,true);
  } finally {
    const changed = pendingLink;
    working(false);
    if (!changed) $('download-list').firstElementChild?.focus();
  }
};

function comparisonSnapshot() {
  return buildSnapshot(buildRequest(selected,current.review.parameters),current);
}

function showComparison(original) {
  const report = compareBuilds(original,comparisonSnapshot());
  const changed = report.different.length > 0;
  const files = (changed ? report.different : report.compared).map(name => fileLabels[name]);
  $('comparison-result').textContent = (changed ? 'Rebuild differs · ' : 'Identical files · ') + files.join(', ');
  $('comparison').dataset.different = String(changed);
  link('save-comparison', 'data:application/json;charset=utf-8,' +
    encodeURIComponent(JSON.stringify(report,null,2) + '\n'), selected.variation_id + '-' +
    report.rebuilt.run.slice(0,12) + '-comparison.json');
  $('comparison').hidden = false;
}

async function work(mode, previous) {
  if (busy || selected?.action !== 'generate' || (target && mode !== 'open')) return;
  if (mode === 'generate' && $('generate').disabled) return;
  if (mode === 'rebuild' && (!current || $('repeat').hidden || $('rebuild').disabled)) return;
  const saved = mode === 'resume' ? previous ?? lastRun() : null;
  const settings = saved?.parameters ?? parameters();
  let original;
  if (mode === 'rebuild') {
    try { original = comparisonSnapshot(); }
    catch (error) { fail(error); return; }
  }
  working(true);
  clear();
  if (mode === 'open' || mode === 'film') checkSources();
  if (mode !== 'open') $('receiver').reset();
  status(mode === 'film' ? 'Opening the selected camera review…' : mode === 'open' ? 'Checking the selected archive…' :
    saved ? 'Checking the previous run…' : original ? 'Rechecking inputs for a fresh build…' : 'Requesting a local build…');
  $('status').scrollIntoView({block:'nearest'});
  try {
    if (mode === 'resume' && !saved) throw Error('The previous run is unavailable.');
    if (saved) updateSettings(settings);
    const delivery = mode === 'film' ? await films.review(previous,portableReview) :
      mode === 'open' ? await reopen() : await buildReview(settings, saved, original);
    await show(delivery);
    if (original) showComparison(original);
    if (delivery.review.run) remember(delivery.review.run, settings, delivery.review.archive_sha256,
      delivery.review.alternate.archive_sha256);
  } catch (error) {
    if ((mode === 'generate' || original) && error.status === 400) await checkSources();
    fail(error);
  } finally {
    working(false);
  }
}

$('builder').onsubmit = event => { event.preventDefault(); work('generate'); };
$('rebuild').onclick = () => work('rebuild');
$('recheck').onclick = async () => {
  const row = selected;
  await checkSources();
  if (row !== selected || busy || target) return;
  if (!$('generate').disabled) {
    status('Inputs available. Check your settings before generating.');
    $('generate').focus();
  } else $('recheck').focus();
};
$('use-low-arm').onclick = () => {
  const low = $('parameters').querySelector('input[value="low-arm"]');
  low.click();
  low.focus();
};
$('use-zip').onclick = () => {
  $('import').open = true;
  $('file').focus();
};
$('resume').onclick = () => work('resume');
$('leave-link').onclick = () => choose(selected);
$('receiver').onsubmit = event => { event.preventDefault(); work('open'); };
$('builder').onchange = () => { clear(); updateSettings(); status('Settings changed.'); };
$('settings-file').onchange = async event => {
  const file = event.target.files[0];
  if (!file || busy || target || selected?.action !== 'generate') return;
  clear();
  working(true);
  status('Checking the saved exercise settings…');
  let row, settings;
  try {
    if (!file.size || file.size > 1024) throw Error('Choose a Studio settings file up to 1 KiB.');
    // Submit the original bytes so duplicate keys cannot disappear in JSON.parse.
    const checked = await request('/api/exercise-requests', {method:'POST', body:file,
      headers:{'Content-Type':'application/json'}});
    const source = JSON.parse(await file.text());
    const candidate = catalog.variations.find(item => item.variation_id === checked.variation_id);
    if (candidate?.action !== 'generate' || !supportedSettings(checked.parameters,candidate) ||
        !sameRequest(checked,buildRequest(candidate,checked.parameters)) || !sameRequest(source,checked))
      throw Error('These settings do not match the current exercise catalog.');
    row = candidate;
    settings = checked.parameters;
  } catch (error) {
    fail(error);
  } finally {
    event.target.value = '';
    const changed = pendingLink;
    working(false);
    if (row && !changed) {
      choose(row);
      updateSettings(settings);
      status('Settings loaded for ' + row.display_name + '. Check the choices, then generate a review.');
      $('generate').focus();
    }
  }
};
$('file').onchange = () => { clear(); status('Open the selected ZIP to check its contents.'); };
$('checksum-file').onchange = async event => {
  const file = event.target.files[0];
  if (!file || busy || target || selected?.action !== 'generate') return;
  clear();
  $('hash').value = '';
  working(true);
  try {
    if (!file.size || file.size > 256) throw Error('Choose a saved Studio checksum file.');
    $('hash').value = reviewChecksum(await file.text(), selected);
    status('Expected checksum loaded. Open the ZIP to verify it.');
  } catch (error) {
    event.target.value = '';
    fail(error);
  } finally {
    working(false);
  }
};
$('hash').oninput = () => {
  $('checksum-file').value = '';
  if (current) clear();
  status('Open the package to verify this checksum.');
};
window.addEventListener('pagehide', event => {
  if (event.persisted || lifetime.signal.aborted) return;
  lifetime.abort();
  preview?.dispose();
  preview = null;
  clear();
});

function followLink() {
  pendingLink = busy;
  if (pendingLink) return;
  try {
    const {variation, target} = reviewLink(location.hash, catalog.variations);
    choose(variation, target);
  } catch (error) {
    fail(error);
    selected = target = null;
    athlete.offer(false);
    $('editor').hidden = true;
    for (const button of $('variations').querySelectorAll('button')) button.setAttribute('aria-pressed', 'false');
  }
}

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
  followLink();
  window.addEventListener('hashchange', followLink);
} catch (error) { status('NOT VERIFIED. ' + error.message, true); }
