// Studio accepts choices, never paths, verdicts or files to fold into a batch.
import {selectionText, filmsFor} from './consumer_authoring.js';
import {checkDownload} from './exercise_films.js';
import {previewControls, previewMedia} from './exercise_export_preview.js';
import {sha256} from './review/packet.js';

const endpoint = '/api/exercise-batch';
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const hash = text => sha256(new TextEncoder().encode(text));
const recovery = {
  setup:'The export catalog is disconnected. Ask the Studio operator to connect the authoring catalog and film library, then reconnect.',
  snapshot:'Reconnect the original catalog folder and its checksum. Both the catalog and its page must match.',
  recipes:'Restore the registered film list and its checksum on the Studio computer.',
  inputs:'The local installation differs from this catalog. Restore its original sources and diagnostic reviews or start with a new catalog.',
  movements:'Restore the original movement list on the Studio computer.',
  workouts:'Restore the original workout plan on the Studio computer.',
  selection:'Reopen the original selection with its checksum or choose the recordings again.',
  'review-missing':'Reconnect the saved build or restore its original camera ZIP.',
  'review-changed':'The camera ZIP changed. Restore the original recording. A new build has a different identity.',
  'poster-missing':'Restore the original camera still beside its review ZIP.',
  'poster-changed':'The camera still changed. Restore the original picture for this camera.',
  'squat-motion':'Restore the original squat motion on the Studio computer.',
  motion:'Restore the original movement source on the Studio computer.',
  notices:'Restore the project and component license files on the Studio computer.',
  decoder:'Reconnect the Studio video tools (FFmpeg and ffprobe).',
  ambiguous:'Connect only one copy of the original build.',
  location:'Reconnect the original build folder without file links.',
  busy:'Studio is checking another export. Try again when it finishes.',
  size:'Choose fewer recordings or 3D models. For larger batches use the Studio export command.',
  package:'Studio could not check the video, poster or package. Check the original files, video tools and free space.',
  transfer:'The response did not match this selection. Retry with the original catalog.',
  network:'Check the local Studio connection and try again.'
};

function label(film) {
  const {arm_path, duration_s} = film.parameters;
  const arms = arm_path === 'low-arm' ? 'Low arm' : arm_path === 'counterbalance' ? 'Counterbalance' : arm_path;
  return [arms, duration_s + ' s', film.presentation.camera].filter(Boolean).join(' · ');
}

export function guidance(problem, films) {
  const code = problem?.problem;
  if (typeof code !== 'string' || !Object.hasOwn(recovery,code)) return recovery.package;
  const film = films.find(row => row.film_id === problem.film_id);
  return film ? label(film) + '. ' + recovery[code] : recovery[code];
}

export async function restoreSelection(file, expected, index, pin) {
  if (!file?.size || file.size > 65536 || !digest(expected)) throw Error(recovery.selection);
  const bytes = await file.arrayBuffer();
  if (bytes.byteLength !== file.size || await sha256(bytes) !== expected) throw Error(recovery.selection);
  const text = new TextDecoder().decode(bytes);
  const saved = JSON.parse(text);
  const chosen = new Map(saved.films.map(row => [row.film_id, row.include_model]));
  // Recreate the exact ASCII bytes, including order and field names. A BOM, duplicate or
  // silently substituted setup cannot be normalized into a valid choice.
  if (text.length !== bytes.byteLength || selectionText(index,pin,chosen) !== text) throw Error(recovery.selection);
  return chosen;
}

async function checkedBody(response, type, header, limit) {
  const checksum = response.headers.get(header);
  const length = Number(response.headers.get('Content-Length'));
  if (response.status !== 200 || response.headers.get('Content-Type') !== type || !digest(checksum) ||
      !Number.isSafeInteger(length) || length < 1 || length > limit) throw Error(recovery.transfer);
  const bytes = await response.arrayBuffer();
  if (bytes.byteLength !== length || await sha256(bytes) !== checksum) throw Error(recovery.transfer);
  return {bytes,checksum};
}

export async function checkedBatch(response, request, prior) {
  const header = name => response.headers.get(name);
  const batch = header('X-Batch-SHA256');
  const {films,catalog_sha256} = JSON.parse(request);
  if (!digest(batch) || header('X-Film-Request') !== await hash(request) ||
      header('X-Authoring-SHA256') !== catalog_sha256 || header('X-Batch-Films') !== String(films.length) ||
      header('X-Batch-Models') !== String(films.filter(f => f.include_model).length)) throw Error(recovery.transfer);
  const {bytes,checksum} = await checkedBody(response,'application/zip','X-Film-SHA256',33 * 1024 * 1024);
  if (prior && (prior.sha256 !== checksum || prior.batch !== batch))
    throw Error('The repeat differs from the first download. Keep both closed and check the Studio installation.');
  return {file:new Blob([bytes],{type:'application/zip'}),sha256:checksum,batch,bytes:bytes.byteLength};
}

const el = id => document.getElementById(id);
function add(parent, tag, text) {
  const child = document.createElement(tag);
  if (text) child.textContent = text;
  parent.append(child);
  return child;
}

async function send(signal, films, options = {}) {
  const response = await fetch(endpoint,{cache:'no-store',redirect:'error',signal,...options});
  if (!response.ok) throw Error(guidance(await response.json(), films));
  return response;
}

function report(error) {
  return 'NOT VERIFIED. ' + (error.name === 'TimeoutError' ? 'The check timed out. Try again.' :
    error.name === 'Error' ? error.message : recovery.network);
}

function editor(index, pin) {
  const choices = el('choices'), link = el('download'), prepare = el('prepare');
  const preview = previewControls();
  const rows = new Map(), previous = new Map();
  let chosen = new Map(), serial = 0, checking = 0, task, draft, delivery;
  el('catalog-pin').textContent = pin;
  function status(text, failed = false) {
    el('status').textContent = text;
    el('status').dataset.failed = String(failed);
  }
  function discard() {
    task?.abort();
    preview.clear();
    task = delivery = null;
    checking++;
    if (link.hasAttribute('href')) URL.revokeObjectURL(link.href);
    link.removeAttribute('href');
    link.removeAttribute('download');
    el('copy').value = '';
    for (const id of ['check-state','download-pin','batch-pin','watch']) el(id).textContent = '';
    el('ready').hidden = el('cancel').hidden = true;
    prepare.hidden = false;
    prepare.disabled = !draft;
    status('');
  }

  async function update(message = '') {
    const revision = ++serial;
    draft = null;
    discard();
    el('save-options').hidden = true;
    el('save').removeAttribute('href');
    el('selection-pin').textContent = '';
    el('load').disabled = false;
    el('restore-state').textContent = '';
    el('count').textContent = chosen.size + (chosen.size === 1 ? ' recording' : ' recordings');
    el('clear').disabled = !chosen.size;
    el('summary').replaceChildren();
    el('hint').hidden = !!chosen.size;
    prepare.textContent = 'Prepare ZIP';
    for (const [id,{pick,model,film}] of rows) {
      pick.checked = chosen.has(id);
      model.checked = chosen.get(id) === true;
      model.parentElement.hidden = !pick.checked;
      if (pick.checked) add(el('summary'),'li',label(film) + (model.checked ? ' · MP4 + GLB' : ' · MP4'));
    }
    if (!chosen.size) return;
    try {
      const text = selectionText(index,pin,chosen);
      const checksum = await hash(text);
      if (revision !== serial) return;
      draft = {text,checksum};
      el('save').href = 'data:application/json;charset=utf-8,' + encodeURIComponent(text);
      el('selection-pin').textContent = checksum;
      el('save-options').hidden = false;
      prepare.disabled = false;
      status(message);
    } catch {
      if (revision === serial) status('Selection unavailable. Clear it and try again.',true);
    }
  }

  for (const pair of index.pairs) {
    const matches = filmsFor(index,pair);
    if (!matches.length) continue;
    add(choices,'h2',pair.displayName);
    add(choices,'p',pair.movementId + ' · ' + pair.equipment + ' · Candidate only');
    for (const film of matches) {
      const id = film.film_id;
      if (film.problem !== null) {
        add(choices,'p',guidance({film_id:id,problem:film.problem},[film])).className = 'warning';
        continue;
      }
      const card = add(choices,'div');
      card.className = 'choice';
      const control = (name, accessible) => {
        const title = add(card,'label'), input = add(title,'input');
        input.type = 'checkbox';
        input.setAttribute('aria-label',accessible);
        title.append(name);
        return input;
      };
      const pick = control(label(film),label(film));
      const model = control('+ 3D','Include 3D model for ' + label(film));
      rows.set(id,{pick,model,film});
      pick.onchange = model.onchange = () => {
        if (pick.checked) chosen.set(id,model.checked);
        else chosen.delete(id);
        update();
      };
    }
  }
  if (!rows.size) add(choices,'p','No recordings are available. Check the sources and rebuild the catalog.');
  el('clear').onclick = () => { chosen.clear(); update(); };
  el('load').onclick = async () => {
    const revision = ++serial;
    draft = null;
    discard();
    el('load').disabled = true;
    el('restore-state').textContent = 'Checking the selection…';
    try {
      const replacement = await restoreSelection(el('selection').files[0],el('expected').value.trim(),index,pin);
      if (revision !== serial) return;
      chosen = replacement;
      el('selection').value = el('expected').value = '';
      el('restore').open = false;
      await update('Saved choices loaded. Review the list before preparing your ZIP.');
    } catch {
      if (revision !== serial) return;
      await update();
      if (revision + 1 === serial) el('restore-state').textContent =
        'NOT VERIFIED. Use the original selection and checksum for this catalog. Your choices are unchanged.';
    }
  };
  el('selection').onchange = el('expected').oninput = () => update();
  prepare.onclick = async () => {
    if (!draft || task) return;
    discard();
    const {text,checksum} = draft, prior = previous.get(checksum);
    const current = task = new AbortController();
    const signal = AbortSignal.any([current.signal,AbortSignal.timeout(180000)]);
    prepare.hidden = true;
    el('cancel').hidden = false;
    status('Checking source files and decoding all selected recordings. This can take a minute.');
    try {
      const response = await send(signal,index.films,{method:'POST',body:text,
        headers:{'Content-Type':'application/json','X-Selection-SHA256':checksum}});
      const result = await checkedBatch(response,text,prior);
      signal.throwIfAborted();
      const media = await previewMedia(result.file,response.headers,index,chosen,signal);
      signal.throwIfAborted();
      if (current !== task) return;
      preview.show(media,index.films.filter(f => chosen.has(f.film_id)).map(f => [f.film_id,label(f)]));
      delivery = {sha256:result.sha256,bytes:result.bytes,batch:result.batch};
      previous.set(checksum,delivery);
      link.download = 'private-workout-' + delivery.sha256.slice(0,12) + '.zip';
      link.href = URL.createObjectURL(result.file);
      el('download-pin').textContent = delivery.sha256;
      el('batch-pin').textContent = delivery.batch;
      const first = index.films.find(f => chosen.has(f.film_id));
      el('watch').textContent = 'To watch ' + label(first) + ', choose ' + first.binding.equipment +
        ', a highlighted day and ' + first.binding.displayName + '.';
      el('ready').hidden = false;
      status((prior ? 'Matches the first download' : 'Checked locally') +
        ' · ' + (delivery.bytes / 1048576).toFixed(2) + ' MiB');
      prepare.textContent = 'Prepare again';
    } catch (error) {
      if (current !== task) return;
      status(report(error),true);
      prepare.textContent = 'Try again';
    } finally {
      if (current === task) {
        task = null;
        el('cancel').hidden = true;
        prepare.hidden = false;
      }
    }
  };
  el('cancel').onclick = () => {
    discard();
    status('Download cancelled. Your choices are unchanged. Studio may still be finishing the check.');
  };
  el('copy').onchange = async event => {
    const file = event.target.files[0], token = ++checking;
    const state = el('check-state');
    event.target.value = '';
    state.textContent = '';
    if (!file || !delivery) return;
    try {
      await checkDownload(file,delivery);
      if (token !== checking) return;
      state.dataset.ok = 'true';
      state.textContent = 'This copy matches the complete download.';
    } catch {
      if (token !== checking) return;
      state.dataset.ok = 'false';
      state.textContent = 'This copy differs. Keep it closed and download the ZIP again.';
    }
  };
  window.addEventListener('pagehide',() => { serial++; discard(); });
  window.addEventListener('pageshow',event => { if (event.persisted) update(); });
  update();
}

async function connect() {
  el('retry').hidden = true;
  el('connection').textContent = 'Checking the saved catalog…';
  try {
    const response = await send(AbortSignal.timeout(20000),[]);
    const {bytes,checksum} = await checkedBody(response,'application/json','X-Authoring-SHA256',4 * 1024 * 1024);
    const index = JSON.parse(new TextDecoder().decode(bytes));
    if (index.schema !== 'fms-authoring-catalog/1' || index.public_ready !== false ||
        index.development_only !== true || index.technique_review !== 'pending' ||
        Object.values(index.review).some(value => value !== false)) throw Error(recovery.snapshot);
    editor(index,checksum);
    el('connect').hidden = true;
    el('workspace').hidden = false;
  } catch (error) {
    el('connection').textContent = report(error);
    el('retry').hidden = false;
  }
}
if (typeof document !== 'undefined') {
  el('retry').onclick = connect;
  connect();
}
