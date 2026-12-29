// Inspect only the just-issued, hash-checked response. A local file can never supply plans or offsets.
import {checkedFilm} from './consumer_media.js';
import {filmClock} from './consumer_clock.js';
import {recordingPlayer} from './exercise_recording.js';
import {sameRequest, sameSettings} from './exercise_runs.js';
import {sha256} from './review/packet.js';

const mismatch = 'The preview does not match the chosen recordings. Prepare the ZIP again.';
async function checkedRange(file, headers, name, limit, signal) {
  signal.throwIfAborted();
  const number = field => {
    const raw = headers.get('X-' + name + '-' + field);
    if (!/^[1-9][0-9]{0,7}$/.test(raw)) throw Error(mismatch);
    return Number(raw);
  };
  const start = number('Start'), length = number('Bytes');
  if (length > limit || start + length > file.size) throw Error(mismatch);
  const part = file.slice(start,start + length);
  if (await sha256(await part.arrayBuffer()) !== headers.get('X-' + name + '-SHA256')) throw Error(mismatch);
  signal.throwIfAborted();
  return part;
}

export async function previewMedia(file, headers, index, chosen, signal) {
  const planFile = await checkedRange(file,headers,'Plan',2 * 1024 * 1024,signal);
  const plans = JSON.parse(await planFile.text());
  if (!Array.isArray(plans) || plans.length !== chosen.size) throw Error(mismatch);
  const library = await checkedRange(file,headers,'Library',32 * 1024 * 1024,signal);
  const media = new Map();
  for (const plan of plans) {
    const {film, start, members} = plan;
    const id = film.film_id, end = start + film.bundle.bytes;
    const row = index.films.find(item => item.film_id === id);
    if (!row || !chosen.has(id) || media.has(id) || !Number.isSafeInteger(start) || start < 0 ||
        !Number.isSafeInteger(film.bundle.bytes) || end <= start || end > library.size || row.problem !== null ||
        row.public_ready !== false || row.technique_review !== 'pending' ||
        !sameSettings(film.presentation,row.presentation) || !sameSettings(film.binding,row.binding) ||
        !sameSettings(plan.review,row.review))
      throw Error(mismatch);
    const profile = index.variations[row.binding.variation_id].profile;
    const notices = Object.entries(profile.rights.component_notices_sha256);
    if (!sameRequest(film.request,{schema:'fms-exercise-request/1',variation_id:row.binding.variation_id,
        parameters:row.parameters,equipment:profile.equipment,capability_sha256:profile.capability_sha256}) ||
        plan.blocker !== profile.blocker || !notices.length ||
        members.length !== 4 + notices.length + Number(chosen.get(id)) ||
        new Set(members.map(m => m.path)).size !== members.length ||
        !members.some(m => m.role === 'manifest' && m.path === 'manifest.json') ||
        !members.some(m => m.role === 'attribution' && m.path === 'ATTRIBUTION.md') ||
        notices.some(([name,sha]) => !members.some(m =>
          m.role === 'license' && m.path === 'licenses/' + name && m.sha256 === sha))) throw Error(mismatch);
    for (const [role,path] of [['video','preview.mp4'],['poster','poster.png'],['model','model.glb']]) {
      const records = members.filter(m => m.role === role);
      if (role === 'model' && !chosen.get(id)) {
        if (records.length) throw Error(mismatch);
      } else if (records.length !== 1 || records[0].path !== path || records[0].sha256 !== row.media_sha256[path])
        throw Error(mismatch);
    }
    const parts = await checkedFilm(library.slice(start,end),plan,row.binding.movementId,row.binding.equipment,signal);
    media.set(id,{...parts,view:row.presentation,parameters:row.parameters,blocker:plan.blocker});
  }
  return media;
}

export function previewControls() {
  const el = id => document.getElementById(id);
  const menu = el('watch-film'), message = el('watch-status'), screen = el('screen');
  const urls = [];
  let media, loading, observe, label;
  const player = recordingPlayer(() => {
    label = el('frame').textContent;
    clock();
  },fail, frame => observe?.(frame));
  function clock() {
    if (!label) return;
    const waiting = player.movie.seeking || (player.movie.requestVideoFrameCallback &&
      player.presentedFrame() !== Number(el('scrub').value));
    el('frame').textContent = waiting ? 'Seeking…' : label;
    el('scrub').setAttribute('aria-valuetext',el('frame').textContent);
  }
  player.movie.addEventListener('seeked',clock);
  document.addEventListener('visibilitychange',() => { if (document.hidden) player.freeze(true); });

  function stop() {
    loading?.abort();
    observe = loading = label = null;
    player.clear();
    screen.hidden = true;
    el('poster').removeAttribute('src');
    for (const url of urls.splice(0)) URL.revokeObjectURL(url);
    el('midpoint').onclick = null;
    el('scrub').removeAttribute('aria-valuetext');
    message.textContent = el('frame').textContent = el('watch-name').textContent = '';
  }
  function fail() {
    stop();
    menu.value = '';
    message.textContent = 'Could not play this recording. Choose it again or check the saved ZIP in the offline player.';
  }
  menu.onchange = async () => {
    stop();
    const selected = media?.get(menu.value);
    if (!selected) return;
    const {view,parameters,poster,video,blocker} = selected;
    const {signal} = loading = new AbortController();
    message.textContent = 'Opening the checked recording…';
    try {
      urls.push(URL.createObjectURL(video));
      urls.push(URL.createObjectURL(poster));
      const image = el('poster');
      image.src = urls[1];
      observe = filmClock(player,view,signal);
      await Promise.all([image.decode(),player.load(urls[0],{fps:view.fps,parameters})]);
      signal.throwIfAborted();
      if (image.naturalWidth !== view.width || image.naturalHeight !== view.height ||
          player.movie.videoWidth !== view.width || player.movie.videoHeight !== view.height) throw Error(mismatch);
      el('midpoint').onclick = () => {
        player.inspect(view.poster_frame);
        screen.scrollIntoView({block:'start'});
      };
      message.textContent = blocker;
      el('watch-name').textContent = 'Private · ' + menu.selectedOptions[0].text;
      screen.hidden = false;
      el('timing').hidden = false;
      screen.scrollIntoView({block:'start'});
    } catch {
      if (!signal.aborted) fail();
    }
  };
  function clear() {
    stop();
    media = null;
    menu.replaceChildren();
  }
  return {clear, show(items, names) {
    clear();
    media = items;
    menu.add(new Option('Choose a recording',''));
    for (const [id,name] of names) menu.add(new Option(name,id));
  }};
}
