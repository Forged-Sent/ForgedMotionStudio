import {reviewable, setupRoute, verifySetup} from './setup-manifest.js';

const $ = id => document.getElementById(id);
const root = new URL('../../', import.meta.url);
const read = path => fetch(new URL(path, root), {cache:'no-store'});
const params = new URLSearchParams(location.search);
const variation = $('variation'), camera = $('camera'), speed = $('speed'), save = $('save');
for (const item of reviewable) variation.add(new Option(item.name, item.id));
variation.value = params.get('item') ?? reviewable[0].id;
camera.value = params.get('camera') ?? 'front';
speed.value = params.get('speed') ?? '1';
let generation = 0;
let objectUrl = null;
let displayed = null;

function clearPreview() {
  const video = $('preview');
  video.pause();
  video.removeAttribute('src');
  video.load();
  video.hidden = true;
  if (objectUrl) URL.revokeObjectURL(objectUrl);
  objectUrl = displayed = null;
  $('placeholder').hidden = false;
  save.disabled = true;
}

function fail(message) {
  generation++;
  clearPreview();
  $('placeholder').textContent = 'Preview unavailable';
  $('gate').textContent = 'Local proof unverified · Human approval pending';
  $('feedback').textContent = 'Not verified. Restore the reviewed files or select a supported view.';
  $('issues').textContent = message;
  $('failure').hidden = false;
}

async function loadPins(name) {
  const path = 'studio/review/' + name;
  try {
    const response = await read(path);
    if (!response.ok) throw Error();
    const data = await response.json();
    if (!data || typeof data !== 'object' || Array.isArray(data)) throw Error();
    return data;
  } catch { throw Error('Fingerprint list unavailable · ' + path); }
}

async function verifiedSelection() {
  const id = variation.value, cameraName = camera.value, rate = Number(speed.value);
  const [evidence, extra] = await Promise.all([loadPins('reviewed-files.json'), loadPins('setup-files.json')]);
  if (Object.keys(extra).some(path => Object.hasOwn(evidence, path))) throw Error('Conflicting fingerprint lists.');
  return verifySetup(id, cameraName, rate, {...evidence, ...extra}, read);
}

function updateAddress() {
  history.replaceState(null, '', new URL(setupRoute(variation.value, camera.value, Number(speed.value)), root));
}

async function openView() {
  const current = ++generation;
  clearPreview();
  $('failure').hidden = true;
  $('placeholder').textContent = 'Checking local files…';
  $('feedback').textContent = 'Checking the proof, recording and license notices…';
  const item = reviewable.find(entry => entry.id === variation.value);
  $('back').href = item ? './?item=' + item.id : './';
  $('proof-title').textContent = item?.name ?? 'Choose a recorded variation';
  $('equipment').replaceChildren(new Option(item ? (item.equipment ? 'Dumbbell · shaft hold' : 'Bodyweight') : 'Unknown'));
  $('gap').textContent = item?.gap ?? '';
  $('view-label').textContent = camera.selectedOptions[0]?.text ?? '';
  $('gate').textContent = 'Experimental · Human approval pending';
  if (!item || !camera.value || !speed.value) return fail('Select a listed variation, camera and playback speed.');
  updateAddress();
  try {
    const {manifest, preview} = await verifiedSelection();
    if (current !== generation) return;
    objectUrl = URL.createObjectURL(preview);
    // A new element isolates queued media events from the previous selection.
    const video = document.createElement('video');
    Object.assign(video, {id:'preview', controls:true, loop:true, muted:true, playsInline:true, preload:'auto'});
    video.setAttribute('controlslist', 'noplaybackrate');
    video.setAttribute('aria-label', item.name + ', ' + camera.value + ' view');
    video.onloadeddata = () => {
      if (current !== generation) return;
      video.playbackRate = Number(speed.value);
      displayed = manifest;
      $('placeholder').hidden = true;
      $('gate').textContent = 'Visual review · ' + manifest.evidence.statuses.visual + '   /   Human · Unapproved';
      $('feedback').textContent = 'Files match the recorded technical pass. Ready to save locally.';
      save.disabled = false;
    };
    video.onerror = () => { if (current === generation) fail('This browser could not decode ' + manifest.presentation.previewPath); };
    $('preview').replaceWith(video);
    video.src = objectUrl;
  } catch (error) { if (current === generation) fail(error.message); }
}

variation.onchange = camera.onchange = $('retry').onclick = openView;
speed.onchange = () => {
  if (!displayed) return openView();
  $('preview').playbackRate = Number(speed.value);
  updateAddress();
  $('feedback').textContent = 'Playback speed updated. Ready to save locally.';
};

save.onclick = async () => {
  const current = generation;
  save.disabled = variation.disabled = camera.disabled = speed.disabled = true;
  $('feedback').textContent = 'Rechecking the evidence before saving…';
  try {
    const {manifest} = await verifiedSelection();
    if (current !== generation) return;
    if (!displayed || JSON.stringify(displayed.evidence) !== JSON.stringify(manifest.evidence)
      || JSON.stringify(displayed.files) !== JSON.stringify(manifest.files)) {
      throw Error('The evidence changed since this preview opened. Recheck the files.');
    }
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify(manifest, null, 2) + '\n'], {type:'application/json'}));
    link.download = variation.value + '-' + camera.value + '-' + manifest.revision.slice(0, 12) + '.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    $('feedback').textContent = 'Manifest prepared for download · ' + manifest.revision.slice(0, 12);
    save.disabled = false;
  } catch (error) { if (current === generation) fail(error.message); }
  finally { variation.disabled = camera.disabled = speed.disabled = false; }
};
openView();
