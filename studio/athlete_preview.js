// A separate local benchmark. No package, contact or review verdict changes.
import {athleteFiles, base, proof} from './athlete_evidence.js';

const variants = [
  {id:'clothed', label:'Clothed grayscale athlete', folder:'apparel-v11/', file:'apparel.glb',
    sha:'1d8627330bf8adf70d9ab67a2344f8258b0370d127474b6ce528b1d7fe5f7eaa',
    record:'provenance.json', pin:'98cda273e2f375e43213c9b19a9edfc939a1c709ffe884f078a8571fac843913'},
  {id:'gray', label:'Debug · graphite skin', folder:'graphite-v3/', file:'graphite.glb',
    sha:'d8adfbb7fb20b83e89972f16fd7c912e46495fed9c62b8d617992476bde42acc',
    record:'provenance.json', pin:'9940bd1f4ee59255a01f20fce9ca643fe49c6ecf2501cddaa9cf4513ec972b45'},
  {id:'before', label:'Debug · wrist support', folder:'wrist-distal-cycle011/', file:'wrist-supported.glb',
    sha:'60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c',
    record:'review.json', pin:'08517f32aeb79c82412551df9e288bf2b1b30f018035e35083f29b2ccb40fdc9'},
];

export function athletePreview(lifetime) {
  const el = id => document.getElementById('athlete-' + id);
  const panel = document.getElementById('athlete');
  const fallback = el('fallback'), retry = el('retry'), open = el('open');
  const mode = el('mode'), tools = el('tools'), status = el('status');
  const slider = el('time'), play = el('play'), host = el('view');
  const transport = el('transport'), phase = el('phase'), previous = el('prev'), next = el('next');
  const phases = new Set([...phase.options].map(o => o.value));
  const fps = 24;
  const cameras = [...el('cameras').querySelectorAll('button')];
  const prints = cameras.filter(button => button.hasAttribute('data-print'));
  let preview, pending, selected, tick, seconds = 0, camera = 'front';
  let reveal = false;
  function pause() {
    cancelAnimationFrame(tick);
    tick = null;
    play.textContent = 'Play';
  }
  function release() {
    pause();
    delete window.athleteReview;
    preview?.dispose();
    preview = selected = null;
    fallback.hidden = retry.hidden = true;
    transport.hidden = tools.hidden = true;
    for (const link of tools.querySelectorAll('a')) link.removeAttribute('href');
    el('owner').hidden = el('proof').hidden = true;
    for (const button of prints) button.hidden = true;
  }
  function close() {
    pending?.abort();
    release();
    reveal = false;
    panel.open = false;
    open.setAttribute('aria-expanded','false');
    mode.replaceChildren();
    status.textContent = '';
    el('match').hidden = true;
    el('return').textContent = 'Back to settings';
    seconds = 0;
    camera = 'front';
  }
  function seek(t) {
    preview.seek(t);
    seconds = t;
    slider.value = t;
    el('seconds').textContent = t.toFixed(2) + ' s';
    const frame = String(t * fps);
    phase.value = phases.has(frame) ? frame : '';
    previous.disabled = t <= 0;
    next.disabled = t >= 4;
  }
  function view(id) {
    preview.view(id);
    camera = id;
    for (const b of cameras) b.setAttribute('aria-pressed', String(b.value === id));
  }
  function availability() {
    if (!preview?.available()) {
      pause();
      transport.hidden = tools.hidden = true;
      status.textContent = '3D interrupted. Waiting for graphics recovery.';
    } else if (selected) {
      transport.hidden = tools.hidden = false;
      status.textContent = selected.id === 'clothed' ? 'Model verified · Fit partial · Human review pending' :
        'Technical skin · Review pending';
    }
  }
  async function show(initial) {
    pending?.abort();
    if (initial) {
      release();
      mode.replaceChildren();
    }
    pause();
    pending = new AbortController();
    const {signal} = pending;
    const read = athleteFiles(signal);
    const requested = initial ? 'clothed' : mode.value;
    if (selected) mode.value = selected.id;
    mode.disabled = transport.inert = tools.inert = true;
    fallback.hidden = retry.hidden = true;
    status.textContent = 'Checking model and measurements…';
    let asset, replaced = false;
    try {
      const {createPreview} = await import('./exercise_preview.js');
      if (signal.aborted) return;
      let bytes;
      // Discover installed models only on explicit preview. Recheck every switch.
      if (initial) {
        const available = await Promise.allSettled(variants.map(read));
        if (signal.aborted) return;
        available.forEach((result, i) => {
          if (result.status === 'fulfilled') mode.add(new Option(variants[i].label, variants[i].id));
        });
        if (!mode.length) throw Error('No verified athlete installed.');
        if (available[0].status === 'rejected') throw available[0].reason;
        bytes = available[0].value;
      }
      asset = variants.find(item => item.id === requested);
      bytes ??= await read(asset);
      if (signal.aborted) return;
      preview ??= createPreview(host, availability, {neutral:true});
      await preview.load(bytes, {parameters:{duration_s:4}, travel_m:0, appearance:asset.id,
        insets:asset.id!=='before'}, signal);
      if (signal.aborted) return;
      replaced = true;
      seek(seconds);
      for (const button of prints) button.hidden = asset.id !== 'clothed';
      if (prints.some(b => b.hidden && b.value === camera))
        camera = camera === 'back-print' ? 'rear' : 'front';
      view(camera);
      if (!preview.available()) throw Error('Graphics interrupted during the first draw.');
      selected = asset;
      mode.value = asset.id;
      window.athleteReview = {snapshot:() => {
        const pose = preview.pose();
        return pose && {model:selected.sha, ...pose};
      }};
      el('record').href = base + asset.folder + asset.record;
      el('rights').href = base + asset.folder + 'ATTRIBUTION.md';
      el('owner').hidden = el('proof').hidden = asset.id !== 'clothed';
      if (asset.id === 'clothed') el('measurements').href = proof + 'geometry.json';
      else el('measurements').removeAttribute('href');
      availability();
    } catch (error) {
      if (signal.aborted) return;
      if (asset) mode.querySelector('option[value="' + asset.id + '"]')?.remove();
      if (!replaced && selected && selected !== asset && preview?.pose()) {
        mode.value = selected.id;
      } else {
        // Do not expose an unrendered option or auto-open a bare body.
        release();
        mode.querySelector('option[value="clothed"]')?.remove();
        fallback.hidden = !mode.length;
      }
      retry.hidden = false;
      status.textContent = 'NOT VERIFIED. ' + error.message + (selected ? ' Still showing ' + selected.label + '.' :
        mode.length ? ' Only the technical skin comparison is available.' : '');
    } finally {
      if (!signal.aborted) {
        mode.disabled = transport.inert = tools.inert = false;
        // Direct athlete links start below the authoring form. Reveal the
        // loaded controls once, without moving the page during comparisons.
        if (reveal) {
          panel.querySelector('summary').focus({preventScroll:true});
          panel.scrollIntoView({block:'start'});
        }
        reveal = false;
      }
    }
  }
  for (const button of cameras) button.onclick = () => view(button.value);
  slider.oninput = () => { pause(); seek(slider.valueAsNumber); };
  // Step to the adjacent recording instant even after a free scrub between
  // frames. The closed endpoint is inspectable but is not a 97th video frame.
  function frame(index) {
    pause();
    seek(Math.max(0, Math.min(4, index / fps)));
  }
  previous.onclick = () => frame(Math.ceil(seconds * fps) - 1);
  next.onclick = () => frame(Math.floor(seconds * fps) + 1);
  phase.onchange = () => frame(Number(phase.value));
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
  fallback.onclick = () => { reveal = true; show(false); };
  retry.onclick = () => show(true);
  panel.ontoggle = () => {
    if (panel.open && !panel.hidden && !lifetime.aborted) {
      open.setAttribute('aria-expanded','true');
      show(true);
    }
    else close();
  };
  function launch(view = 'front', time = 0, match = false) {
    if (panel.hidden || lifetime.aborted) return;
    reveal = true;
    camera = view;
    seconds = time;
    el('match').hidden = !match;
    el('return').textContent = match ? 'Back to recording' : 'Back to settings';
    if (panel.open) show(true);
    else panel.open = true;
  }
  open.onclick = () => launch();
  el('return').onclick = () => {
    const target = el('match').hidden ? open : el('compare');
    close();
    target.focus();
  };
  lifetime.addEventListener('abort', close, {once:true});
  let first = true;
  return {close, launch, offer(visible) {
    panel.hidden = open.hidden = !visible;
    const query = new URLSearchParams(location.search);
    const requested = query.get('athlete');
    if (first && visible && requested !== null) {
      const index = query.get('frame');
      launch(cameras.some(b => b.value === requested) ? requested : 'front',
        /^\d{1,2}$/.test(index) && Number(index) <= 4 * fps ? Number(index) / fps : 0);
    }
    first = false;
  }};
}
