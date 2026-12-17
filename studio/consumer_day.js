// Browser counters include seeks. Sample before the Play action and freeze
// the difference at the end of this play. Never infer drops from timestamps.
// undefined clears the display, null means there was no trustworthy count.
export function watchDrops(movie, play, show) {
  let baseline, run;
  function read() {
    try {
      const {totalVideoFrames:total, droppedVideoFrames:dropped} = movie.getVideoPlaybackQuality();
      if (Number.isSafeInteger(total) && Number.isSafeInteger(dropped) && dropped >= 0 && dropped <= total)
        return {total,dropped};
    } catch { /* Optional browser measurement. */ }
    return null;
  }
  function reset() {
    baseline = run = null;
    show(undefined);
  }
  function sample() {
    if (!run?.last) return;
    const next = read();
    run.last = next && next.total >= run.last.total && next.dropped >= run.last.dropped ? next : null;
  }
  play.addEventListener('click', () => {
    if (movie.paused) baseline = read();
  }, {capture:true});
  movie.addEventListener('play', () => {
    run = {first:baseline, last:baseline};
    baseline = null;
    show(undefined);
    sample();
  });
  movie.addEventListener('timeupdate', sample);
  movie.addEventListener('pause', () => { if (!movie.ended) reset(); });
  movie.addEventListener('seeking', () => {
    if (run) reset();
    // An explicit replay seeks back to zero after the click.
    baseline = null;
  });
  movie.addEventListener('seeked', () => { if (movie.paused) baseline = read(); });
  movie.addEventListener('ended', () => {
    if (!run) return;
    sample();
    const {first,last} = run;
    run = null;
    show(last && last.total > first.total && last.dropped-first.dropped <= last.total-first.total
      ? last.dropped-first.dropped : null);
  });
  movie.addEventListener('emptied', reset);
  return reset;
}

// Only the checked row has a launcher. Neither the text in another row nor
// a saved draft participates in selecting the film or constructing a request.
function startWorkoutDay(context) {
  const el = id => document.getElementById(id);
  const viewer = el('viewer'), launch = el('showFilm'), message = el('availability');
  const note = el('set-' + (context.plan.workout.slot - 1)), home = note.parentNode;
  const panel = el('note'), access = el('access');
  const controls = access.parentNode;
  panel.querySelector('label').htmlFor = note.id;
  el('draft').remove();
  el('workout').append(access);
  const counter = document.createElement('p');
  counter.id = 'reportedDrops';
  counter.setAttribute('role','status');
  const clearDrops = watchDrops(viewer.querySelector('video'), el('play'), count => {
    counter.remove();
    if (count === undefined) return;
    counter.textContent = count === null ? 'Browser drop count unavailable.' :
      'Browser reported ' + count + ' dropped ' + (count === 1 ? 'frame.' : 'frames.');
    if (count > 0) panel.before(counter);
    else el('continuous').after(counter);
  });

  let dismiss;
  startHostedSession(context, {
    bind(open, close) {
      dismiss = () => {
        if (note.parentNode !== panel) return;
        close();
        clearDrops();
        if (viewer.open) viewer.close();
        home.append(note);
        el('workout').append(access);
        access.open = false;
      };
      // Native close() queues its event. A rapid reopen must finish the
      // previous visit first, then ignore its late notification.
      viewer.onclose = () => { if (!viewer.open) dismiss(); };
      viewer.oncancel = event => {
        event.preventDefault();
        dismiss();
      };
      el('back').onclick = dismiss;
      addEventListener('pagehide', dismiss);
      document.addEventListener('visibilitychange', () => { if (document.hidden) dismiss(); });
      if (typeof viewer.showModal !== 'function') {
        message.textContent = 'This browser cannot open the preview.';
        return;
      }
      launch.onclick = () => {
        if (launch.hidden || document.hidden || viewer.open) return;
        dismiss();
        // Move the actual draft, without copying its contents to any storage.
        panel.querySelector('p').before(note);
        controls.append(access);
        access.open = false;
        viewer.showModal();
        viewer.scrollTop = 0;
        open();
      };
      launch.hidden = false;
    },
    end([state, text] = ['withdrawn', 'Preview access was withdrawn.']) {
      const focused = viewer.open || launch === document.activeElement || access.contains(document.activeElement);
      dismiss();
      launch.hidden = access.hidden = true;
      el('dayBadge').textContent = 'Private · Text only';
      message.dataset.state = state;
      message.textContent = text;
      if (focused && !document.hidden) message.focus();
    }
  });
}
