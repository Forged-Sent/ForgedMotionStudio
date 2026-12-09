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
  const fallback = document.querySelector('#recording-fallback');
  let samples = [];
  const inspect = document.querySelector('#inspect-frame');
  const previous = document.querySelector('#previous-frame');
  const next = document.querySelector('#next-frame');
  const count = seconds * fps;
  let source, camera, callback, initialized;
  let presented = null, pending = savedFrame;
  let pendingKeepView = false;
  let checkDownload;

  function loaded() {
    return source && video.currentSrc === source && !video.error &&
      video.readyState >= 2 && Math.abs(video.duration - seconds) < 1 / fps;
  }
  function decoderUnavailable() {
    // currentSrc can be empty after WebKit rejects a source. The assigned URL
    // still identifies the checked camera, including across a camera switch.
    return Boolean(source && video.src === source && [3, 4].includes(video.error?.code));
  }
  function confirmed() {
    if (!loaded() || video.seeking || pending !== null) return null;
    // seeked can precede composition. A paused native scrub must never reuse
    // the previous frame's identity during that interval.
    if (video.paused && clockFrame() !== presented) return null;
    return presented;
  }
  function clockFrame() {
    return Math.min(count - 1, Math.floor(video.currentTime * fps + 1e-6));
  }
  function stepFrom() {
    return pending ?? confirmed() ?? clockFrame();
  }
  function refresh() {
    section.disabled = !loaded();
    inspect.disabled = confirmed() === null;
    previous.disabled = stepFrom() <= 0;
    next.disabled = stepFrom() >= count - 1;
    checkDownload?.();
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
  function seekFrame(index, {focusModel = false, keepView = false} = {}) {
    if (!video.paused || confirmed() !== index) {
      pending = index;
      pendingKeepView = keepView;
      video.pause();
      // A 3D scrub can arrive while the selected camera is still loading.
      // loadeddata applies the pending frame once the new source is seekable.
      if (source && video.currentSrc === source && video.readyState >= 1) {
        video.currentTime = (index + 0.25) / fps;
      }
      refresh();
    }
    alignModel?.(camera, index / fps, {focusModel, keepView});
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
  for (const button of section.querySelectorAll('[data-phase]')) {
    button.onclick = () => seekFrame(Math.round(count * phases[button.dataset.phase]));
  }
  previous.onclick = () => seekFrame(Math.max(0, stepFrom() - 1), {keepView:true});
  next.onclick = () => seekFrame(Math.min(count - 1, stepFrom() + 1), {keepView:true});
  video.addEventListener('loadeddata', () => {
    initialized = true;
    fallback.hidden = true;
    if (loaded() && pending !== null) seekFrame(pending, {keepView:pendingKeepView});
    refresh();
  });
  video.addEventListener('error', () => {
    if (!decoderUnavailable()) return;
    presented = pending = null;
    status.textContent = '';
    measurement.hidden = true;
    fallback.hidden = false;
    refresh();
  });
  video.addEventListener('pause', () => { if (confirmed() !== null) describe(presented); });
  video.addEventListener('play', () => { measurement.hidden = true; refresh(); });
  video.addEventListener('seeking', () => {
    inspect.disabled = true;
    status.textContent = '';
    measurement.hidden = true;
    // A native scrub can supersede a requested pose before it was presented.
    if (pending !== null && clockFrame() !== pending) pending = null;
    refresh();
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
    seekFrame(index, {focusModel:true});
  };
  return {
    recording(media, modelHash, url, schema) {
      const proof = media.recorded_body;
      if (media.status !== 'PASS' || media.glb_sha256 !== modelHash || proof?.schema !== schema) {
        throw Error('Recording evidence differs from the timed model or its build record.');
      }
      let summary = 'Earlier build checked the encoded recording against its captured frames.';
      const version = ['fms-recorded-body/1', 'fms-recorded-body/2', 'fms-recorded-body/3',
        'fms-recorded-body/4', 'fms-recorded-body/5', 'fms-recorded-body/6'].indexOf(schema) + 1;
      if (version >= 2) {
        if (proof.glb_sha256 !== modelHash || !['front', 'side', 'three'].every(view => {
          const camera = proof.cameras?.[view];
          const shape = camera?.silhouette;
          const phasePassed = version < 3 || camera?.phase_alignment?.status === 'PASS';
          const motion = camera?.local_motion;
          const motionPassed = version < 4 || (motion?.status === 'PASS' &&
            motion.failed_pairs === 0 && motion.compared_pairs > 0 && motion.compared_pairs + motion.below_resolution_pairs === count * 4);
          const holds = camera?.capture_holds;
          const holdsPassed = version < 5 || (holds?.status === 'PASS' &&
            holds.frames === count && holds.failed_frames?.length === 0);
          if (version >= 6) {
            const replay = camera?.encode_replay;
            const mp4 = view === 'three' ? media.mp4_sha256 : media.camera_previews?.[view]?.sha256;
            if (replay?.frames !== count || !/^[0-9a-f]{64}$/.test(mp4) || replay.mp4_sha256 !== mp4 ||
                camera.video_sha256 !== mp4 || !/^[0-9a-f]{64}$/.test(holds?.png_sequence_sha256) ||
                replay.png_sequence_sha256 !== holds.png_sequence_sha256) return false;
          }
          return phasePassed && motionPassed && holdsPassed && camera?.frames === count && camera.failed_frames?.length === 0 && shape?.frames === count &&
            shape.maximum_missing_patches === 0 && shape.maximum_extra_patches === 0 && shape.first_failure === null;
        })) throw Error('The recorded silhouettes lack a passing check for every frame.');
        summary = `All ${count} frames per camera passed the projected skin silhouette check.`;
        if (version >= 3) summary += ' The full rep also passed the one-frame timing check.';
        if (version >= 4) summary += ' Short intervals with measurable silhouette movement passed the local motion check.';
        if (version >= 5) summary += ' Each camera was also screened for repeated captures.';
        if (version >= 6) summary += ' Encoding the checked captures a second time reproduced each MP4 byte for byte.';
      } else if (version === 1) {
        summary = 'Earlier build checked body landmarks in each frame. Silhouette comparison was unavailable.';
      } else if (schema !== undefined) {
        throw Error('Unrecognized recording evidence version.');
      }
      const note = section.querySelector('#recording-evidence');
      note.querySelector('span').textContent = summary;
      note.querySelector('a').href = url;
      note.hidden = false;
    },
    lastFrame:count - 1,
    nearestFrame:time => Math.min(count - 1, Math.max(0, Math.round(time * fps))),
    scrub:index => seekFrame(index, {keepView:true}),
    decoderUnavailable,
    downloadFrame() {
      if (decoderUnavailable()) return null;
      const index = confirmed();
      if (index !== null || !video.requestVideoFrameCallback || !video.paused ||
          (pending === null && !video.seeking)) return index;
      // The reviewer may click Download in the same turn as a scrub. Bind the
      // link to that choice only after Chromium presents the requested frame.
      const target = pending ?? clockFrame(), original = source;
      return new Promise((resolve, reject) => {
        function finish(error) {
          clearTimeout(timeout);
          checkDownload = null;
          if (error) reject(Error(error));
          else resolve(confirmed());
        }
        const timeout = setTimeout(() => finish('The recording has not presented the selected frame. Check the preview and retry.'), 5000);
        checkDownload = () => {
          if (source === original && decoderUnavailable()) {
            finish();
          } else if (source !== original || !video.paused || (pending ?? clockFrame()) !== target) {
            finish('The selected frame changed. Download again for the current pose.');
          } else if (confirmed() === target) {
            finish();
          }
        };
        checkDownload();
      });
    },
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
      const link = fallback.querySelector('a');
      link.href = source;
      link.download = name + '.mp4';
      link.textContent = 'Download ' + link.download;
      fallback.hidden = true;
      video.src = url;
      if (video.requestVideoFrameCallback) callback = video.requestVideoFrameCallback(observe);
    },
    detach() {
      fallback.hidden = true;
      fallback.querySelector('a').removeAttribute('href');
      if (loaded() && pending === null) {
        pending = confirmed() ?? Math.min(count - 1, Math.max(0, Math.floor(video.currentTime * fps)));
      }
      if (callback !== undefined) video.cancelVideoFrameCallback(callback);
      callback = undefined;
      source = null;
      presented = null;
      pendingKeepView = false;
      status.textContent = '';
      measurement.hidden = true;
      refresh();
    },
    confirmed,
  };
}
