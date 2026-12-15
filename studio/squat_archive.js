import {sha256} from './review/packet.js';
import {contactStudy} from './squat_build_controls.js';

// The four qualified exports in squat_timing.ARM_PATHS. A receiver without
// Three.js can identify the exact stored clip independently of the loose reports.
const timedModels = {
  'low-arm': {
    3: '38d4a2a728173515d359d2a0f1232cfbc98fed95b2bf11abb6aceca49623ef2f',
    4: 'd0ca2db42a084b0fd20c9a018f5def2c662f03784e48a986a6b0b7df9d83e496',
  },
  counterbalance: {
    3: '7e09c37e862778d74c42be2a4f9f53c64b766ac7976e7c4ec2e1da1cc3bbd6db',
    4: '1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf',
  },
};

async function read(base, file, hashes, headers) {
  const response = await fetch(base + file, {cache: 'no-store', headers});
  if (!response.ok) {
    const detail = response.headers.get('Content-Type')?.includes('application/json') && (await response.json()).error;
    throw Error(detail || `${file} is unavailable (HTTP ${response.status}).`);
  }
  if (hashes && await sha256(await response.clone().arrayBuffer()) !== hashes[file]) {
    throw Error(`${file} differs from the timed build receipt. Build again to restore this recipe.`);
  }
  return response;
}

async function record(base, file, hashes) {
  const response = await read(base, file, hashes);
  try {
    return await response.json();
  } catch {
    throw Error(`${file} could not be read as JSON.`);
  }
}

async function archiveEntry(base, modelHash, camera, hashes) {
  if (!['front', 'side'].includes(camera)) throw Error('Select a supported camera.');
  const index = await record(base, 'review-archives.json', hashes);
  if (index?.schema !== 'fms-squat-archives/1' || index.glb_sha256 !== modelHash) {
    throw Error('The review index does not match the displayed model.');
  }
  const entry = index.archives?.[camera];
  const hash = /^[a-f0-9]{64}$/;
  if (typeof entry?.sha256 !== 'string' || !hash.test(entry.sha256) ||
      !hash.test(entry.preview_sha256) || !hash.test(index.validation_sha256) ||
      entry.file !== `air-squat-${camera}-${entry.sha256.slice(0, 16)}.zip`) {
    throw Error(`The index is missing a valid ${camera} archive.`);
  }
  if (hashes && (entry.sha256 !== hashes[entry.file] || entry.preview_sha256 !== hashes[camera + '.mp4'] ||
      index.validation_sha256 !== hashes['validation.json'])) {
    throw Error(`The ${camera} package differs from the timed build receipt. Build again to restore this recipe.`);
  }
  return {entry, validationHash: index.validation_sha256};
}

function requirePass(verdict, modelHash, build) {
  if (verdict?.technical_pass !== true || verdict.glb_sha256 !== modelHash ||
      verdict.public_ready !== false || verdict.movement_approved !== false || verdict.appearance_approved !== false) {
    throw Error('The displayed model has no matching technical pass for internal review.');
  }
  if (build) {
    if (verdict.fixture !== `mpfb-${build.arm_path}-timed` || verdict.build_id !== build.build_id ||
        verdict.duration_s !== build.duration_s) throw Error('Validation does not match this timed build.');
  } else if (verdict.fixture !== 'mpfb-low-arm-contact') {
    throw Error('Validation does not identify the low-arm contact fixture.');
  }
}

async function verifyValidation(base, modelHash, build, expectedHash) {
  const response = await read(base, 'validation.json');
  requirePass(await response.clone().json(), modelHash, build);
  if (await sha256(await response.arrayBuffer()) !== expectedHash) throw Error('validation.json failed its SHA-256 check.');
}

async function reviewArchive(base, modelHash, camera, previewHash, build, hashes) {
  const {entry, validationHash} = await archiveEntry(base, modelHash, camera, hashes);
  if (entry.preview_sha256 !== previewHash) throw Error('The index no longer matches the displayed recording.');
  const headers = build ? {
    'X-Review-Recording': previewHash,
    'X-Review-Validation': validationHash,
    'X-Review-Provenance': hashes['provenance.json'],
  } : undefined;
  const bytes = await (await read(base, entry.file, null, headers)).arrayBuffer();
  if (await sha256(bytes) !== entry.sha256) throw Error(`${entry.file} failed its SHA-256 check.`);
  await verifyValidation(base, modelHash, build, validationHash);
  return {file: entry.file, bytes, sha256: entry.sha256};
}

export async function enableArchive(base, displayedBytes, build = null, poses = null) {
  const controls = document.querySelector('#archive-controls');
  const camera = document.querySelector('#archive-camera');
  const button = document.querySelector('#archive-save');
  const status = document.querySelector('#archive-status');
  const retry = document.querySelector('#archive-retry');
  const preview = document.querySelector('video');
  const reopen = document.querySelector('#reopen-frame');
  const packageName = build ? 'review ZIP' : 'contact study ZIP';
  button.textContent = 'Download ' + packageName;
  const modelHash = await sha256(displayedBytes);
  if (!build && modelHash !== contactStudy.glb_sha256) {
    throw Error('The contact model differs from the qualified Low Arm export.');
  }
  let hashes;
  if (build) {
    if (modelHash !== build.glb_sha256) throw Error('The displayed GLB failed the build SHA-256 check.');
    if (modelHash !== timedModels[build.arm_path]?.[build.duration_s]) {
      throw Error('The stored GLB differs from the qualified export for this arm path and duration.');
    }
    hashes = (await record(base, 'receipt.json'))?.files_sha256;
    if (hashes?.['squat-technical.glb'] !== modelHash) throw Error('The timed build receipt identifies a different GLB.');
    const evidence = ['validation.json', 'provenance.json', 'timeline.json', 'media.json'];
    const reports = await Promise.all(evidence.map(async file => (await read(base, file, hashes)).blob()));
    const [validation, provenance, timeline, media] = await Promise.all(reports.map(async blob => JSON.parse(await blob.text())));
    requirePass(validation, modelHash, build);
    if (validation.timeline_sha256 !== hashes['timeline.json']) throw Error('Pose evidence differs from the validated timeline.');
    if (provenance.build_id !== build.build_id || provenance.glb_sha256 !== modelHash ||
        provenance.motion?.source?.kind !== 'synthetic' || provenance.reference?.rights_review !== 'unreviewed' ||
        provenance.public_ready !== false) throw Error('Provenance does not identify this internal synthetic build.');
    // Keep the links on the exact evidence the reviewer opened across a subsequent rebuild.
    const model = 'squat-technical.glb';
    const urls = [...reports, new Blob([displayedBytes], {type:'model/gltf-binary'})].map(blob => URL.createObjectURL(blob));
    [...evidence, model].forEach((file, i) => {
      const link = document.querySelector(`[data-file="${file}"]`);
      link.href = urls[i];
      if (file === model) link.download = model;
      else link.target = '_blank';
    });
    poses.evidence(timeline, modelHash, document.querySelector('[data-file="timeline.json"]').href);
    poses.recording(media, modelHash, document.querySelector('[data-file="media.json"]').href, build.recording_evidence);
    window.addEventListener('pagehide', event => {
      if (!event.persisted) urls.forEach(url => URL.revokeObjectURL(url));
    });
  }
  let request = 0, previewHash, previewUrl;
  function clearPreview() {
    poses?.detach();
    reopen.hidden = true;
    reopen.removeAttribute('href');
    previewHash = null;
    button.disabled = true;
    preview.pause();
    preview.removeAttribute('src');
    preview.load();
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }
  function showFailure(message) {
    clearPreview();
    status.textContent = 'Recording unavailable. ' + message;
    retry.hidden = false;
  }
  async function changeCamera() {
    const id = ++request;
    const view = camera.value;
    clearPreview();
    retry.hidden = true;
    status.textContent = `Checking the ${view} recording…`;
    try {
      const {entry, validationHash} = await archiveEntry(base, modelHash, view, hashes);
      if (!build) await verifyValidation(base, modelHash, null, validationHash);
      const bytes = await (await read(base, view + '.mp4')).arrayBuffer();
      const actual = await sha256(bytes);
      if (id !== request) return;
      if (actual !== entry.preview_sha256) throw Error(`${view}.mp4 failed its SHA-256 check.`);
      previewHash = actual;
      previewUrl = URL.createObjectURL(new Blob([bytes], {type: 'video/mp4'}));
      if (poses) poses.attach(previewUrl, view);
      else preview.src = previewUrl;
    } catch (error) {
      if (id === request) showFailure(error.message);
    }
  }
  preview.preload = 'auto';
  preview.onloadeddata = () => {
    if (!previewUrl || preview.currentSrc !== previewUrl || !preview.videoWidth) return;
    if (build && Math.abs(preview.duration - build.duration_s) > 1 / 30) {
      showFailure('The decoded recording duration differs from the timed recipe. Build again to restore this camera.');
      return;
    }
    button.disabled = false;
    status.textContent = '';
  };
  preview.onerror = () => {
    if (!previewUrl || preview.src !== previewUrl || !preview.error) return;
    if (previewHash && poses?.decoderUnavailable()) {
      // The member hash is verified. The ZIP itself is still checked on download.
      button.disabled = false;
      reopen.hidden = true;
      reopen.removeAttribute('href');
      retry.hidden = false;
      status.textContent = 'Verified ' + camera.value + ' recording. The review ZIP is available.';
    } else {
      showFailure('The verified MP4 could not be played.');
    }
  };
  camera.onchange = changeCamera;
  retry.onclick = changeCamera;
  controls.hidden = false;
  changeCamera();
  button.onclick = async () => {
    const view = camera.value;
    const id = request;
    reopen.hidden = true;
    camera.disabled = button.disabled = true;
    status.textContent = 'Checking the review ZIP…';
    try {
      const frame = await poses?.downloadFrame();
      if (id !== request) return;
      const {file, bytes, sha256} = await reviewArchive(base, modelHash, view, previewHash, build, hashes);
      if (id !== request) return;
      const url = URL.createObjectURL(new Blob([bytes], {type: 'application/zip'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = file;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = `Verified ${view} ${packageName}. Download started. ZIP SHA-256 ${sha256}`;
      if (frame != null && !poses?.decoderUnavailable()) {
        reopen.href = `?fixture=review-file#zip=${sha256}&frame=${frame}`;
        reopen.textContent = `Reopen ${view} at ${(frame / 30).toFixed(3)} s from this ZIP`;
        reopen.hidden = false;
      }
    } catch (error) {
      if (id === request) status.textContent = 'Download unavailable. ' + error.message;
    } finally {
      camera.disabled = false;
      if (id === request) button.disabled = !previewHash;
    }
  };
  return () => {
    ++request;
    clearPreview();
    controls.hidden = true;
  };
}
