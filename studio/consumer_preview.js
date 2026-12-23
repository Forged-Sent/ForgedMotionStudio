// The trusted module binds one resolved plan position. The inert data block
// may supply bytes only. No URL, file picker, plan or fallback lookup.
export function previewArchive({workout, film, members}, text) {
  const {bytes} = film.bundle;
  if (workout?.schema !== 'fms-consumer-selection/1' || workout.program !== 'Forged' ||
      workout.development_only !== true || workout.public_ready !== false ||
      !Number.isInteger(workout.day) || workout.day < 1 || workout.day > 365 ||
      !Number.isInteger(workout.slot) || workout.slot < 1 || typeof workout.fourth_day !== 'boolean' ||
      !/^[a-f0-9]{64}$/.test(workout.library_sha256) || !/^[a-f0-9]{64}$/.test(workout.film_id) ||
      workout.film_id !== film.film_id || JSON.stringify(workout.binding) !== JSON.stringify(film.binding) ||
      members.some(m => m.role === 'model'))
    throw Error('This film does not match the workout selection.');
  if (!Number.isInteger(bytes) || bytes < 1 || bytes > 1024 * 1024 ||
      text?.length !== 4 * Math.ceil(bytes / 3)) throw Error('Unexpected embedded ZIP size.');
  const raw = atob(text);
  if (raw.length !== bytes || btoa(raw) !== text) throw Error('Invalid embedded ZIP.');
  const data = new Uint8Array(bytes);
  for (let i = 0; i < bytes; i++) data[i] = raw.charCodeAt(i);
  // checkedFilm independently checks every member and the whole snapshot.
  return new Blob([data], {type:'application/zip'});
}

export async function previewNotices(archive, members) {
  const notices = members.filter(m => m.role === 'attribution' || m.role === 'license');
  return Promise.all(notices.map(async ({path, start, bytes}) => ({
    path, text:await archive.slice(start, start + bytes).text()
  })));
}

// A local diagnostic for comparing devices. Never accept it as a trust
// input. Preserve the callback sequence, even a second submission of zero.
export function previewTiming({film, members, workout}, reading, width, height) {
  const {frames, fps} = film.presentation;
  return {
    schema:'fms-consumer-timing/1', selection:workout, development_only:true, public_ready:false,
    bundle_sha256:film.bundle.sha256, video_sha256:members.find(r => r.role === 'video').sha256,
    viewport_css_px:[width,height], frames, fps, playback_rate:1, tolerance_us_exclusive:10,
    continuous:reading.exact ? 'PASS' : 'FAIL', observed:reading.observed,
    initial_media_time_s:reading.start, callbacks:reading.callbacks
  };
}

export function timingDownload(plan) {
  const link = document.getElementById('saveTiming');
  const summary = document.getElementById('timingBrief');
  let url;
  return reading => {
    if (url) URL.revokeObjectURL(url);
    url = null;
    link.removeAttribute('href');
    link.hidden = true;
    summary.hidden = true;
    if (!reading) return;
    const report = previewTiming(plan, reading, innerWidth, innerHeight);
    summary.textContent = (reading.exact ? 'In order' : 'Timing incomplete') +
      ' · ' + report.observed + '/' + report.frames;
    summary.dataset.state = reading.exact ? 'exact' : 'incomplete';
    summary.hidden = false;
    const file = new Blob([JSON.stringify(report)], {type:'application/json'});
    url = URL.createObjectURL(file);
    link.href = url;
    link.hidden = false;
  };
}
