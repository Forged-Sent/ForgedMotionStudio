// Inlined only by the loopback host. No browser storage or reusable grant.
// Each replay checks the installed copy. A stale page cannot address a new visit.
function startHostedSession({plan, cache_sha256, session_sha256, visit}, surface) {
  const authority = new AbortController();
  const identity = {session_sha256, cache_sha256};
  const el = id => document.getElementById(id);
  const unavailable = ['error', 'Cannot verify preview access. Reopen this workout from the local host.'];
  let timer, access;

  function post(path, signal, timeout = 2500) {
    const signals = [AbortSignal.timeout(timeout)];
    if (signal) signals.push(signal);
    return fetch(path, {method:'POST', headers:{'X-FMS-Visit':visit}, redirect:'error',
      credentials:'omit', cache:'no-store', mode:'same-origin', signal:AbortSignal.any(signals)});
  }
  function end(message) {
    if (authority.signal.aborted) return;
    clearTimeout(timer);
    source.ended = message;
    authority.abort();
    access?.withdraw(); // Includes tabs that were hidden at first load.
    surface?.end(message);
  }
  async function confirm(signal) {
    const response = await post('/current', signal);
    signal.throwIfAborted();
    if (response.status === 204) return;
    end(response.status === 410 ? undefined : unavailable);
    throw Error('Access ended.');
  }
  async function monitor() {
    if (authority.signal.aborted) return;
    try {
      await confirm(authority.signal);
      timer = setTimeout(monitor, 500);
    } catch {
      end(unavailable);
    }
  }
  const source = {
    confirm,
    async read(signal) {
      const response = await post('/film', signal, 15000);
      signal.throwIfAborted();
      if (response.status === 410) end();
      const size = 4 * Math.ceil(plan.film.bundle.bytes / 3);
      if (response.status !== 200 || response.headers.get('Content-Length') !== String(size))
        throw Error('Recording unavailable.');
      return response.text();
    }
  };
  function open() {
    if (authority.signal.aborted || (surface && document.hidden)) return;
    if (access) el('resume').click();
    else access = mountSession(plan, identity, () => ({...identity, signal:authority.signal}), source);
  }
  // A day may be withdrawn before the first request. Keep monitoring it
  // without constructing a transport, a media URL or a second grant.
  if (surface) surface.bind(open, () => access?.close());
  else open();
  el('access').hidden = false;
  el('access').querySelector('p').textContent =
    'End preview access for this workout on this host, including after a restart. Your draft stays open. Separate copies are unaffected.';
  el('withdraw').onclick = async () => {
    if (authority.signal.aborted) return;
    end(['checking', 'Saving withdrawal…']);
    try {
      if ((await post('/withdraw')).status !== 204) throw Error();
      source.ended = ['withdrawn', 'Preview access was withdrawn.'];
    } catch {
      source.ended = ['error', 'Preview closed. Withdrawal was not confirmed. Check the local host before reopening.'];
    }
    access?.close();
    surface?.end(source.ended);
  };
  addEventListener('pagehide', () => clearTimeout(timer));
  addEventListener('pageshow', event => { if (event.persisted) monitor(); });
  monitor();
}
