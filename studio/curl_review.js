import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {lightAthleteScene, parseAthleteModel, releaseModel, releaseRenderer, watchPreviewContext} from './athlete_appearance.js';
import {sha256} from './review/packet.js';

const $ = id => document.getElementById(id);
const lifetime = new AbortController();
const types = {glb:'model/gltf-binary', context:'video/mp4', poster:'image/png',
  geometry:'application/json', recipe:'application/json', manifest:'application/json'};
const download = {archive:'archive', model:'glb', recording:'context', poster:'poster', report:'geometry',
  recipe:'recipe', manifest:'manifest'};
const handView = name => name === 'palm' || name === 'wrist';
const cameras = {front:[0, .95, 3.72], right:[-3.72, .99, 0], oblique:[-2.65, 1.26, 2.65]};
// The page owns a single context. Each verified ZIP owns its scene and controls.
let renderer;

async function preview(bytes, review, host) {
  const {scene:model, animations} = await parseAthleteModel(bytes, lifetime.signal);
  let wrist, tool, elbow;
  model.traverse(node => {
    const name = node.userData.name || node.name;
    if (name === 'wrist.R') wrist = node;
    if (name === 'Dumbbell') tool = node;
    if (name === 'lowerarm01.R') elbow = node;
    if (node.isMesh) node.castShadow = node.receiveShadow = true;
    if (node.isSkinnedMesh) node.frustumCulled = false;
  });
  if (!elbow || !wrist || tool?.parent !== wrist || animations.length !== 1 || animations[0].duration !== review.duration_s) {
    releaseModel(model);
    throw Error('The decoded GLB has a different clock or arm rig');
  }
  try {
    renderer ??= new THREE.WebGLRenderer({antialias:true});
  } catch {
    releaseModel(model);
    return null;
  }
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(35, 1, .006, 30);
  const controls = new OrbitControls(camera, renderer.domElement);
  const palmInWrist = new THREE.Matrix4().set(...review.wrist_from_palm.flat());
  const mixer = new THREE.AnimationMixer(model);
  const action = mixer.clipAction(animations[0]).setLoop(THREE.LoopOnce, 1);
  action.clampWhenFinished = true;
  host.append(renderer.domElement);
  lightAthleteScene(THREE, renderer, scene);
  scene.add(model);
  const context = watchPreviewContext(renderer, () => renderer.render(scene, camera), displayAvailability);
  const {draw, available} = context;
  controls.addEventListener('change', draw);
  function resize() {
    if (!host.clientWidth || !host.clientHeight) return;
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    draw();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);

  function view(name) {
    camera.up.set(0, 1, 0);
    if (handView(name)) {
      const worldPalm = new THREE.Matrix4().multiplyMatrices(wrist.matrixWorld, palmInWrist);
      const palm = new THREE.Vector3().applyMatrix4(worldPalm);
      const joint = wrist.getWorldPosition(new THREE.Vector3());
      // The calibrated columns are across, normal and their cross product.
      const along = new THREE.Vector3(0, 0, 1).transformDirection(worldPalm);
      if (along.dot(palm.clone().sub(joint)) < 0) along.negate();
      camera.up.copy(along);
      controls.target.copy(name === 'palm' ? palm : joint);
      const direction = name === 'palm' ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, .25, 0);
      camera.position.copy(controls.target).addScaledVector(direction.transformDirection(worldPalm),
        name === 'palm' ? .46 : .38);
    } else if (name === 'elbow') {
      elbow.getWorldPosition(controls.target);
      camera.position.copy(controls.target);
      camera.position.x -= .43;
    } else {
      controls.target.set(0, .85, 0);
      camera.position.set(...cameras[name]);
    }
    controls.update();
    draw();
  }
  function seek(time, cameraName) {
    action.reset().play();
    mixer.setTime(time);
    model.updateMatrixWorld(true);
    if (handView(cameraName) || cameraName === 'elbow') view(cameraName);
    else draw();
  }
  function dispose() {
    context.dispose();
    observer.disconnect();
    controls.dispose();
    mixer.stopAllAction();
    mixer.uncacheRoot(model);
    releaseModel(scene);
    renderer.renderLists.dispose();
    renderer.domElement.remove();
  }
  try {
    view('front');
  } catch (error) {
    dispose();
    throw error;
  }
  return {view, seek, dispose, available, pose:() => available() ?
    {time:action.time, dumbbell:tool.getWorldPosition(new THREE.Vector3()).toArray()} : null};
}

function checkZipSize(file) {
  if (!file?.size || file.size > 32 * 1024 * 1024) throw Error('Choose a nonempty review ZIP up to 32 MiB');
}

async function readReview(response, unavailable) {
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw Error(unavailable);
  }
  const review = await response.json();
  if (!response.ok) throw Error(review.error);
  return review;
}

async function uploadReview(file, expected) {
  checkZipSize(file);
  const response = await fetch('/api/animation-reviews/curl', {method:'POST',
    headers:{'Content-Type':'application/zip', 'X-Review-SHA256':expected}, body:file});
  const review = await readReview(response, 'Start python studio/serve.py and open its local address');
  return {file, review};
}

async function portableReview(expected) {
  if (!/^[a-f0-9]{64}$/.test(expected)) throw Error('Open the Studio review address printed by the server');
  const review = await readReview(await fetch('/portable-review/curl.json', {cache:'no-store'}),
    'This server has no open curl review ZIP');
  if (review.archive_sha256 !== expected) throw Error('The review address identifies a different ZIP revision');
  const response = await fetch('/portable-review/review.zip', {cache:'no-store'});
  if (!response.ok) throw Error('Could not read the verified curl review ZIP');
  return {file:await response.blob(), review};
}

async function verifiedBlobs(file, expected, review) {
  checkZipSize(file);
  if (review.archive_sha256 !== expected || await sha256(await file.arrayBuffer()) !== expected) {
    throw Error('The verified ZIP differs from the selected revision');
  }
  if (review.engineering !== 'BLOCKED' || review.public_ready !== false) {
    throw Error('The curl review lacks its diagnostic verdict');
  }
  const blobs = await Promise.all(Object.entries(types).map(async ([key, type]) => {
    const {start, bytes, sha256:checksum} = review.members[key];
    if (!Number.isSafeInteger(start) || start < 0 || !Number.isSafeInteger(bytes) ||
        bytes <= 0 || start + bytes > file.size) throw Error('Invalid stored review member ' + key);
    const blob = file.slice(start, start + bytes, type);
    if (await sha256(await blob.arrayBuffer()) !== checksum) throw Error('Changed review member ' + key);
    return [key, blob];
  }));
  return Object.fromEntries(blobs);
}

function firstFrame(video, source, duration) {
  return new Promise((resolve, reject) => {
    function finish(error) {
      clearTimeout(timer);
      lifetime.signal.removeEventListener('abort', failed);
      video.removeEventListener('loadeddata', ready);
      video.removeEventListener('error', failed);
      if (error) reject(error);
      else resolve();
    }
    function ready() {
      if (video.duration !== duration || video.videoWidth !== 320 || video.videoHeight !== 320) {
        finish(Error('The decoded MP4 differs from its recorded clock or size'));
      } else finish();
    }
    function failed() { finish(Error('Could not decode the archived curl MP4')); }
    const timer = setTimeout(failed, 15000);
    lifetime.signal.addEventListener('abort', failed, {once:true});
    video.addEventListener('loadeddata', ready);
    video.addEventListener('error', failed);
    video.src = source;
  });
}

const video = document.querySelector('video');
const frames = $('frames');
const camera = $('curl-view');
const status = $('status');
const receiver = $('receiver');
const submit = receiver.querySelector('button');
let review, viewer, presentedTime, urls = {};

function displayAvailability() {
  if (!review) return;
  const interactive = viewer?.available();
  $('preview-panel').hidden = $('interactive-view').hidden = !interactive;
  status.textContent = 'Package integrity PASS · Engineering ' + review.engineering + ' · Human review pending' +
    (interactive ? '' : ' · 3D preview unavailable. Use the recording.');
}

function showTime(time) {
  viewer?.seek(Math.min(time, review.duration_s), camera.value);
  frames.value = Math.min(Number(frames.max), Math.round(time * review.fps));
  $('frame-status').textContent = `${Number(frames.value)+1} of ${Number(frames.max)+1} · ${time.toFixed(3)} s`;
}
function presented(_, {mediaTime}) {
  if (review) {
    presentedTime = mediaTime;
    showTime(mediaTime);
  }
  if (!lifetime.signal.aborted) callback = video.requestVideoFrameCallback(presented);
}
let callback;
if (video.requestVideoFrameCallback) callback = video.requestVideoFrameCallback(presented);
else video.ontimeupdate = () => { if (review) showTime(video.currentTime); };
camera.onchange = () => viewer?.view(camera.value);
function seekFrame(frame) {
  video.pause();
  const time = Math.min(frame, Number(frames.max)) / review.fps;
  video.currentTime = time + .0001;
  showTime(time);
}
frames.oninput = () => seekFrame(Number(frames.value));
$('fold-frame').onclick = () => {
  if (viewer) camera.value = 'elbow';
  seekFrame(Math.round(review.elbow_fold.time_s * review.fps));
};

function clear() {
  $('result').hidden = true;
  delete window.curlReview;
  review = presentedTime = undefined;
  viewer?.dispose();
  viewer = undefined;
  video.pause();
  video.removeAttribute('src');
  video.load();
  Object.values(urls).forEach(URL.revokeObjectURL);
  urls = {};
  for (const id of Object.keys(download)) $(id).removeAttribute('href');
}
window.addEventListener('pagehide', event => {
  if (event.persisted || lifetime.signal.aborted) return;
  lifetime.abort();
  if (callback != null) video.cancelVideoFrameCallback(callback);
  video.ontimeupdate = null;
  clear();
  if (renderer) releaseRenderer(renderer);
  renderer = undefined;
});

async function openArchive(expected, select) {
  if (submit.disabled) return;
  submit.disabled = $('review-file').disabled = $('review-sha').disabled = true;
  clear();
  status.textContent = 'Checking ZIP and its evidence…';
  try {
    const {file, review:selection} = await select();
    const blobs = await verifiedBlobs(file, expected, selection);
    lifetime.signal.throwIfAborted();
    for (const [key, blob] of Object.entries({...blobs, archive:file})) urls[key] = URL.createObjectURL(blob);
    viewer = await preview(await blobs.glb.arrayBuffer(), selection, $('canvas-box'));
    await firstFrame(video, urls.context, selection.duration_s);
    lifetime.signal.throwIfAborted();
    review = selection;
    displayAvailability();
    $('preview-warning').textContent = review.watermark.replace(/^wrist-mounted · /, '');
    $('archive-fingerprint').textContent = 'SHA-256 ' + expected;
    for (const [id, key] of Object.entries(download)) $(id).href = urls[key];
    $('archive').download = 'dumbbell-curl-' + expected.slice(0, 16) + '.zip';
    $('checks').replaceChildren(...review.checks.map(text => {
      const item = document.createElement('li');
      item.textContent = text;
      return item;
    }));
    const fold = review.elbow_fold;
    $('fold-witness').hidden = !fold;
    if (fold) {
      $('fold-reading').textContent = `Elbow fold limit exceeded at ${fold.failed_samples} of ${fold.samples} poses. ` +
        `Faces ${fold.faces.join(' and ')} add ${fold.added_deg.toFixed(3)}° at ${fold.time_s.toFixed(3)} s ` +
        `with a ${fold.limit_deg}° limit.`;
    }
    frames.max = Math.round(review.duration_s * review.fps) - 1;
    camera.value = 'front';
    showTime(0);
    $('result').hidden = false;
    window.curlReview = {snapshot:() => ({camera:camera.value, presentedTime, pose:viewer?.pose(),
      archiveSha256:review.archive_sha256, engineering:review.engineering})};
  } catch (error) {
    if (lifetime.signal.aborted) return;
    clear();
    status.textContent = 'NOT VERIFIED. ' + error.message;
  } finally {
    submit.disabled = $('review-file').disabled = $('review-sha').disabled = false;
  }
}

$('review-file').onchange = $('review-sha').oninput = () => {
  if (!review) return;
  clear();
  status.textContent = 'NOT VERIFIED. Open the package to check this ZIP and checksum.';
};

receiver.onsubmit = event => {
  event.preventDefault();
  const file = $('review-file').files[0];
  const expected = $('review-sha').value.trim().toLowerCase();
  return openArchive(expected, () => uploadReview(file, expected));
};

const portableHash = new URLSearchParams(location.search).get('sha256');
if (portableHash !== null) {
  receiver.hidden = true;
  $('studio-library').hidden = true;
  openArchive(portableHash, () => portableReview(portableHash));
}
