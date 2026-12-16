// Private, pre-recorded films use the normal review receiver and player.
// A selection contains identities only. No URL or local path comes from a catalog.
import {sha256} from './review/packet.js';
import {sameRequest, sameSettings, supportedSettings} from './exercise_runs.js';

const endpoint = '/api/exercise-films';
const digest = value => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
const binding = {movementId:'Goblet Squat', equipment:'Bodyweight Only', mapping:'candidate',
  variation_id:'air-squat', displayName:'Bodyweight Squat', weightMode:'none'};
const recovery = {
  setup:'The offline library is not connected. Start Studio with the private film library described in studio/README.md.',
  movements:'Restore the original workout movement list on the Studio computer.',
  recipes:'Restore the matching film catalog and its trusted checksum, then refresh the list.',
  selection:'The selection changed. Refresh the list and open the exact film again.',
  'review-missing':'The camera review is missing. Restore its original ZIP in the saved build folder and check that the run is connected.',
  'review-changed':'The camera ZIP changed. Restore the original review for this exact film. A new build has a different identity.',
  'poster-missing':'The camera still is missing. Restore the matching still beside the original review ZIP.',
  'poster-changed':'The camera still changed. Restore the original camera still. The general poster cannot replace it.',
  ambiguous:'More than one connected folder contains this review. Connect only the original source.',
  location:'Restore the original review and camera still in the build folder without file links.',
  motion:'Restore the original synthetic squat motion on the Studio computer.',
  notices:'Restore the matching project and component licenses on the Studio computer.',
  decoder:'Make FFmpeg and ffprobe available to the Studio server and restart it.',
  verification:'Studio could not verify the recording, source or evidence. Check the original build and video tools.',
  package:'Studio could not reopen the delivery. Restore the matching Studio files and try again.',
  busy:'Another film is being checked. Try again shortly.'
};
const $ = id => document.getElementById(id);
const label = (params, camera) => (params.arm_path === 'low-arm' ? 'Low arm' : 'Counterbalance') +
  ' · ' + params.duration_s + ' s · ' + (camera === 'front' ? 'Front' : 'Side');

export function filmChoices(data, row) {
  const ids = new Set(), reviews = new Set();
  if (row.variation_id !== binding.variation_id || row.action !== 'generate' ||
      data?.schema !== 'fms-studio-films/1' || data.public_ready !== false ||
      !Array.isArray(data.films) || !data.films.length || data.films.length > 100 ||
      !data.films.every(f => {
        if (!f || ids.has(f.film_id) || reviews.has(f.review_sha256)) return false;
        ids.add(f.film_id);
        reviews.add(f.review_sha256);
        return sameSettings(f.binding,binding) && row.cameras.includes(f.camera) &&
          supportedSettings(f.request?.parameters,row) &&
          sameRequest(f.request,{schema:'fms-exercise-request/1',variation_id:row.variation_id,
            capability_sha256:row.capability_sha256,equipment:row.equipment,parameters:f.request.parameters}) &&
          f.recipes_sha256 === data.films[0].recipes_sha256 &&
          [f.recipes_sha256,f.film_id,f.review_sha256,...['preview.mp4','model.glb','poster.png']
            .map(key => f.files_sha256?.[key])].every(digest);
      })) throw Error(recovery.recipes);
  return data.films;
}

export function sameFilm(film, prior) {
  return !!prior && film.film_id === prior.film_id && film.recipes_sha256 === prior.recipes_sha256 &&
    film.review_sha256 === prior.review_sha256 && film.camera === prior.camera &&
    sameSettings(film.binding,prior.binding) && sameRequest(film.request,prior.request) &&
    sameSettings(film.files_sha256,prior.files_sha256);
}

export function matchFilm(films, review, view, original) {
  const film = films.find(f => f.review_sha256 === view.archive_sha256);
  if (!film) throw Error('This exact ' + view.camera + ' review is not registered. ' +
    'Open a saved film from the offline library or keep the Studio review ZIP for a separate source check.');
  if (review.public_ready !== false || review.variation_id !== film.request.variation_id ||
      review.capability_sha256 !== film.request.capability_sha256 ||
      !sameSettings(review.parameters,film.request.parameters) || view.camera !== film.camera ||
      review.members.glb.sha256 !== film.files_sha256['model.glb'] ||
      view.video.sha256 !== film.files_sha256['preview.mp4'] ||
      (original && !sameFilm(film,original)))
    throw Error(recovery.selection);
  return film;
}

export async function checkDownload(copy, delivery) {
  // Compare the entire unopened download, including the executable player.
  if (!delivery || !digest(delivery.sha256) || !copy?.size || copy.size > 33 * 1024 * 1024 ||
      copy.size !== delivery.bytes || await sha256(await copy.arrayBuffer()) !== delivery.sha256)
    throw Error('This copy differs. Keep it closed and use the complete download for this film.');
}

async function request(signal, body) {
  const options = body ? {method:'POST',headers:{'Content-Type':'application/json'},body} : {};
  const response = await fetch(endpoint,{cache:'no-store',redirect:'error',signal,...options});
  if (!response.ok) {
    const problem = (await response.json()).problem;
    throw Error(Object.hasOwn(recovery,problem) ? recovery[problem] : recovery.verification);
  }
  return response;
}

async function transfer(selection, action, model, signal) {
  const body = JSON.stringify({action,selection,include_model:model});
  const response = await request(signal,body);
  const header = key => response.headers.get('X-Film-' + key);
  const expected = header('SHA256');
  const size = Number(response.headers.get('Content-Length'));
  if (response.headers.get('Content-Type') !== 'application/zip' || !digest(expected) ||
      header('Request') !== await sha256(new TextEncoder().encode(body)) ||
      !Number.isSafeInteger(size) || size < 1 || size > 33 * 1024 * 1024 ||
      (action === 'review' && expected !== selection.review_sha256)) throw Error(recovery.selection);
  const file = await response.blob();
  signal.throwIfAborted();
  if (file.size !== size || await sha256(await file.arrayBuffer()) !== expected) throw Error(recovery.package);
  signal.throwIfAborted();
  if (action === 'review') return {file};
  const hashes = {Download:expected, 'Media ZIP':header('Bundle'), Catalog:header('Catalog'), Player:header('Player')};
  if (!Object.values(hashes).every(digest)) throw Error(recovery.package);
  return {file, hashes};
}

function message(id, text, failed = false) {
  $(id).textContent = (failed ? 'NOT VERIFIED. ' : '') + text;
  $(id).dataset.failed = String(failed);
}

function reason(error) {
  return error.name === 'TimeoutError' ? 'The check timed out. Try again.' :
    error.name === 'Error' ? error.message : 'Check the local Studio server and try again.';
}

export function filmControls(open, clear, lifetime) {
  const list = $('film-library'), menu = $('film-choice'), panel = $('film-export');
  const link = $('film-save'), model = $('film-model'), pack = $('film-pack');
  const copy = $('film-copy');
  let row, choices = [], remembered, active, listing, preparing, locked = false;
  let delivery, copyCheck = 0;

  function buttons() {
    menu.disabled = locked || !!listing || !choices.length;
    $('film-open').disabled = menu.disabled || !menu.value;
    $('film-refresh').disabled = locked || !!listing;
    pack.disabled = locked || !!preparing || !active;
    $('film-jump').disabled = locked;
    $('film-cancel').hidden = !preparing;
  }

  function discard() {
    preparing?.abort();
    preparing = null;
    delivery = null;
    ++copyCheck;
    copy.value = '';
    message('film-copy-status','');
    $('film-ready').querySelector('details').open = false;
    $('film-browse').hidden = true;
    if (link.hasAttribute('href')) URL.revokeObjectURL(link.href);
    link.removeAttribute('href');
    link.hidden = $('film-ready').hidden = true;
    $('film-hashes').replaceChildren();
    pack.textContent = active?.original ? 'Prepare preview' : 'Check and prepare';
    message('film-result','');
    buttons();
  }

  function reset() {
    active = null;
    discard();
    panel.hidden = $('film-jump').hidden = true;
    panel.open = model.checked = false;
    $('film-label').textContent = '';
  }

  async function films(signal) {
    return filmChoices(await (await request(signal)).json(),row);
  }

  async function refresh() {
    if (list.hidden || locked) return;
    listing?.abort();
    const task = listing = new AbortController();
    buttons();
    message('film-status','Checking the private film catalog…');
    try {
      const items = await films(AbortSignal.any([task.signal,AbortSignal.timeout(15000)]));
      if (task !== listing) return;
      choices = items.sort((a,b) => label(a.request.parameters,a.camera).localeCompare(label(b.request.parameters,b.camera)));
      menu.replaceChildren(new Option('Choose a recording',''), ...choices.map(f =>
        new Option(label(f.request.parameters,f.camera),f.film_id)));
      const previous = remembered;
      remembered = choices.find(f => sameFilm(f,previous));
      menu.value = remembered?.film_id ?? '';
      if (previous && !remembered) message('film-status',recovery.selection,true);
      else message('film-status','The original camera ZIP is checked when you open it.');
    } catch (error) {
      if (task !== listing) return;
      // Keep the user's intent through a missing catalog, never an actionable stale row.
      choices = [];
      menu.replaceChildren(new Option(remembered ? label(remembered.request.parameters,remembered.camera) : 'Unavailable',''));
      message('film-status',reason(error),true);
    } finally {
      if (task === listing) { listing = null; buttons(); }
    }
  }

  list.ontoggle = () => { if (list.open) refresh(); };
  $('film-refresh').onclick = () => { discard(); refresh(); };
  menu.onchange = () => {
    remembered = choices.find(f => f.film_id === menu.value);
    clear();
    message('film-status','The original camera ZIP is checked when you open it.');
  };
  $('film-open').onclick = () => {
    const selected = choices.find(f => f.film_id === menu.value);
    if (selected && !locked) open(selected);
  };
  $('film-jump').onclick = () => {
    panel.open = true;
    panel.querySelector('summary').focus({preventScroll:true});
    panel.scrollIntoView({block:'start'});
  };
  $('film-browse').onclick = () => {
    if (!list.open) list.open = true;
    else refresh();
    list.querySelector('summary').focus({preventScroll:true});
    list.scrollIntoView({block:'center'});
  };
  copy.onclick = () => {
    ++copyCheck;
    copy.value = '';
    message('film-copy-status','');
  };
  copy.onchange = async () => {
    const file = copy.files[0], check = ++copyCheck;
    if (!file || !delivery) return;
    message('film-copy-status','Checking the saved download…');
    try {
      await checkDownload(file,delivery);
      if (check === copyCheck) message('film-copy-status','The saved copy matches this preview, including the player.');
    } catch (error) {
      if (check === copyCheck) message('film-copy-status',error.name === 'Error' ? error.message :
        'Could not read the download. Choose it again.',true);
    }
  };

  pack.onclick = async () => {
    if (locked || preparing || !active) return;
    discard();
    const task = preparing = new AbortController();
    const signal = AbortSignal.any([task.signal,AbortSignal.timeout(100000)]);
    const {review, view, original} = active;
    const include = model.checked;
    buttons();
    message('film-result','Checking the review, still, video and licenses…');
    try {
      const selection = matchFilm(await films(signal),review,view,original);
      signal.throwIfAborted();
      active.original = selection;
      const {file,hashes} = await transfer(selection,'export',include,signal);
      if (task !== preparing) return;
      for (const [name, value] of Object.entries(hashes)) {
        const code = document.createElement('code');
        code.textContent = value;
        $('film-hashes').append(name + ' SHA-256',code);
      }
      link.download = ['private',review.variation_id,review.parameters.arm_path,review.parameters.duration_s + 's',
        view.camera,include ? 'model' : 'video',hashes.Download.slice(0,12)].join('-') + '.zip';
      link.href = URL.createObjectURL(file);
      delivery = {bytes:file.size,sha256:hashes.Download};
      link.hidden = $('film-ready').hidden = false;
      message('film-result','Checked locally · ' + (file.size/1024/1024).toFixed(2) + ' MiB · ' +
        (include ? 'Video, poster and 3D model' : 'Video and poster'));
      pack.textContent = 'Check again';
    } catch (error) {
      if (task !== preparing) return;
      message('film-result',reason(error),true);
      $('film-browse').hidden = list.hidden;
      pack.textContent = 'Try again';
    } finally {
      if (task === preparing) { preparing = null; buttons(); }
    }
  };
  model.onchange = discard;
  $('film-cancel').onclick = () => { discard(); message('film-result','Cancelled. Your recording is still open.'); };
  window.addEventListener('pagehide',discard);
  return {
    choose(variation, target) {
      listing?.abort();
      listing = null;
      row = variation;
      choices = [];
      remembered = null;
      list.open = false;
      list.hidden = !!target || row.variation_id !== binding.variation_id;
      menu.replaceChildren();
      message('film-status','');
      buttons();
    },
    async review(selection, receive) {
      try {
        const {file} = await transfer(selection,'review',false,AbortSignal.any([lifetime,AbortSignal.timeout(20000)]));
        const review = await receive(file,selection.review_sha256,row);
        matchFilm([selection], review, {archive_sha256:review.archive_sha256,camera:review.camera,
          video:review.members.video},selection);
        return {file, review, originalFilm:selection};
      } catch (error) { throw Error(reason(error)); }
    },
    show(review, view, original) {
      reset();
      if (review.variation_id !== binding.variation_id) return;
      active = {review,view,original};
      panel.hidden = $('film-jump').hidden = false;
      panel.open = !!original;
      if (original) pack.textContent = 'Prepare preview';
      $('film-label').textContent = label(review.parameters,view.camera);
      buttons();
    },
    working(value) { locked = value; buttons(); },
    reset
  };
}
