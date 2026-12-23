// Private, pre-recorded films use the normal review receiver and player.
// A selection contains identities only. No URL or local path comes from a catalog.
import {sha256} from './review/packet.js';
import {sameRequest, sameSettings, supportedSettings} from './exercise_runs.js';

const endpoint = '/api/exercise-films';
const digest = value => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
const binding = {movementId:'Goblet Squat', equipment:'Bodyweight Only', mapping:'candidate',
  variation_id:'air-squat', displayName:'Bodyweight Squat', weightMode:'none'};
const recovery = {
  setup:'The film library is disconnected. Restart Studio with the private library in studio/README.md. You can still open a saved review ZIP.',
  movements:'Restore the original workout movement list on the Studio computer.',
  recipes:'Restore the matching film catalog and its trusted checksum, then refresh the list.',
  selection:'The selection changed. Refresh the list and open the exact film again.',
  'review-missing':'The camera review is missing. Restore the original ZIP or reconnect its saved build, then refresh the list.',
  'review-changed':'The camera ZIP changed. Restore the original review for this exact film. A new build has a different identity.',
  'poster-missing':'The camera still is missing. Restore the matching picture beside the original review ZIP.',
  'poster-changed':'The camera still changed. Restore the original picture for this camera. The build poster cannot replace it.',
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
      data?.schema !== 'fms-studio-films/1' || data.public_ready !== false || Object.keys(data).length !== 3 ||
      !Array.isArray(data.films) || !data.films.length || data.films.length > 100 ||
      !data.films.every(f => {
        if (!f || Object.keys(f).length !== 7 || Object.keys(f.files_sha256 ?? {}).length !== 3 ||
            ids.has(f.film_id) || reviews.has(f.review_sha256)) return false;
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

// A place selects an existing recording. Its optional checksum can detect a
// changed download after reopening, never authorize one.
const placeError = 'Choose the original place file from Save my place. Keep it separate from build settings.';
const placeHint = 'Pause on a frame to save this view and model choice. Keep the original recording in the library.';

export function placeText(film, frame, includeModel, download = null) {
  const {recipes_sha256, film_id, review_sha256, camera} = film;
  if (![recipes_sha256,film_id,review_sha256].every(digest) || !['front','side'].includes(camera) ||
      !Number.isSafeInteger(frame) || frame < 0 || typeof includeModel !== 'boolean' ||
      !(download === null || digest(download))) throw Error(placeError);
  return JSON.stringify({schema:'fms-studio-place/1',recipes_sha256,film_id,review_sha256,camera,
    frame,include_model:includeModel,download_sha256:download}) + '\n';
}

export async function readPlace(file) {
  try {
    if (file.size > 1024 || !file.size) throw Error();
    const text = await file.text(), record = JSON.parse(text);
    // Exact ASCII output only. Reject duplicate keys, alternate number spellings and a stripped BOM.
    if (file.size === text.length &&
        text === placeText(record,record.frame,record.include_model,record.download_sha256)) return record;
  } catch { /* A local file cannot supply error text. */ }
  throw Error(placeError);
}

export function placeFilm(films, place, fps) {
  const film = films.find(f => f.film_id === place.film_id);
  if (!film || film.recipes_sha256 !== place.recipes_sha256 || film.review_sha256 !== place.review_sha256 ||
      film.camera !== place.camera || !Number.isSafeInteger(place.frame) || place.frame < 0 ||
      !(place.frame < film.request.parameters.duration_s * fps))
    throw Error('This place does not match a frame in this library. Reconnect the original library or choose another film.');
  return film;
}

export function compareRepeat(place, include, actual) {
  if (!place?.download_sha256 || place.include_model !== include) return false;
  if (!digest(actual) || actual !== place.download_sha256)
    throw Error('The download differs from your saved place. Keep the earlier copy closed. ' +
      'Choose the recording again from the list to inspect a new version.');
  return true;
}

export function exportWarning(data, expected) {
  if (data?.schema !== 'fms-film-inputs/1' || data.public_ready !== false || Object.keys(data).length !== 4 ||
      !digest(expected) || data.request_sha256 !== expected) throw Error(recovery.selection);
  const problem = data.export_problem;
  if (problem === null) return '';
  if (!['poster-missing','poster-changed','motion','notices','decoder','verification'].includes(problem))
    throw Error(recovery.verification);
  return 'Open for review only. ' + recovery[problem];
}

export async function checkDownload(copy, delivery) {
  // Compare the entire unopened download, including the executable player.
  if (!delivery || !digest(delivery.sha256) || !copy?.size || copy.size > 33 * 1024 * 1024 ||
      copy.size !== delivery.bytes || await sha256(await copy.arrayBuffer()) !== delivery.sha256)
    throw Error('This copy differs. Keep it closed and use the complete download for this film.');
}

// Use only the bytes that matched the independently reloaded catalog.
// A local copy can feed the ordinary review receiver, never the exporter.
export async function reviewCopy(file, selection, films) {
  if (!films.some(f => sameFilm(f,selection))) throw Error(recovery.selection);
  if (!file?.size || file.size > 32 * 1024 * 1024) throw Error('Choose a review ZIP up to 32 MiB.');
  const bytes = await file.arrayBuffer();
  if (bytes.byteLength !== file.size || await sha256(bytes) !== selection.review_sha256)
    throw Error('This copy does not match. Select the review ZIP for this recording and camera.');
  return new Blob([bytes],{type:'application/zip'});
}

async function request(signal, body) {
  const options = body ? {method:'POST',headers:{'Content-Type':'application/json'},body} : {};
  const response = await fetch(endpoint,{cache:'no-store',redirect:'error',signal,...options});
  if (!response.ok) {
    const problem = (await response.json()).problem;
    if (typeof problem !== 'string' || !Object.hasOwn(recovery,problem)) throw Error(recovery.verification);
    throw Object.assign(Error(recovery[problem]),{problem});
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

export function filmControls(open, clear, lifetime, pausedFrame) {
  const list = $('film-library'), menu = $('film-choice'), panel = $('film-export');
  const link = $('film-save'), model = $('film-model'), pack = $('film-pack');
  const copy = $('film-copy'), placeFile = $('film-place-file');
  let row, choices = [], remembered, active, listing, preparing, locked = false;
  let checking, availability, place, missingReview;
  let delivery, copyCheck = 0;

  function buttons() {
    menu.disabled = locked || !!listing || !choices.length;
    $('film-open').disabled = menu.disabled || !menu.value || !availability;
    $('film-refresh').disabled = locked || !!listing || !!checking;
    $('film-reset-place').hidden = !place;
    $('film-reset-place').disabled = locked || !!listing;
    placeFile.disabled = locked || !!listing;
    $('film-backup-file').disabled = locked || !missingReview;
    $('film-backup').hidden = !missingReview;
    $('film-save-place').disabled = locked || !active?.original;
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
    $('film-warning').hidden = $('film-place').hidden = true;
    message('film-place-status',placeHint);
    $('film-label').textContent = '';
  }

  async function films(signal) {
    return filmChoices(await (await request(signal)).json(),row);
  }

  function cancelCheck() {
    checking?.abort();
    checking = availability = missingReview = null;
    $('film-open').textContent = 'Open film';
  }

  function originals(film) {
    const info = $('film-originals');
    info.open = false;
    info.hidden = !film;
    const files = $('film-source-files');
    files.replaceChildren();
    if (!film) return;
    for (const value of ['air-squat-' + film.camera + '-' + film.review_sha256.slice(0,16) + '.zip',
      film.review_sha256, film.camera + '-bottom.png', film.files_sha256['poster.png']]) {
      const code = document.createElement('code');
      code.textContent = value;
      files.append(code);
    }
  }

  function warning(text) {
    $('film-warning').hidden = !text;
    message('film-warning',text,!!text);
  }

  function available(selection, text) {
    missingReview = null;
    availability = {selection, text};
    const resume = place ? 'Frame ' + (place.frame+1) + (place.include_model ? ' · Include 3D model' : ' · Video only') +
      '. ' : '';
    $('film-open').textContent = place ? 'Open saved frame' : 'Open film';
    message('film-status',resume + (text || 'Original files found. Studio verifies the recording when you open it.'),!!text);
    if (sameFilm(selection,active?.original)) warning(text);
  }

  function unavailable(selection, error) {
    availability = null;
    missingReview = ['review-missing','review-changed'].includes(error.problem) ? selection : null;
    message('film-status',reason(error),true);
    if (sameFilm(selection,active?.original)) warning(reason(error));
  }

  async function checkChoice() {
    cancelCheck();
    const selection = remembered;
    originals(selection);
    if (!selection) {
      buttons();
      message('film-status','Choose a recording to check its files.');
      return;
    }
    const task = checking = new AbortController();
    buttons();
    message('film-status','Checking the camera ZIP and export inputs…');
    const signal = AbortSignal.any([task.signal,AbortSignal.timeout(15000)]);
    try {
      const body = JSON.stringify({action:'check',selection,include_model:false});
      const response = await request(signal,body);
      const text = exportWarning(await response.json(),await sha256(new TextEncoder().encode(body)));
      signal.throwIfAborted();
      if (task !== checking) return;
      available(selection,text);
    } catch (error) {
      if (task !== checking) return;
      unavailable(selection,error);
    } finally {
      if (task === checking) { checking = null; buttons(); }
    }
  }

  async function refresh(file) {
    if (list.hidden || locked) return;
    discard();
    cancelCheck();
    originals(null);
    listing?.abort();
    const task = listing = new AbortController();
    buttons();
    message('film-status','Checking the private film catalog…');
    try {
      if (file) {
        const saved = await readPlace(file);
        if (task !== listing) return;
        place = saved;
      }
      const items = await films(AbortSignal.any([task.signal,AbortSignal.timeout(15000)]));
      if (task !== listing) return;
      choices = items.sort((a,b) => label(a.request.parameters,a.camera).localeCompare(label(b.request.parameters,b.camera)));
      menu.replaceChildren(new Option('Choose a recording',''), ...choices.map(f =>
        new Option(label(f.request.parameters,f.camera),f.film_id)));
      const previous = remembered;
      remembered = choices.find(f => sameFilm(f,previous));
      if (place) {
        try { remembered = placeFilm(choices,place,row.fps); }
        catch (error) {
          remembered = place = null;
          message('film-status',error.message,true);
          return;
        }
      }
      menu.value = remembered?.film_id ?? '';
      if (previous && !remembered) message('film-status',recovery.selection,true);
      else checkChoice();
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
  $('film-refresh').onclick = () => refresh();
  $('film-reset-place').onclick = menu.onchange = () => {
    place = null;
    remembered = choices.find(f => f.film_id === menu.value);
    clear();
    checkChoice();
  };
  placeFile.onchange = () => {
    const file = placeFile.files[0];
    if (!file || locked) return;
    placeFile.value = '';
    remembered = place = null;
    clear();
    refresh(file);
  };
  $('film-open').onclick = () => {
    const selected = choices.find(f => f.film_id === menu.value);
    if (selected && !locked && selected === availability?.selection) open({selection:selected});
  };
  $('film-backup-file').onchange = event => {
    const backup = event.target.files[0];
    event.target.value = '';
    if (backup && !locked && missingReview && menu.value === missingReview.film_id)
      open({selection:missingReview,backup});
  };
  $('film-save-place').onclick = () => {
    if (locked || !active?.original) return;
    const index = pausedFrame();
    if (index == null) {
      message('film-place-status','Pause and wait for the frame to appear, then save your place.',true);
      return;
    }
    const film = active.original;
    const link = document.createElement('a');
    link.download = ['place',film.request.parameters.arm_path,film.request.parameters.duration_s + 's',
      film.camera,model.checked ? 'model' : 'video','frame',index+1].join('-') + '.json';
    const expected = delivery?.sha256 ?? (active.place?.include_model === model.checked ?
      active.place.download_sha256 : null);
    link.href = 'data:application/json;charset=utf-8,' + encodeURIComponent(placeText(film,index,model.checked,expected));
    link.click();
    message('film-place-status','Frame ' + (index+1) + ' · ' + (model.checked ? 'With 3D model' : 'Video only') +
      (expected ? ' · Download checksum saved' : '') + '. Use Load a saved place in the film list to return here.');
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
      $('film-place').hidden = false;
      const {file,hashes} = await transfer(selection,'export',include,signal);
      if (task !== preparing) return;
      const repeated = compareRepeat(active.place,include,hashes.Download);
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
      warning('');
      if (sameFilm(selection,remembered) && !listing && !checking && choices.includes(remembered))
        available(remembered,'');
      message('film-result',(repeated ? 'Matches your saved download' : 'Checked locally') +
        ' · ' + (file.size/1024/1024).toFixed(2) + ' MiB · ' +
        (include ? 'Video, poster and 3D model' : 'Video and poster'));
      pack.textContent = 'Check again';
    } catch (error) {
      if (task !== preparing) return;
      warning('');
      message('film-result',reason(error),true);
      $('film-browse').hidden = list.hidden;
      pack.textContent = 'Try again';
    } finally {
      if (task === preparing) { preparing = null; buttons(); }
    }
  };
  model.onchange = () => { discard(); message('film-place-status',placeHint); };
  $('film-cancel').onclick = () => { discard(); message('film-result','Cancelled. Your recording is still open.'); };
  window.addEventListener('pagehide',() => { cancelCheck(); discard(); });
  return {
    choose(variation, target) {
      cancelCheck();
      listing?.abort();
      listing = null;
      row = variation;
      choices = [];
      remembered = place = null;
      placeFile.value = '';
      list.open = false;
      list.hidden = !!target || row.variation_id !== binding.variation_id;
      menu.replaceChildren();
      message('film-status','');
      buttons();
    },
    async review({selection,backup}, receive) {
      try {
        const signal = AbortSignal.any([lifetime,AbortSignal.timeout(20000)]);
        const file = backup ? await reviewCopy(backup,selection,await films(signal)) :
          (await transfer(selection,'review',false,signal)).file;
        signal.throwIfAborted();
        const review = await receive(file,selection.review_sha256,row);
        matchFilm([selection], review, {archive_sha256:review.archive_sha256,camera:review.camera,
          video:review.members.video},selection);
        return {file, review, originalFilm:selection, filmFrame:place?.frame};
      } catch (error) {
        if (backup) message('film-status',reason(error),true);
        else unavailable(selection,error);
        throw Error(reason(error));
      }
    },
    show(review, view, original) {
      reset();
      if (review.variation_id !== binding.variation_id) return;
      active = {review,view,original,place:original && place};
      panel.hidden = $('film-jump').hidden = false;
      panel.open = !!original;
      if (original) {
        model.checked = place?.include_model ?? false;
        $('film-place').hidden = false;
        if (place) message('film-place-status','Opened at frame ' + (place.frame+1) + '. ' +
          (place.download_sha256 ? 'Prepare this version to compare it with your previous download.' : placeHint));
        warning(missingReview ? 'Viewing your saved copy. Restore the original ZIP and camera still before exporting.' :
          availability?.text ?? '');
        pack.textContent = 'Prepare preview';
      }
      $('film-label').textContent = label(review.parameters,view.camera);
      buttons();
    },
    working(value) { locked = value; buttons(); },
    reset
  };
}
