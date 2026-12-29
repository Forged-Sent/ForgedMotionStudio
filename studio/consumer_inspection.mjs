// Included only in a locally generated inspection page. The ordinary offline
// player and the registered ZIP contain neither observations nor frame tables.
function inFrame(time, index, fps) {
  // Subtracting nearly equal seconds can round a boundary error below 10 µs.
  return Number.isFinite(time) && time > (index*1e6 - 10*fps)/(fps*1e6) &&
    time < (index*1e6 + 10*fps)/(fps*1e6);
}

export function pixelFailure(sample, index, fps, table) {
  if (!Number.isInteger(index) || index < 0 || index >= table.frames.length ||
      !inFrame(sample.mediaTime, index, fps))
    return 'Presentation time differs';
  if (!Number.isSafeInteger(sample.timestamp_us) || Math.abs(sample.timestamp_us*fps - index*1e6) >= 10*fps)
    return 'Decoder time differs';
  if (sample.sha256 !== table.frames[index][2]) return 'Decoded pixels differ';
  return null;
}

// Count missing compositor submissions separately from missing timestamps
// and browser-reported drops. None of these observes the physical display.
export function playbackCounters(initial, callbacks, final) {
  const counters = [initial?.presentedFrames, ...callbacks.map(frame => frame.presentedFrames)];
  const valid = callbacks.length && counters.every((n, i) =>
    Number.isSafeInteger(n) && n > 0 && (!i || n > counters[i-1]));
  const gaps = valid ? counters.at(-1) - counters[0] - callbacks.length : null;
  const before = initial?.quality;
  // A later reset can erase an observed drop. Require an uninterrupted
  // sequence, without equating buffered decoder totals to presentation counts.
  const readings = [before, ...callbacks.map(frame => frame.quality), final];
  const measured = readings.every((row,i) =>
    Number.isSafeInteger(row?.total) && Number.isSafeInteger(row?.dropped) &&
    row.dropped >= 0 && row.dropped <= row.total &&
    (!i || (row.total >= readings[i-1].total && row.dropped >= readings[i-1].dropped))) &&
    final.total > before.total && final.dropped - before.dropped <= final.total - before.total;
  return {gaps, dropped:measured ? final.dropped - before.dropped : null};
}

export function playbackResult(view, reading, counters) {
  const {callbacks, start} = reading;
  const {gaps, dropped} = counters;
  const first = callbacks.length === view.frames ? 0 : 1;
  if (!reading.exact || !inFrame(start, 0, view.fps) || callbacks.length + first !== view.frames ||
      !callbacks.every((r, i) => inFrame(r.mediaTime, i+first, view.fps)) || gaps > 0 || dropped > 0)
    return 'FAIL';
  return gaps === 0 && dropped === 0 ? 'PASS' : 'NOT VERIFIED';
}

// Each step needs a new submission, a settled seek and the very same paused
// frame after the asynchronous copy. A late copy cannot resume a stopped run.
export function comparePixels(player, view, table, signal, publish, read) {
  const {movie} = player;
  const button = document.getElementById('pixels'), label = document.getElementById('comparison');
  const controls = document.querySelector('figcaption'), midpoint = document.getElementById('midpoint');
  const timing = document.getElementById('checkFrames');
  let run, step, timer, lastSubmission = 0;
  function show(state, text) {
    label.dataset.state = state;
    label.textContent = text;
  }
  if (typeof movie.requestVideoFrameCallback !== 'function' ||
      typeof globalThis.VideoFrame?.prototype?.copyTo !== 'function') {
    button.disabled = true;
    show('unavailable', 'This browser cannot read decoded frames.');
    return () => {};
  }
  button.disabled = false;
  show('idle', '');
  function finish(state, text) {
    if (!run) return;
    clearTimeout(timer);
    controls.inert = midpoint.disabled = timing.disabled = false;
    button.textContent = 'Compare decoded frames';
    step.controller.abort();
    const result = {...run, state, text};
    run = step = null;
    show(state, text);
    if (!signal.aborted) publish(result);
  }
  const stop = () => finish('partial', 'Frame comparison stopped.');
  const fail = reason => finish('incomplete', reason + ' at frame ' + (step.index+1) + '.');
  function seek(index, prime=false) {
    clearTimeout(timer);
    step = {index, prime, settled:false, copying:false, controller:new AbortController()};
    timer = setTimeout(() => fail('No confirmed sample'), 3000);
    show('running', 'Comparing frame ' + (index+1) + ' of ' + view.frames + '…');
    player.inspect(index, true);
  }
  async function compare() {
    if (!step?.settled || !step.frame || step.copying || movie.seeking) return;
    const current = step;
    const {index, frame:{mediaTime, presentedFrames}} = current;
    const settled = () => movie.paused && !movie.seeking && player.presentedFrame() === index;
    if (!settled() || !inFrame(mediaTime, index, view.fps))
      return fail('No fresh presentation');
    if (current.prime) return seek(0);
    current.copying = true;
    let pixels;
    try {
      pixels = await read(view, movie, VideoFrame, current.controller.signal);
    } catch {
      if (step === current) fail('Cannot read native pixels');
      return;
    }
    if (step !== current) return;
    if (!settled()) return fail('Frame changed during comparison');
    const sample = {index, mediaTime, presentedFrames, ...pixels};
    run.samples.push(sample);
    const error = pixelFailure(sample, index, view.fps, table);
    if (error) return fail(error);
    if (index+1 === view.frames)
      return finish('exact', 'Decoded pixels and times · ' + view.frames + '/' + view.frames + ' matched.');
    seek(index+1);
  }
  signal.addEventListener('abort', stop, {once:true});
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); }, {signal});
  movie.addEventListener('play', stop, {signal});
  movie.addEventListener('seeking', () => { if (step?.copying) stop(); }, {signal});
  movie.addEventListener('seeked', () => {
    if (step && !movie.seeking) {
      step.settled = true;
      compare();
    }
  }, {signal});
  button.addEventListener('click', () => {
    if (run) return stop();
    if (controls.inert || document.hidden) return;
    movie.pause();
    publish(null);
    controls.inert = midpoint.disabled = timing.disabled = true;
    button.textContent = 'Stop comparison';
    run = {samples:[], viewport_css_px:[innerWidth,innerHeight]};
    // Move off zero first if necessary. Never count an old paused image.
    if (movie.currentTime < 1/view.fps) seek(1, true);
    else seek(0);
  }, {signal});
  return frame => {
    if (signal.aborted) return;
    const fresh = Number.isSafeInteger(frame.presentedFrames) && frame.presentedFrames > lastSubmission;
    if (fresh) lastSubmission = frame.presentedFrames;
    if (!step) return;
    if (!fresh || step.frame) return fail('No fresh presentation');
    step.frame = frame;
    compare();
  };
}

// The template inlines the same transport, clock and plane reader used by
// Studio's browser checks. Retain each verdict independently in a local report.
function inspectionClock(player, view, signal) {
  const {movie} = player;
  const {film, timeline, timeline_sha256, members, review} = plan;
  const link = document.getElementById('saveTiming'), quality = document.getElementById('quality');
  const report = {schema:'fms-consumer-inspection/1', development_only:true, public_ready:false,
    film_id:film.film_id, binding:film.binding, status:film.status, review,
    manifest_sha256:film.manifest_sha256, bundle_sha256:film.bundle.sha256,
    files_sha256:Object.fromEntries(members.map(item => [item.path,item.sha256])),
    video_sha256:timeline.video_sha256, timeline_sha256, presentation:view, tolerance_us_exclusive:10,
    playback:null, comparison:null};
  let url, zero, initial, animation, raf;
  const submissions = new Map();
  link.download = 'inspection-' + film.film_id.slice(0,12) + '.json';
  link.textContent = 'Save inspection report';
  function refresh() {
    if (url) URL.revokeObjectURL(url);
    url = null;
    link.hidden = true;
    link.removeAttribute('href');
    if (signal.aborted || (!report.playback && !report.comparison)) return;
    url = URL.createObjectURL(new Blob([JSON.stringify(report)], {type:'application/json'}));
    link.href = url;
    link.hidden = false;
  }
  function counts() {
    const q = movie.getVideoPlaybackQuality?.();
    return q ? {total:q.totalVideoFrames, dropped:q.droppedVideoFrames} : null;
  }
  function stop() {
    cancelAnimationFrame(raf);
    raf = null;
  }
  function tick(time) {
    if (signal.aborted || movie.paused || animation.length >= view.frames*16) return;
    animation.push(time);
    raf = requestAnimationFrame(tick);
  }
  const pixels = comparePixels(player, view, timeline, signal, result => {
    report.comparison = result;
    refresh();
  }, readPlanes);
  // The existing timing sweep and replay also own the transport while seeking.
  const controls = document.querySelector('figcaption');
  const button = document.getElementById('pixels');
  if (!button.disabled) {
    const lock = new MutationObserver(() => {
      button.disabled = controls.inert && document.getElementById('comparison').dataset.state !== 'running';
    });
    lock.observe(controls, {attributes:true, attributeFilter:['inert']});
    signal.addEventListener('abort', () => lock.disconnect(), {once:true});
  }
  movie.addEventListener('play', () => {
    stop();
    initial = zero;
    animation = [];
    raf = requestAnimationFrame(tick);
  }, {signal});
  movie.addEventListener('pause', stop, {signal});
  signal.addEventListener('abort', () => { stop(); refresh(); }, {once:true});
  const observe = filmClock(player, view, signal, reading => {
    report.playback = null;
    quality.textContent = '';
    quality.dataset.state = 'idle';
    if (reading && !signal.aborted) {
      stop();
      const final = counts();
      const callbacks = reading.callbacks.map(row => ({...row, ...submissions.get(row.presentedFrames)}));
      const {gaps, dropped} = playbackCounters(initial, callbacks, final);
      const result = playbackResult(view, reading, {gaps, dropped});
      report.playback = {...reading, callbacks, initial, final, gaps, dropped, result, animation_ms:animation,
        viewport_css_px:[innerWidth,innerHeight]};
      const status = n => n === null ? 'unavailable' : String(n);
      quality.textContent = 'Playback check ' + result + ' · Submission gaps ' + status(gaps) +
        ' · Reported drops ' + status(dropped);
      quality.dataset.state = result === 'PASS' ? 'exact' : 'incomplete';
    }
    refresh();
  });
  return frame => {
    if (signal.aborted) return;
    if (movie.paused && inFrame(frame.mediaTime, 0, view.fps)) {
      submissions.clear();
      zero = {mediaTime:frame.mediaTime, presentedFrames:frame.presentedFrames, quality:counts()};
    } else if ((!movie.paused || movie.ended) && submissions.size <= view.frames) {
      submissions.set(frame.presentedFrames, {observed_ms:performance.now(), quality:counts()});
    }
    observe?.(frame);
    pixels(frame);
  };
}
