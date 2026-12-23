// Inlined with the Studio recording transport, checkedFilm and the exact plan lookup.
function startLibrary(library) {
  const el = id => document.getElementById(id);
  const put = (id, text) => { el(id).textContent = text; };
  const file = el('zip'), equipment = el('equipment'), day = el('day'), fourth = el('fourth');
  const slot = el('slot'), film = el('film'), scrub = el('scrub'), poster = el('poster');
  const {lookup, archive} = library;
  const urls = [];
  let cache, reading, loading, label, observe;
  function clock() {
    if (!label) return;
    const waiting = player.movie.seeking || (player.movie.requestVideoFrameCallback &&
      player.presentedFrame() !== Number(scrub.value));
    const text = waiting ? 'Seeking…' : label;
    put('frame', text);
    scrub.setAttribute('aria-valuetext', text);
  }
  const player = recordingPlayer(() => {
    label = el('frame').textContent;
    clock();
  }, error => failFilm(error.message), frame => observe?.(frame));
  player.movie.addEventListener('seeked', clock);
  function status(state, message) {
    el('status').dataset.state = state;
    put('status', message);
  }
  function url(blob) {
    const value = URL.createObjectURL(blob);
    urls.push(value);
    return value;
  }
  function resetFilm() {
    loading?.abort();
    observe = null;
    loading = null;
    label = null;
    player.clear();
    el('screen').hidden = true;
    poster.removeAttribute('src');
    for (const value of urls.splice(0)) URL.revokeObjectURL(value);
    el('midpoint').onclick = null;
    scrub.value = 0;
    scrub.removeAttribute('aria-valuetext');
    for (const id of ['blocker','frame','filmId','bundleId']) put(id, '');
  }
  function failFilm(message) {
    resetFilm();
    film.value = '';
    status('error', 'Not verified. ' + message);
  }
  function options(menu, prompt, items = []) {
    menu.replaceChildren(new Option(prompt, ''));
    for (const [value, text] of items) menu.add(new Option(text, value));
    menu.disabled = !items.length;
  }
  function selection() {
    const position = Number(slot.value), number = Number(day.value);
    return {day:number, slot:position, movementId:lookup.days[number-1]?.exercises[position-1],
      equipment:equipment.value, fourthDay:fourth.checked};
  }
  function filmName({film}) {
    const {camera, duration_s:seconds} = film.presentation;
    const path = film.request.parameters.arm_path;
    const arms = path === 'low-arm' ? 'Low arm' : path === 'counterbalance' ? 'Counterbalance' : path;
    return [arms, seconds + ' s', camera].filter(Boolean).join(' · ');
  }
  function changeSlot() {
    resetFilm();
    const choice = selection(), row = lookup.days[choice.day - 1];
    const {movementId, equipment:setup} = choice;
    const choices = slotFilms(library, choice);
    options(film, choices.length ? 'Choose a film' : 'No film selected',
      choices.map(p => [p.film.film_id, filmName(p)]));
    put('setup', setup ? 'Private preview · ' + setup : 'Private library');
    el('context').hidden = true;
    put('key', '');
    put('decision', '');
    if (!setup || !row || !activeDay(row, fourth.checked) || !movementId) {
      put('name', !setup ? 'Choose your setup' : !row ? 'Choose a plan day' :
        !activeDay(row, fourth.checked) ? 'Rest day' : 'Choose an exercise');
      const message = !setup ? 'Only exact equipment matches can play.' : !row ?
        'Choose a highlighted day for a film, or inspect any plan day.' :
        row.sessionType === 'Rest' ? 'No workout is scheduled.' :
        !activeDay(row, fourth.checked) ? 'The optional fourth day is off.' :
        'Choose a planned exercise to check availability.';
      status('idle', message);
      return;
    }
    const [name, weight] = lookup.movements[movementId][setup];
    const pair = library.candidates.find(b => b.movementId === movementId && b.equipment === setup);
    const profile = pair && library.profiles[pair.variation_id];
    put('name', name);
    put('key', 'Movement ID · ' + movementId);
    put('decision', 'Weight mode · ' + weight + (pair ? '  /  Candidate' : '  /  Unmapped'));
    put('blocker', profile?.blocker || '');
    el('context').hidden = false;
    status('idle', choices.length ? 'Choose a film for this exercise.' : profile ?
      profile.status.replaceAll('_', ' ') + ' · No film available.' :
      'No mapping for this exercise and equipment.');
  }
  function changeDay() {
    const entry = lookup.days[Number(day.value) - 1];
    const items = activeDay(entry, fourth.checked) && equipment.value ?
      entry.exercises.map((id, i) => [i+1, (i+1) + ' · ' + lookup.movements[id][equipment.value][0]]) : [];
    options(slot, 'Choose an exercise', items);
    for (const button of el('days').children)
      button.setAttribute('aria-pressed', String(button.value === day.value));
    changeSlot();
  }
  function changeSetup() {
    const days = availableDays(library, equipment.value, fourth.checked);
    el('days').replaceChildren();
    for (const number of days) {
      const button = document.createElement('button');
      button.textContent = button.value = String(number);
      button.setAttribute('aria-label', 'Day ' + number);
      button.onclick = () => {
        day.value = button.value;
        changeDay();
        slot.focus();
      };
      el('days').append(button);
    }
    put('count', equipment.value ? (days.length ? 'Days with films' : 'No films for this setup') : '');
    day.disabled = !equipment.value;
    changeDay();
  }
  async function openFilm() {
    resetFilm();
    if (!film.value || !cache) return changeSlot();
    loading = new AbortController();
    const {signal} = loading;
    const timeout = setTimeout(() => failFilm('Check timed out.'), 20000);
    signal.addEventListener('abort', () => clearTimeout(timeout), {once:true});
    status('checking', 'Checking the film and each file…');
    try {
      const choice = selection();
      const plan = exactFilm(library, choice, film.value);
      const {request, bundle, presentation:view} = plan.film;
      const part = cache.slice(plan.start, plan.start + bundle.bytes);
      const media = await checkedFilm(part, plan, choice.movementId, choice.equipment, signal);
      signal.throwIfAborted();
      poster.src = url(media.poster);
      await poster.decode();
      signal.throwIfAborted();
      if (poster.naturalWidth !== view.width || poster.naturalHeight !== view.height)
        throw Error('Unexpected poster dimensions.');
      observe = filmClock(player, view, signal);
      await player.load(url(media.video), {fps:view.fps, parameters:request.parameters});
      signal.throwIfAborted();
      if (player.movie.videoWidth !== view.width || player.movie.videoHeight !== view.height)
        throw Error('Unexpected movie dimensions.');
      clearTimeout(timeout);
      put('blocker', plan.blocker);
      put('filmId', plan.film.film_id);
      put('bundleId', bundle.sha256);
      el('midpoint').onclick = () => {
        scrub.value = view.poster_frame;
        scrub.dispatchEvent(new Event('input'));
        // Centering just the slider can push the movie or the transport
        // off a short touch viewport after selecting a different film.
        scrub.focus({preventScroll:true});
        if (innerWidth < 740) el('viewer').scrollIntoView({block:'start'});
      };
      status('verified', 'ZIP verified · ' + filmName(plan) + ' · ' + view.fps + ' fps');
      el('screen').hidden = false;
      el('timing').hidden = false;
      if (innerWidth < 740) el('viewer').scrollIntoView({block:'start'});
    } catch (error) {
      if (!signal.aborted) failFilm(error.message);
    }
  }
  function close() {
    reading?.abort();
    cache = reading = null;
    file.value = '';
    file.disabled = false;
    el('intro').hidden = false;
    el('workspace').hidden = el('close').hidden = true;
    put('close', 'Close library');
    put('error', '');
    fourth.checked = false;
    options(equipment, 'Choose equipment', library.setups.map(value => [value, value]));
    options(day, 'Choose a day', lookup.days.map((d, i) => [i+1, 'Day ' + (i+1) + ' · ' + d.sessionType]));
    changeSetup();
  }
  async function open(file) {
    close();
    if (!file) return;
    reading = new AbortController();
    const {signal} = reading;
    el('close').hidden = false;
    put('close', 'Cancel');
    put('error', 'Checking the complete library…');
    const timeout = setTimeout(() => {
      close();
      put('error', 'Check timed out. Choose the library again.');
    }, 30000);
    signal.addEventListener('abort', () => clearTimeout(timeout), {once:true});
    try {
      if (file.size !== archive.bytes || file.size > 32 * 1024 * 1024) throw Error('ZIP size differs.');
      const bytes = await snapshot(file, signal);
      signal.throwIfAborted();
      const digest = await sha256(bytes);
      signal.throwIfAborted();
      if (digest !== archive.sha256) throw Error('Choose the original, unchanged library ZIP.');
      clearTimeout(timeout);
      // Keep only the immutable, verified snapshot. Never read the source file again.
      cache = new Blob([bytes]);
      el('intro').hidden = true;
      el('workspace').hidden = false;
      put('close', 'Close library');
      equipment.focus();
    } catch (error) {
      if (!signal.aborted) {
        close();
        put('error', 'Not verified. ' + error.message);
      }
    }
  }
  put('hash', archive.sha256);
  file.onchange = () => open(file.files[0]);
  equipment.onchange = fourth.onchange = changeSetup;
  day.onchange = changeDay;
  slot.onchange = changeSlot;
  film.onchange = openFilm;
  el('close').onclick = () => { close(); file.focus(); };
  document.addEventListener('visibilitychange', () => { if (document.hidden) player.freeze(true); });
  addEventListener('pagehide', close);
  close();
}
