// A checksum file is only a convenient way to enter an expected digest.
// Compare its label as text. It must never resolve to a path or an action.
export function archiveName(row, sha, camera) {
  const suffix = row.camera_archives === 'shared' ? 'both' : camera;
  return row.variation_id + '-' + sha.slice(0, 12) + '-' + suffix + '.zip';
}

export function savedChecksum(text, variations) {
  const match = /^([a-f0-9]{64})  ([a-z0-9-]+\.zip)\r?\n?$/.exec(text);
  if (match) {
    const [,sha,name] = match;
    for (const row of variations) {
      if (row.action !== 'generate') continue;
      const camera = row.cameras.find(view => archiveName(row,sha,view) === name);
      if (camera) return {row,sha,camera};
    }
  }
  throw Error('Choose one saved Studio checksum for this exercise.');
}

export function reviewChecksum(text, row) {
  return savedChecksum(text,[row]).sha;
}

// A local frame link carries only a selection and a digest. Never take a
// filename, download address, job, settings or verdict from the fragment.
export function reviewLink(fragment, variations) {
  if (!fragment) return {variation:variations[0]};
  const selected = variations.find(row => '#' + row.variation_id === fragment);
  if (selected) return {variation:selected};
  const match = /^#([a-z0-9-]+)\/zip\/([a-f0-9]{64})\/(front|side)\/(0|[1-9]\d{0,2})(?:\/(left|right))?$/.exec(fragment);
  if (!match) throw Error('Unknown exercise or invalid frame link. Choose a supported variation.');
  const [,id,zip,camera,frame,focus] = match;
  const variation = variations.find(row => row.variation_id === id);
  if (variation?.action !== 'generate' || !variation.cameras.includes(camera) ||
      Number(frame) >= variation.parameters.duration_s.maximum * variation.fps)
    throw Error('This exercise or frame is unavailable for ZIP review.');
  const target = {zip,camera,index:Number(frame)};
  if (focus) target.focus = focus;
  return {variation, target};
}

// One video owns the frame clock for both the recording and the GLB.
// The interactive camera and its renderer survive recording changes.
export function recordingPlayer(drawPose, onError, onPresented) {
  const movie = document.querySelector('video');
  const scrub = document.getElementById('scrub');
  const previous = document.getElementById('previous');
  const next = document.getElementById('next');
  const play = document.getElementById('play');
  const label = document.getElementById('frame');
  let fps, last, callback, pending, observed, cancelLoad;

  function display(index) {
    const time = index / fps;
    scrub.value = index;
    label.textContent = 'Frame ' + (index + 1) + ' of ' + (last + 1) + ' · ' + time.toFixed(3) + ' s';
    previous.disabled = index === 0;
    next.disabled = index === last;
    drawPose(time);
  }

  function inspect(index, refresh = false) {
    movie.pause();
    // Re-seeking the already decoded final frame of a looping MP4 can wrap
    // Chromium to zero, even while paused. Keep a matching seek or frame.
    if (!refresh && clockFrame() === index && (pending === index || presentedFrame() === index)) return display(index);
    pending = index;
    // Seek just inside the frame. Exact boundaries can round down in a decoder.
    movie.currentTime = index / fps + .0001;
    display(index);
  }
  scrub.oninput = () => inspect(Number(scrub.value));
  previous.onclick = () => inspect(Math.max(0, Number(scrub.value) - 1));
  next.onclick = () => inspect(Math.min(last, Number(scrub.value) + 1));
  movie.addEventListener('play', () => { play.textContent = 'Pause'; });
  movie.addEventListener('pause', () => { play.textContent = 'Play'; });
  play.onclick = async () => {
    if (!movie.paused) return movie.pause();
    const url = movie.currentSrc;
    try {
      await movie.play();
    } catch (error) {
      if (error.name !== 'AbortError' && url === movie.currentSrc)
        onError(Error('Recording could not play.'));
    }
  };

  function clockFrame() {
    return Math.min(last, Math.floor(movie.currentTime * fps + 1e-6));
  }

  function presented(_, frame) {
    const {mediaTime} = frame;
    const index = Math.round(mediaTime * fps);
    // Old frames can still reach the compositor after a rapid sequence of seeks.
    if (index >= 0 && index <= last && (pending == null || pending === index)) {
      pending = null;
      observed = index;
      display(index);
      onPresented?.(frame);
    }
    callback = movie.requestVideoFrameCallback(presented);
  }

  function detach() {
    cancelLoad?.();
    movie.pause();
    play.textContent = 'Play';
    if (callback != null) movie.cancelVideoFrameCallback(callback);
    movie.ontimeupdate = movie.onseeking = movie.onplay = movie.onerror = null;
    pending = callback = observed = null;
  }

  function clear() {
    detach();
    movie.removeAttribute('src');
    movie.removeAttribute('poster');
    movie.load();
  }

  async function load(url, review, index = 0) {
    detach();
    fps = review.fps;
    const duration = review.parameters.duration_s;
    last = Math.round(duration * fps) - 1;
    scrub.max = last;
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => finish(Error('Recording timed out.')), 20000);
      function finish(error) {
        clearTimeout(timer);
        cancelLoad = null;
        movie.onloadeddata = movie.onseeked = movie.onerror = null;
        if (error) reject(error); else resolve();
      }
      cancelLoad = () => finish(Error('Recording closed.'));
      movie.onerror = () => finish(Error('Recording cannot be decoded.'));
      movie.onloadeddata = () => {
        if (movie.currentSrc !== url || !Number.isFinite(movie.duration) ||
            Math.abs(movie.duration - duration) > .001 || !movie.videoWidth)
          return finish(Error('The video clock differs from the package.'));
        if (!index) return finish();
        movie.onseeked = () => {
          if (!movie.seeking && movie.readyState >= 2 && clockFrame() === index) finish();
        };
        movie.currentTime = index / fps + .0001;
      };
      movie.src = url;
      if (movie.requestVideoFrameCallback) {
        pending = index;
        callback = movie.requestVideoFrameCallback(presented);
      }
    });
    movie.onerror = () => onError(Error('Recording cannot be decoded.'));
    movie.onseeking = () => {
      if (pending !== clockFrame()) pending = null;
      if (observed !== clockFrame()) observed = null;
    };
    movie.onplay = () => { pending = null; };
    if (!movie.requestVideoFrameCallback) movie.ontimeupdate = () => display(clockFrame());
    display(index);
  }

  async function switchTo(url, review) {
    const playing = !movie.paused;
    const rate = movie.playbackRate;
    const index = pending ?? presentedFrame() ?? clockFrame();
    await load(url, review, index);
    movie.playbackRate = rate;
    if (playing) await movie.play();
  }

  function presentedFrame() {
    if (movie.seeking || pending != null || movie.readyState < 2 || movie.error) return null;
    return observed;
  }
  function freeze(refresh = false) {
    const index = Number(scrub.value);
    // During a visibility pause the decoder can already expose the next
    // image before its callback. Re-seek the displayed index on request.
    if (!movie.paused) inspect(index, refresh);
    return index / fps;
  }
  return {load, switchTo, clear, movie, presentedFrame, inspect, freeze};
}
