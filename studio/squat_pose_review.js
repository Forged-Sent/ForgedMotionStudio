// Both qualified timed camera recordings contain one frame per 1/30 s, starting
// at standing. The duplicate standing endpoint belongs to the next loop.
const fps = 30;
const phases = {stand: 0, descent: 1 / 3, bottom: 1 / 2, ascent: 2 / 3};

export function readReviewPoint(fragment) {
  if (!fragment.includes('=')) return null;
  const params = new URLSearchParams(fragment.slice(1));
  const zip = params.get('zip');
  const frame = params.get('frame');
  if (params.size !== 2 || !/^[a-f0-9]{64}$/.test(zip ?? '') || !/^(0|[1-9]\d{0,2})$/.test(frame ?? '')) {
    throw Error('Invalid saved frame link. Open a timed review ZIP from the library to start a new review.');
  }
  return {zip, frame: Number(frame)};
}

export function enablePoseReview(seconds, alignModel, savedFrame = null) {
  const video = document.querySelector('video');
  const section = document.querySelector('#pose-review');
  const status = document.querySelector('#recorded-pose');
  const measurement = document.querySelector('#pose-measurement');
  let samples = [];
  const inspect = document.querySelector('#inspect-frame');
  const count = seconds * fps;
  let source, camera, callback, initialized;
  let presented = null, pending = savedFrame;

  function loaded() {
    return source && video.currentSrc === source && !video.error &&
      video.readyState >= 2 && Math.abs(video.duration - seconds) < 1 / fps;
  }
  function confirmed() {
    if (!loaded() || video.seeking || pending !== null) return null;
    // seeked can precede composition. A paused native scrub must never reuse
    // the previous frame's identity during that interval.
    if (video.paused && Math.min(count - 1, Math.floor(video.currentTime * fps + 1e-6)) !== presented) return null;
    return presented;
  }
  function refresh() {
    section.disabled = !loaded();
    inspect.disabled = confirmed() === null;
  }
  function describe(index) {
    status.textContent = `${camera === 'front' ? 'Front' : 'Side'} · ${(index / fps).toFixed(3)} s · frame ${index + 1} of ${count}`;
    const sample = video.paused && samples.find(row => row.frame_index === index);
    measurement.hidden = !sample;
    if (sample) {
      const wrist = sample.wrist_ahead_of_shoulder_mm;
      measurement.textContent = `Left rig landmarks · hip ${sample.hip_above_knee_mm.toFixed(0)} mm above knee, ` +
        `trunk ${sample.trunk_forward_deg.toFixed(1)}° forward of vertical, wrist ${Math.abs(wrist).toFixed(0)} mm ` +
        `${wrist < 0 ? 'behind' : 'ahead of'} shoulder.`;
    }
  }
  function seekFrame(index, focusModel = false) {
    if (video.paused && confirmed() === index) {
      alignModel?.(camera, index / fps, focusModel);
      return;
    }
    pending = index;
    inspect.disabled = true;
    video.pause();
    // Seek inside the intended MP4 frame, including the final stored frame.
    video.currentTime = (index + 0.25) / fps;
    // Align even in a background tab where the compositor may defer callbacks.
    alignModel?.(camera, index / fps, focusModel);
  }
  function observe(_, metadata) {
    if (video.currentSrc === source && (initialized || pending === null)) {
      const index = Math.round(metadata.mediaTime * fps);
      if (index >= 0 && index < count && (pending === null || pending === index)) {
        pending = null;
        presented = index;
        describe(index);
      }
      refresh();
    }
    callback = video.requestVideoFrameCallback(observe);
  }
  section.hidden = false;
  section.disabled = true;
  inspect.hidden = !alignModel || !video.requestVideoFrameCallback;
  for (const button of section.querySelectorAll('button')) {
    button.onclick = () => seekFrame(Math.round(count * phases[button.dataset.phase]));
  }
  video.addEventListener('loadeddata', () => {
    initialized = true;
    if (loaded() && pending !== null) seekFrame(pending);
    refresh();
  });
  video.addEventListener('pause', () => { if (confirmed() !== null) describe(presented); });
  video.addEventListener('play', () => { measurement.hidden = true; });
  video.addEventListener('seeking', () => {
    inspect.disabled = true;
    status.textContent = '';
    measurement.hidden = true;
    // A native scrub can supersede a requested pose before it was presented.
    if (pending !== null && Math.floor(video.currentTime * fps) !== pending) pending = null;
  });
  video.addEventListener('seeked', () => {
    if (!video.requestVideoFrameCallback && loaded()) {
      pending = null;
      status.textContent = `${camera} · recording paused at ${video.currentTime.toFixed(3)} s`;
    }
    if (confirmed() !== null) describe(presented);
    refresh();
  });
  inspect.onclick = () => {
    const index = confirmed();
    if (index === null) return;
    seekFrame(index, true);
  };
  return {
    evidence(timeline, modelHash, url) {
      if (timeline.status !== 'PASS' || timeline.duration_s !== seconds || timeline.glb_sha256 !== modelHash) {
        throw Error('Pose evidence does not match this timed model.');
      }
      const poses = timeline.review_poses;
      if (poses !== undefined) {
        if (poses?.fps !== fps || !Array.isArray(poses.samples) || poses.samples.length !== 4 ||
            !Object.entries(phases).every(([phase, fraction]) => poses.samples.some(row => row.phase === phase &&
              row.frame_index === Math.round(count * fraction) &&
              [row.hip_above_knee_mm, row.trunk_forward_deg, row.wrist_ahead_of_shoulder_mm].every(Number.isFinite)))) {
          throw Error('Incomplete measured poses for the recorded timeline.');
        }
        samples = poses.samples;
      }
      const link = section.querySelector('a');
      link.textContent = poses ? 'Pose evidence' : 'Timing evidence';
      link.href = url;
      link.target = '_blank';
      link.hidden = false;
    },
    attach(url, name) {
      source = new URL(url, location.href).href;
      camera = name;
      initialized = false;
      video.src = url;
      if (video.requestVideoFrameCallback) callback = video.requestVideoFrameCallback(observe);
    },
    detach() {
      if (loaded() && pending === null) {
        pending = confirmed() ?? Math.min(count - 1, Math.max(0, Math.floor(video.currentTime * fps)));
      }
      if (callback !== undefined) video.cancelVideoFrameCallback(callback);
      callback = undefined;
      source = null;
      presented = null;
      status.textContent = '';
      measurement.hidden = true;
      refresh();
    },
    confirmed,
  };
}
