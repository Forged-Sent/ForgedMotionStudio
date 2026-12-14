// A separate local benchmark. No package, contact or review verdict changes.
import {athleteFiles, base, proofFolder} from './athlete_evidence.js';

const graphite = {id:'gray', label:'Debug · graphite skin', folder:'graphite-v3/', file:'graphite.glb',
  sha:'d8adfbb7fb20b83e89972f16fd7c912e46495fed9c62b8d617992476bde42acc',
  record:'provenance.json', pin:'9940bd1f4ee59255a01f20fce9ca643fe49c6ecf2501cddaa9cf4513ec972b45'};
const benchmarks = [
  {id:'clothed', label:'Clothed grayscale athlete', folder:'apparel-v11/', file:'apparel.glb',
    sha:'1d8627330bf8adf70d9ab67a2344f8258b0370d127474b6ce528b1d7fe5f7eaa',
    record:'provenance.json', pin:'98cda273e2f375e43213c9b19a9edfc939a1c709ffe884f078a8571fac843913'},
  graphite,
  {...graphite, id:'muscle', label:'Debug · muscle overlay'},
  {id:'before', label:'Debug · wrist support', folder:'wrist-distal-cycle011/', file:'wrist-supported.glb',
    sha:'60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c',
    record:'review.json', pin:'08517f32aeb79c82412551df9e288bf2b1b30f018035e35083f29b2ccb40fdc9'},
];
const studies = [
  {id:'fit', revision:'v13', label:'Neutral fit study · v13', folder:'apparel-v13/', file:'apparel.glb',
    sha:'a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7',
    record:'provenance.json', pin:'be640adc50497c97fa898e26c251bd565b508a1023f288dc7d77a785d5f02678'},
  {id:'fit', revision:'v14', label:'Shorts fit study · v14', folder:'apparel-v14/', file:'apparel.glb',
    sha:'4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6',
    record:'provenance.json', pin:'034341b25681add310e143d85a4917f581d3578a0a589952d7a80072dddc926d'},
  {id:'fit', revision:'v15', label:'Cuff strain study · v15', folder:'apparel-v15/', file:'apparel.glb',
    sha:'e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd',
    record:'provenance.json', pin:'6987b489a39a82aebd394d2604ca97479eed631de192a12ea4667869cdb5de48'},
  {id:'fit', revision:'v16', label:'Sliding cuff study · v16', folder:'apparel-v16/', file:'apparel.glb',
    sha:'ee38a48ad3036c3cd7331f117fb259f7f8d740a4b3a588418716ddd9f6610fbb',
    record:'provenance.json', pin:'c91f56bf3fe1a121bd1b75a227cc7a5fc2d28ce48111f887353db4186465e4a0'}
];
const dressed = asset => asset.id === 'clothed' || asset.id === 'fit';

export function athletePreview(lifetime) {
  // Candidate discovery is opt-in. All ordinary Studio and recording links
  // retain the pinned v11 default even if the study is locally installed.
  const revision = new URLSearchParams(location.search).get('fit');
  const variants = [...studies.filter(asset=>asset.revision===revision), ...benchmarks];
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
  const inspector = el('print'), detail = el('detail'), unlit = el('unlit');
  let measurements, zoom = false, flat = false;
  let preview, pending, discovery, selected, tick, seconds = 0, camera = 'front';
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
    measurements = null;
    inspector.hidden = true;
    flat = false;
    el('swatches').replaceChildren();
    fallback.hidden = retry.hidden = true;
    transport.hidden = tools.hidden = true;
    for (const link of tools.querySelectorAll('a')) link.removeAttribute('href');
    el('owner').hidden = el('proof').hidden = true;
    for (const button of prints) button.hidden = true;
  }
  function close() {
    discovery?.abort();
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
    zoom = false;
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
    const atPrint = measurements && prints.some(b => b.value === id);
    inspector.hidden = !atPrint;
    if (atPrint) {
      const front = id === 'chest';
      const panel = measurements.panels[front ? 'chest' : 'back'];
      const size = panel.size_mm.map(n=>Math.round(n*10)/10).join(' × ');
      el('placement').textContent = (front ? 'Left chest' : 'Center back') +
        ' · ' + size + ' mm panel at rest · Median sRGB';
      const swatches = {Fabric:measurements.fabric, Orange:panel.inks.orange};
      if (!front) swatches.Cream = panel.inks.cream;
      el('swatches').replaceChildren(...Object.entries(swatches).map(([label,sample]) => {
        const hex = '#' + sample.median_srgb.map(n=>Math.round(n).toString(16).padStart(2,'0')).join('').toUpperCase();
        const key = document.createElement('span');
        key.style.setProperty('--ink-color',hex);
        key.textContent = label + ' ' + hex;
        return key;
      }));
    } else {
      if (flat) preview.unlitShirt(false);
      zoom = flat = false;
    }
    detail.setAttribute('aria-pressed',String(zoom));
    unlit.setAttribute('aria-pressed',String(flat));
    preview.view(id,zoom);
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
      status.textContent = dressed(selected) ? 'Model verified · Fit partial · Human review pending' :
        selected.id === 'muscle' ? 'Painted muscle regions · Approximate · Review pending' :
        'Technical skin · Review pending';
    }
  }
  async function show(initial) {
    if (pending !== discovery) pending?.abort();
    if (initial) {
      discovery?.abort();
      release();
      mode.replaceChildren();
    }
    pause();
    pending = new AbortController();
    if (initial) discovery = pending;
    const {signal} = pending;
    const read = athleteFiles(signal);
    const requested = initial ? variants[0].id : mode.value;
    if (selected) mode.value = selected.id;
    mode.disabled = transport.inert = tools.inert = true;
    fallback.hidden = retry.hidden = true;
    status.textContent = 'Checking model and measurements…';
    let asset, alternatives = [], replaced = false;
    try {
      const {createPreview} = await import('./exercise_preview.js');
      if (signal.aborted) return;
      let file;
      // Don't block the dressed render on optional historical assets. Add only
      // verified choices in stable order, even if they finish out of order.
      if (initial) {
        const offer = (item, index) => {
          const option = new Option(item.label,item.id);
          option.dataset.order = index;
          const next = [...mode.options].find(o => Number(o.dataset.order) > index);
          mode.add(option,next ?? null);
        };
        alternatives = variants.slice(1).map((item, i) => read(item).then(() => {
          if (!signal.aborted) offer(item,i+1);
          return true;
        }, () => false));
        file = await read(variants[0]);
        if (signal.aborted) return;
        offer(variants[0],0);
      }
      asset = variants.find(item => item.id === requested);
      file ??= await read(asset);
      if (signal.aborted) return;
      preview ??= createPreview(host, availability, {neutral:true});
      await preview.load(file.bytes, {parameters:{duration_s:4}, travel_m:0, appearance:dressed(asset) ? 'clothed' : asset.id,
        insets:asset.id!=='before'}, signal);
      if (signal.aborted) return;
      replaced = true;
      measurements = file.prints;
      flat = false;
      seek(seconds);
      for (const button of prints) button.hidden = !dressed(asset);
      if (prints.some(b => b.hidden && b.value === camera))
        camera = camera === 'back-print' ? 'rear' : 'front';
      view(camera);
      if (!preview.available()) throw Error('Graphics interrupted during the first draw.');
      selected = asset;
      mode.value = asset.id;
      window.athleteReview = {appearance:asset.id, snapshot:() => {
        const pose = preview.pose();
        return pose && {model:selected.sha, ...pose};
      }};
      el('record').href = base + asset.folder + asset.record;
      el('rights').href = base + asset.folder + 'ATTRIBUTION.md';
      el('owner').hidden = el('proof').hidden = !dressed(asset);
      if (dressed(asset)) el('measurements').href = proofFolder(asset) + 'geometry.json';
      else el('measurements').removeAttribute('href');
      availability();
    } catch (error) {
      // Failure must still prefer verified v11 over any faster debug choice.
      for (const ready of alternatives) if (signal.aborted || await ready) break;
      if (signal.aborted) return;
      if (asset) mode.querySelector('option[value="' + asset.id + '"]')?.remove();
      if (!replaced && selected && selected !== asset && preview?.pose()) {
        mode.value = selected.id;
      } else {
        // Do not expose an unrendered option or auto-open a bare body.
        release();
        mode.querySelector('option[value="' + requested + '"]')?.remove();
        mode.selectedIndex = 0;
        fallback.textContent = mode.value === 'clothed' ? 'Show v11 clothing' :
          mode.value === 'fit' ? 'Show '+revision+' fit study' :
          mode.value === 'muscle' ? 'Show muscle overlay for debugging' : 'Show skin for debugging';
        fallback.hidden = !mode.length;
      }
      retry.hidden = false;
      status.textContent = 'NOT VERIFIED. ' + error.message + (selected ? ' Still showing ' + selected.label + '.' :
        mode.length ? ' Choose a verified fallback.' : '');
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
  detail.onclick = () => {
    zoom = !zoom;
    detail.setAttribute('aria-pressed',String(zoom));
    preview.view(camera,zoom);
  };
  unlit.onclick = () => {
    flat = !flat;
    unlit.setAttribute('aria-pressed',String(flat));
    preview.unlitShirt(flat);
  };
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
      zoom = query.get('detail') === '1' && prints.some(b => b.value === requested);
    }
    first = false;
  }};
}
