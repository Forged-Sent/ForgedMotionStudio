// A separate local benchmark. No package, contact or review verdict changes.
import {sha256} from './review/packet.js';

const base = '../outputs/realistic-athlete/';
const variants = [
  {id:'clothed', label:'Clothed grayscale athlete', folder:'apparel-v4/', file:'apparel.glb',
    sha:'220786bdf5b0ef9b05fc62baf59728d9d19d858323b1dffa107d73ee98c980e4',
    record:'provenance.json', pin:'8f7f3fabcf6c154f2208e9ba8d3d04620cfb61c323c1cbde86796d05244fa739'},
  {id:'gray', label:'Graphite · technical skin', folder:'graphite-v1/', file:'graphite.glb',
    sha:'f32405d1fdfcfea2a80015f0e34ba4b38667914a4bd1e1953edc792116cdd52d',
    record:'provenance.json', pin:'056aa682882f69198748e9ea35f7b4c05b1c850fe10956b1ced14d2c10bdda92'},
  {id:'before', label:'Wrist support · previous skin', folder:'wrist-distal-cycle011/', file:'wrist-supported.glb',
    sha:'60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c',
    record:'review.json', pin:'08517f32aeb79c82412551df9e288bf2b1b30f018035e35083f29b2ccb40fdc9'},
];

async function checked(url, expected, signal) {
  const response = await fetch(url, {signal, cache:'no-store'});
  if (!response.ok) throw Error('Missing local athlete file.');
  const data = await response.arrayBuffer();
  if (await sha256(data) !== expected) throw Error('Athlete file failed its SHA-256 check.');
  return data;
}

async function read(asset, signal) {
  const folder = base + asset.folder;
  const bytes = await checked(folder + asset.record, asset.pin, signal);
  const record = JSON.parse(new TextDecoder().decode(bytes));
  if (record.model.sha256 !== asset.sha || record.appearance !== 'pending' ||
      record.human_review !== 'pending' || record.public_ready !== false ||
      record.variation !== 'air-squat' || record.duration_s !== 4 || record.movement !== 'pending')
    throw Error('Wrong appearance review.');
  const notices = record.notices || record.references.filter(r => r.path.includes('/licenses/') ||
    r.path.endsWith('/ATTRIBUTION.md'));
  await Promise.all(notices.map(r => checked((record.notices ? folder : '../') + r.path, r.sha256, signal)));
  return checked(folder + asset.file, asset.sha, signal);
}

export function athletePreview(lifetime) {
  const el = id => document.getElementById('athlete-' + id);
  const panel = document.getElementById('athlete');
  const fallback = el('fallback');
  const mode = el('mode'), tools = el('tools'), status = el('status');
  const slider = el('time'), play = el('play'), host = el('view');
  const cameras = [...el('cameras').querySelectorAll('button')];
  const prints = cameras.filter(button => button.hasAttribute('data-print'));
  let preview, pending, selected, tick, seconds = 0, camera = 'front';
  function pause() {
    cancelAnimationFrame(tick);
    tick = null;
    play.textContent = 'Play';
  }
  function close() {
    pause();
    delete window.athleteReview;
    pending?.abort();
    preview?.dispose();
    preview = selected = null;
    fallback.hidden = true;
    tools.hidden = true;
    panel.open = false;
    mode.replaceChildren();
    seconds = 0;
    camera = 'front';
  }
  function seek(t) {
    preview.seek(t);
    seconds = t;
    slider.value = t;
    el('seconds').textContent = t.toFixed(2) + ' s';
  }
  function view(id) {
    preview.view(id);
    camera = id;
    for (const b of cameras) b.setAttribute('aria-pressed', String(b.value === id));
  }
  function availability() {
    if (!preview?.available()) {
      pause();
      status.textContent = '3D interrupted. Waiting for graphics recovery.';
    } else if (selected) status.textContent = selected.label + ' · Review pending';
  }
  async function show(initial) {
    pause();
    pending?.abort();
    pending = new AbortController();
    const {signal} = pending;
    mode.disabled = true;
    fallback.hidden = true;
    status.textContent = 'Checking athlete files…';
    try {
      const {createPreview} = await import('./exercise_preview.js');
      let bytes;
      // Discover installed models only on explicit preview. Recheck every switch.
      if (initial) {
        const available = await Promise.allSettled(variants.map(asset => read(asset, signal)));
        if (signal.aborted) return;
        available.forEach((result, i) => {
          if (result.status === 'fulfilled') mode.add(new Option(variants[i].label, variants[i].id));
        });
        if (!mode.length) throw Error('No verified athlete installed.');
        if (mode.value !== 'clothed') {
          status.textContent = 'Clothed preview unavailable. Technical skin views are available separately.';
          fallback.hidden = false;
          return;
        }
        bytes = available[0].value;
      }
      const asset = variants.find(item => item.id === mode.value);
      bytes ??= await read(asset, signal);
      if (signal.aborted) return;
      preview ??= createPreview(host, availability, {neutral:true});
      await preview.load(bytes, {parameters:{duration_s:4},travel_m:0}, signal);
      if (signal.aborted) return;
      seek(seconds);
      for (const button of prints) button.hidden = asset.id !== 'clothed';
      if (prints.some(b => b.hidden && b.value === camera))
        camera = camera === 'back-print' ? 'rear' : 'front';
      view(camera);
      selected = asset;
      window.athleteReview = {snapshot:() => ({model:selected.sha, ...preview.pose()})};
      el('record').href = base + asset.folder + asset.record;
      el('rights').href = base + asset.folder + 'ATTRIBUTION.md';
      el('owner').hidden = asset.id !== 'clothed';
      tools.hidden = false;
      availability();
    } catch (error) {
      if (signal.aborted) return;
      if (selected && preview?.pose()) mode.value = selected.id;
      else {
        tools.hidden = true;
        delete window.athleteReview;
        mode.querySelector('option[value="clothed"]')?.remove();
        fallback.hidden = !mode.length;
      }
      status.textContent = 'NOT VERIFIED. ' + error.message + (tools.hidden ? ' Close and reopen to retry.' :
        ' Still showing ' + selected.label + '.');
    } finally {
      if (!signal.aborted) mode.disabled = false;
    }
  }
  for (const button of cameras) button.onclick = () => view(button.value);
  slider.oninput = () => { pause(); seek(slider.valueAsNumber); };
  play.onclick = () => {
    if (tick != null) return pause();
    const start = performance.now() - seconds * 1000;
    play.textContent = 'Pause';
    function animate(now) {
      seek(((now - start + 4000) % 4000) / 1000);
      tick = requestAnimationFrame(animate);
    }
    tick = requestAnimationFrame(animate);
  };
  mode.onchange = () => show(false);
  fallback.onclick = () => show(false);
  panel.ontoggle = () => {
    if (panel.open && !panel.hidden && !lifetime.aborted) show(true);
    else close();
  };
  lifetime.addEventListener('abort', close, {once:true});
  let first = true;
  return {close, offer(visible) {
    panel.hidden = !visible;
    const requested = new URLSearchParams(location.search).get('athlete');
    if (first && visible && requested !== null) {
      if (prints.some(b => b.value === requested)) camera = requested;
      panel.open = true;
    }
    first = false;
  }};
}
