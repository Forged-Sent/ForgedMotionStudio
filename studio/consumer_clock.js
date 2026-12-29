// A ZIP digest proves file identity. Only the selected decoder can report
// which frames actually reached its presentation callbacks.
const FRAME_TOLERANCE = 1e-5;

function timestampMatches(time, index, fps) {
  return Number.isFinite(time) && Math.abs(time - index / fps) < FRAME_TOLERANCE;
}

// A paused frame zero can be submitted again on play. Preserve the actual
// callbacks, including gaps. Never interpolate observations from currentTime.
export function playbackCheck(view, start, submitted) {
  const {frames, fps} = view;
  const times = [start, ...submitted];
  if (times.length > 1 && timestampMatches(times[1], 0, fps)) times.splice(1, 1);
  const exact = times.length === frames && times.every((t, i) => timestampMatches(t, i, fps));
  const seen = new Set();
  for (const time of times) {
    if (!Number.isFinite(time)) continue;
    const index = Math.round(time * fps);
    if (index >= 0 && index < frames && timestampMatches(time, index, fps)) seen.add(index);
  }
  return {exact, observed:seen.size};
}

export function filmClock(player, view, signal, onPlayback) {
  const {movie} = player;
  const {fps, frames} = view;
  const el = id => document.getElementById(id);
  const button = el('checkFrames'), panel = el('timing');
  const controls = document.querySelector('figcaption');
  let lastTime, starting, playback, scan, timer;
  const set = (id, state, text) => {
    if (id === 'continuous' && state !== 'exact' && state !== 'incomplete') onPlayback?.(null);
    el(id).dataset.state = state;
    el(id).textContent = text;
  };
  function finish(state, text) {
    clearTimeout(timer);
    const target = scan?.replay ? 'continuous' : 'scan';
    scan = null;
    controls.inert = false;
    el('midpoint').disabled = false;
    button.textContent = 'Check every frame';
    set(target, state, text);
  }
  signal.addEventListener('abort', () => {
    clearTimeout(playback?.deadline);
    finish('idle', '');
    set('scan', 'idle', '');
    set('continuous', 'idle', '');
    panel.hidden = true;
    starting = playback = null;
  }, {once:true});
  const supported = typeof movie.requestVideoFrameCallback === 'function';
  button.disabled = !supported;
  set('continuous', supported ? 'idle' : 'unavailable', supported ?
    'Play from frame 1 for a continuous check.' : 'This browser cannot report presented frames.');
  if (!supported) return;

  // A continuous run and a series of paused seeks answer different questions.
  // Neither resets, completes or repairs the other.
  function interrupt() {
    starting = null;
    if (!playback) return;
    clearTimeout(playback.deadline);
    playback = null;
    set('continuous', 'partial', 'Playback interrupted. Play from frame 1 to check again.');
  }
  function fromZero() {
    if (movie.playbackRate !== 1 || movie.seeking || player.presentedFrame() !== 0 ||
        !timestampMatches(lastTime, 0, fps) || movie.currentTime >= 1 / fps) return null;
    return {start:lastTime, submitted:[], callbacks:onPlayback ? [] : null};
  }
  movie.addEventListener('play', () => {
    // The first moving frame can be presented after the Play click but
    // before its queued media event. Keep that actual callback and the
    // confirmed paused zero. A seek, pause or rate change discards both.
    const requested = starting;
    interrupt();
    if (scan) finish('partial', 'Frame check interrupted.');
    playback = requested ?? fromZero();
    if (!playback || movie.playbackRate !== 1 || movie.seeking || movie.currentTime >= 1 / fps) {
      playback = null;
      set('continuous', 'partial', 'Play from frame 1 at normal speed to check playback.');
      return;
    }
    set('continuous', 'running', 'Checking continuous playback…');
  }, {signal});
  movie.addEventListener('seeking', interrupt, {signal});
  movie.addEventListener('ratechange', interrupt, {signal});
  movie.addEventListener('pause', () => { if (!movie.ended) interrupt(); }, {signal});
  function conclude() {
    if (!playback) return;
    clearTimeout(playback.deadline);
    const {start, submitted, callbacks} = playback;
    const {exact, observed} = playbackCheck(view, start, submitted);
    playback = null;
    set('continuous', exact ? 'exact' : 'incomplete', 'Playback · ' + observed + '/' + frames +
      (exact ? ' frames reported in order' : ' frames reported. Timing incomplete.'));
    onPlayback?.({exact, observed, start, callbacks});
  }
  movie.addEventListener('ended', () => {
    if (!playback) return;
    // Chromium can dispatch ended before the final composition callback.
    // Wait only for that observation. A timeout supplies no missing stamp.
    if (timestampMatches(playback.submitted.at(-1), frames-1, fps)) conclude();
    else playback.deadline = setTimeout(conclude, 200);
  }, {signal});

  function seek(index) {
    clearTimeout(timer);
    scan.index = index;
    scan.stamp = null;
    scan.settled = false;
    timer = setTimeout(() => finish('incomplete', 'No confirmed timestamp for frame ' + (index+1) + '.'), 3000);
    player.inspect(index);
  }
  function advance() {
    // seeked and the video callback may arrive in either order. Both are
    // required. A slider update alone never supplies a timestamp.
    if (!scan?.settled || scan.stamp === null || movie.seeking) return;
    const {index, stamp} = scan;
    if (!movie.paused || player.presentedFrame() !== index || !timestampMatches(stamp, index, fps))
      return finish('incomplete', 'Frame ' + (index+1) + ' did not match its timestamp.');
    if (scan.replay) {
      finish('idle', 'Starting playback…');
      // The normal play listener still has to admit the run. Neither the
      // previous playback nor a paused sweep supplies its starting timestamp.
      starting = fromZero();
      movie.play().catch(error => {
        if (!signal.aborted && error.name !== 'AbortError')
          set('continuous', 'partial', 'Playback could not start. Press Play to retry.');
      });
      return;
    }
    if (scan.priming) {
      scan.priming = false;
      return seek(0);
    }
    scan.maximum = Math.max(scan.maximum, Math.abs(stamp - index / fps));
    if (index === frames - 1)
      return finish('exact', 'Paused seeks · ' + frames + '/' + frames + ' matched. Max error ' +
        (scan.maximum * 1e6).toFixed(3) + ' µs.');
    set('scan', 'running', 'Checking frame ' + (index+2) + ' of ' + frames + '…');
    seek(index + 1);
  }
  movie.addEventListener('seeked', () => {
    if (scan && !movie.seeking) {
      scan.settled = true;
      advance();
    }
  }, {signal});
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && scan) finish('partial', 'Frame check interrupted.');
  }, {signal});
  // After ended, native play() can emit play before the implicit rewind has
  // even finished seeking. Explicitly present frame zero before replaying.
  el('play').addEventListener('click', event => {
    if (!movie.paused) return;
    if (!movie.ended && player.presentedFrame() !== frames - 1) {
      starting = fromZero();
      return;
    }
    event.stopImmediatePropagation();
    if (scan || document.hidden) return;
    interrupt();
    controls.inert = true;
    el('midpoint').disabled = true;
    button.textContent = 'Cancel replay';
    set('continuous', 'running', 'Returning to frame 1…');
    scan = {replay:true};
    seek(0);
  }, {capture:true, signal});
  button.addEventListener('click', () => {
    if (scan) return finish('partial', 'Frame check stopped.');
    interrupt();
    movie.pause();
    controls.inert = true;
    el('midpoint').disabled = true;
    button.textContent = 'Stop check';
    set('scan', 'running', 'Checking frame 1 of ' + frames + '…');
    // Moving away first ensures that even the initial frame has a fresh
    // callback. Never count an old observation on a second check.
    scan = {maximum:0, priming:movie.currentTime < 1/fps};
    seek(scan.priming ? 1 : 0);
  }, {signal});
  return ({mediaTime, presentedFrames, presentationTime, expectedDisplayTime}) => {
    if (signal.aborted) return;
    lastTime = mediaTime;
    const run = playback ?? (!movie.paused && starting);
    if (run && run.submitted.length <= frames) {
      run.submitted.push(mediaTime);
      run.callbacks?.push({mediaTime, presentedFrames, presentationTime, expectedDisplayTime});
      if (run.deadline != null && timestampMatches(mediaTime, frames-1, fps)) conclude();
    }
    if (scan) {
      scan.stamp = mediaTime;
      advance();
    }
  };
}
