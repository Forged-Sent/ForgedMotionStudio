import {sha256} from './review/packet.js';

async function read(base, file) {
  const response = await fetch(base + file, {cache: 'no-store'});
  if (!response.ok) throw Error(`${file} is unavailable (HTTP ${response.status}).`);
  return response;
}

async function record(base, file) {
  const response = await read(base, file);
  try {
    return await response.json();
  } catch {
    throw Error(`${file} could not be read as JSON.`);
  }
}

async function archiveEntry(base, modelHash, camera) {
  if (!['front', 'side'].includes(camera)) throw Error('Select a supported camera.');
  const index = await record(base, 'review-archives.json');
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

async function reviewArchive(base, modelHash, camera, previewHash, build) {
  const {entry, validationHash} = await archiveEntry(base, modelHash, camera);
  if (entry.preview_sha256 !== previewHash) throw Error('The index no longer matches the displayed recording.');
  const bytes = await (await read(base, entry.file)).arrayBuffer();
  if (await sha256(bytes) !== entry.sha256) throw Error(`${entry.file} failed its SHA-256 check.`);
  const response = await read(base, 'validation.json');
  requirePass(await response.clone().json(), modelHash, build);
  if (await sha256(await response.arrayBuffer()) !== validationHash) throw Error('validation.json failed its SHA-256 check.');
  return {file: entry.file, bytes, sha256: entry.sha256};
}

export async function enableArchive(base, displayedBytes, build = null) {
  const controls = document.querySelector('#archive-controls');
  const camera = document.querySelector('#archive-camera');
  const button = document.querySelector('#archive-save');
  const status = document.querySelector('#archive-status');
  const retry = document.querySelector('#archive-retry');
  const preview = document.querySelector('video');
  const modelHash = await sha256(displayedBytes);
  if (build) {
    if (modelHash !== build.glb_sha256) throw Error('The displayed GLB failed the build SHA-256 check.');
    requirePass(await record(base, 'validation.json'), modelHash, build);
  }
  let request = 0, previewHash, previewUrl;
  function clearPreview() {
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
      const {entry} = await archiveEntry(base, modelHash, view);
      const bytes = await (await read(base, view + '.mp4')).arrayBuffer();
      const actual = await sha256(bytes);
      if (id !== request) return;
      if (actual !== entry.preview_sha256) throw Error(`${view}.mp4 failed its SHA-256 check.`);
      previewHash = actual;
      previewUrl = URL.createObjectURL(new Blob([bytes], {type: 'video/mp4'}));
      preview.src = previewUrl;
    } catch (error) {
      if (id === request) showFailure(error.message);
    }
  }
  preview.preload = 'auto';
  preview.onloadeddata = () => {
    if (!previewUrl || preview.currentSrc !== previewUrl || !preview.videoWidth) return;
    button.disabled = false;
    status.textContent = '';
  };
  preview.onerror = () => {
    if (previewUrl && preview.currentSrc === previewUrl) showFailure('The verified MP4 could not be decoded.');
  };
  camera.onchange = changeCamera;
  retry.onclick = changeCamera;
  controls.hidden = false;
  changeCamera();
  button.onclick = async () => {
    const view = camera.value;
    const id = request;
    camera.disabled = button.disabled = true;
    status.textContent = 'Checking the review ZIP…';
    try {
      const {file, bytes, sha256} = await reviewArchive(base, modelHash, view, previewHash, build);
      if (id !== request) return;
      const url = URL.createObjectURL(new Blob([bytes], {type: 'application/zip'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = file;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = `Verified ${view} review ZIP. Download started. ZIP SHA-256 ${sha256}`;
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
