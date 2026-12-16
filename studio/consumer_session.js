// The host owns both current trust and withdrawal. A saved row, a media
// digest and the last displayed frame are never sufficient to resume.
export function sessionAccess({session_sha256, cache_sha256}, current, clear) {
  const valid = pin => typeof pin === 'string' && /^[a-f0-9]{64}$/.test(pin);
  let active, authority, revoked = false;
  function close(reason = 'closed') {
    const previous = active;
    active = null;
    previous?.abort();
    clear(revoked ? 'withdrawn' : reason);
  }
  function withdraw() {
    if (revoked) return;
    revoked = true;
    authority?.removeEventListener('abort', withdraw);
    authority = null;
    close();
  }
  function open() {
    if (revoked) return null;
    if (active) close();
    if (revoked) return null;
    let session, cache, signal;
    try {
      ({session_sha256:session, cache_sha256:cache, signal} = current());
    } catch {
      withdraw();
      return null;
    }
    if (revoked || !valid(session_sha256) || !valid(cache_sha256) || session !== session_sha256 ||
        cache !== cache_sha256 || !(signal instanceof AbortSignal) || signal.aborted) {
      withdraw();
      return null;
    }
    // Keep listening while hidden, even though the current media is gone.
    if (authority !== signal) {
      authority?.removeEventListener('abort', withdraw);
      authority = signal;
      authority.addEventListener('abort', withdraw, {once:true});
    }
    active = new AbortController();
    return active.signal;
  }
  return {open, close, withdraw};
}

// A host embedding this module supplies its own synchronous current() and
// aborts that grant on replacement. The file-only host has no network or
// persistent permissions. It can withdraw locally for the current visit.
function startSession({plan, cache_sha256, session_sha256}) {
  const host = new AbortController();
  const identity = {cache_sha256, session_sha256};
  const access = mountSession(plan, identity, () => ({...identity, signal:host.signal}));
  document.getElementById('access').hidden = false;
  document.getElementById('withdraw').onclick = () => {
    host.abort();
    access.withdraw(); // Also cover an initially hidden document with no grant yet.
  };
}

// Inlined with the shared reader, recording transport and clock by consumer_session.py.
function mountSession(plan, identity, current, source) {
  const el = id => document.getElementById(id);
  const put = (id, text) => { el(id).textContent = text; };
  const {film, members, workout} = plan;
  const {presentation:view, request} = film;
  const scrub = el('scrub'), poster = el('poster');
  let label, observe, last = 0;
  const urls = [];
  function status(state, message) {
    el('status').dataset.state = state;
    put('status', message);
  }
  function clock() {
    if (!label) return;
    const text = player.presentedFrame() === Number(scrub.value) ? label : 'Seeking…';
    put('frame', text);
    scrub.setAttribute('aria-valuetext', text);
  }
  const player = recordingPlayer(() => {
    label = el('frame').textContent;
    clock();
  }, () => access.close('error'), frame => observe?.(frame));
  player.movie.addEventListener('seeked', clock);
  function localURL(blob) {
    const url = URL.createObjectURL(blob);
    urls.push(url);
    return url;
  }
  const access = sessionAccess(identity, current, reason => {
    observe = label = null;
    player.clear();
    poster.removeAttribute('src');
    for (const url of urls.splice(0)) URL.revokeObjectURL(url);
    for (const id of ['screen','midpoint','close','timing','credits','checks']) el(id).hidden = true;
    for (const id of ['timing','credits']) el(id).open = false;
    for (const id of ['frame','checks','notices','posterTime']) el(id).replaceChildren();
    scrub.value = 0;
    scrub.removeAttribute('aria-valuetext');
    el('resume').hidden = reason === 'withdrawn';
    if (reason === 'withdrawn') {
      last = 0;
      el('access').hidden = true;
      put('badge', 'Private · Text only');
      el('archive')?.remove();
      status(...(source?.ended ?? ['withdrawn', 'Preview access was withdrawn.']));
    } else if (reason === 'error') {
      status('error', 'Film unavailable. Check the original session.');
    } else {
      status('closed', 'Preview closed.');
    }
  });

  function details(notices) {
    for (const [name, value] of [['Film', film.film_id], ['Cache', identity.cache_sha256],
      ['Session', identity.session_sha256], ['Media ZIP', film.bundle.sha256]]) {
      const code = document.createElement('code');
      code.textContent = name + ' SHA-256 · ' + value;
      el('checks').append(code);
    }
    const blocker = document.createElement('p');
    blocker.textContent = plan.blocker;
    el('checks').append(blocker);
    for (const {path, text} of notices) {
      const detail = document.createElement('details');
      const title = document.createElement('summary'), body = document.createElement('pre');
      title.textContent = path;
      body.textContent = text;
      detail.append(title, body);
      el('notices').append(detail);
    }
  }

  async function open() {
    if (document.hidden) return access.close();
    const signal = access.open();
    if (!signal) return;
    const target = last;
    let timer;
    const timeout = ms => {
      clearTimeout(timer);
      timer = setTimeout(() => access.close('error'), ms);
    };
    signal.addEventListener('abort', () => clearTimeout(timer), {once:true});
    timeout(20000);
    el('resume').hidden = true;
    el('close').hidden = false;
    put('close', 'Cancel');
    status('checking', 'Verifying the film…');
    try {
      if (!player.movie.requestVideoFrameCallback) throw Error('Cannot confirm saved frame.');
      const text = source ? await source.read(signal) : el('archive').textContent;
      signal.throwIfAborted();
      const archive = previewArchive(plan, text);
      const {movementId, equipment} = workout.binding;
      const media = await checkedFilm(archive, plan, movementId, equipment, signal);
      signal.throwIfAborted();
      const notices = await previewNotices(archive, members);
      signal.throwIfAborted();
      if (source) await source.confirm(signal);
      signal.throwIfAborted();
      poster.src = localURL(media.poster);
      await poster.decode();
      signal.throwIfAborted();
      if (poster.naturalWidth !== view.width || poster.naturalHeight !== view.height)
        throw Error('Poster size differs.');
      const tick = filmClock(player, view, signal);
      // The saved index is only a seek request. Require a fresh callback for
      // this source as well as a settled seek, in either order.
      const presented = new Promise(resolve => {
        signal.addEventListener('abort', () => resolve(false), {once:true});
        observe = frame => {
          if (signal.aborted) return;
          const i = Math.round(frame.mediaTime * view.fps);
          if (timestampMatches(frame.mediaTime, i, view.fps) && i >= 0 && i < view.frames) {
            last = i;
            if (i === target) resolve(true);
          }
          tick(frame);
        };
      });
      // Start the restore budget before the transport's loadeddata handler
      // seeks. A late seeked cannot buy another three-second window.
      player.movie.addEventListener('loadeddata', () => timeout(3000), {once:true, signal});
      await player.load(localURL(media.video), {fps:view.fps,parameters:request.parameters}, target);
      signal.throwIfAborted();
      if (!await presented) return;
      signal.throwIfAborted();
      if (document.hidden || !player.movie.paused || player.presentedFrame() !== target ||
          player.movie.videoWidth !== view.width || player.movie.videoHeight !== view.height)
        throw Error('Recording or saved frame differs.');
      clearTimeout(timer);
      details(notices);
      put('close', 'Close');
      put('posterTime', 'Frame ' + (view.poster_frame + 1) + ' · ' + (view.poster_frame / view.fps).toFixed(3) + ' s');
      const camera = view.camera === 'front' ? 'Front' : 'Side';
      status('verified', 'Files verified · ' + camera + ' · ' + view.duration_s + ' s · ' + view.fps + ' fps');
      for (const id of ['screen','midpoint','timing','checks','credits']) el(id).hidden = false;
      clock();
    } catch {
      if (!signal.aborted) access.close('error');
    }
  }
  el('close').onclick = () => { access.close(); el('resume').focus(); };
  el('resume').onclick = open;
  el('midpoint').onclick = () => {
    if (el('screen').hidden) return;
    player.inspect(view.poster_frame);
    scrub.focus({preventScroll:true});
    el('screen').scrollIntoView({block:'nearest'});
  };
  document.addEventListener('visibilitychange', () => { if (document.hidden) access.close(); });
  addEventListener('pagehide', () => access.close());
  open();
  return access;
}
