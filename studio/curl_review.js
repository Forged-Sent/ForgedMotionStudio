import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {lightAthleteScene} from './athlete_appearance.js';
import {sha256} from './review/packet.js';

const $ = id => document.getElementById(id);
const types = {glb:'model/gltf-binary', context:'video/mp4', poster:'image/png',
  geometry:'application/json', recipe:'application/json'};
const download = {archive:'archive', model:'glb', recording:'context', poster:'poster', report:'geometry', recipe:'recipe'};
const handView = name => name === 'palm' || name === 'wrist';
const cameras = {front:[0, .95, 3.72], right:[-3.72, .99, 0], oblique:[-2.65, 1.26, 2.65]};

function releaseModel(model) {
  model.traverse(node => {
    node.geometry?.dispose();
    node.skeleton?.dispose();
    for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
      if (!material) continue;
      for (const value of Object.values(material)) {
        if (value?.isTexture) {
          value.dispose();
          value.source?.data?.close?.();
        }
      }
      material.dispose();
    }
  });
}

async function preview(bytes, review, host) {
  const {scene:model, animations} = await new GLTFLoader().parseAsync(bytes, '');
  let wrist, tool;
  model.traverse(node => {
    const name = node.userData.name || node.name;
    if (name === 'wrist.R') wrist = node;
    if (name === 'Dumbbell') tool = node;
    if (node.isMesh) node.castShadow = node.receiveShadow = true;
    if (node.isSkinnedMesh) node.frustumCulled = false;
  });
  if (!wrist || tool?.parent !== wrist || animations.length !== 1 || animations[0].duration !== review.duration_s) {
    releaseModel(model);
    throw Error('The decoded GLB has a different clock or wrist attachment');
  }
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({antialias:true});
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
  function draw() { renderer.render(scene, camera); }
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
    if (handView(cameraName)) view(cameraName);
    else draw();
  }
  view('front');
  return {view, seek, pose:() => ({time:action.time, dumbbell:tool.getWorldPosition(new THREE.Vector3()).toArray()}),
    dispose() {
      observer.disconnect();
      controls.dispose();
      mixer.stopAllAction();
      mixer.uncacheRoot(model);
      releaseModel(scene);
      renderer.dispose();
      renderer.domElement.remove();
    }};
}

async function selectReview(file, expected) {
  if (!file?.size || file.size > 32 * 1024 * 1024) throw Error('Choose a nonempty review ZIP up to 32 MiB');
  const response = await fetch('/api/animation-reviews/curl', {method:'POST',
    headers:{'Content-Type':'application/zip', 'X-Review-SHA256':expected}, body:file});
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw Error('Start python studio/serve.py and open its local address');
  }
  const review = await response.json();
  if (!response.ok) throw Error(review.error);
  if (review.archive_sha256 !== expected || await sha256(await file.arrayBuffer()) !== expected) {
    throw Error('The verified ZIP differs from the selected revision');
  }
  const blobs = await Promise.all(Object.entries(types).map(async ([key, type]) => {
    const {start, bytes, sha256:checksum} = review.members[key];
    if (!Number.isSafeInteger(start) || start < 0 || !Number.isSafeInteger(bytes) ||
        bytes <= 0 || start + bytes > file.size) throw Error('Invalid stored review member ' + key);
    const blob = file.slice(start, start + bytes, type);
    if (await sha256(await blob.arrayBuffer()) !== checksum) throw Error('Changed review member ' + key);
    return [key, blob];
  }));
  return {review, blobs:Object.fromEntries(blobs)};
}

function firstFrame(video, source, duration) {
  return new Promise((resolve, reject) => {
    function finish(error) {
      clearTimeout(timer);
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
    video.addEventListener('loadeddata', ready);
    video.addEventListener('error', failed);
    video.src = source;
  });
}

const video = document.querySelector('video');
const frames = $('frames');
const camera = $('curl-view');
const status = $('status');
const submit = $('receiver').querySelector('button');
let review, viewer, presentedTime, urls = {};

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
  video.requestVideoFrameCallback(presented);
}
if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(presented);
else video.ontimeupdate = () => { if (review) showTime(video.currentTime); };
camera.onchange = () => viewer?.view(camera.value);
frames.oninput = () => {
  video.pause();
  const time = Number(frames.value) / review.fps;
  video.currentTime = time + .0001;
  showTime(time);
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
}
window.addEventListener('pagehide', event => { if (!event.persisted) clear(); });

$('receiver').onsubmit = async event => {
  event.preventDefault();
  if (submit.disabled) return;
  submit.disabled = true;
  clear();
  status.textContent = 'Checking ZIP and its evidence…';
  try {
    const file = $('review-file').files[0];
    const expected = $('review-sha').value.trim().toLowerCase();
    const selected = await selectReview(file, expected);
    urls = Object.fromEntries(Object.entries({...selected.blobs, archive:file})
      .map(([key, blob]) => [key, URL.createObjectURL(blob)]));
    viewer = await preview(await selected.blobs.glb.arrayBuffer(), selected.review, $('canvas-box'));
    await firstFrame(video, urls.context, selected.review.duration_s);
    review = selected.review;
    $('preview-panel').hidden = $('interactive-view').hidden = !viewer;
    $('preview-warning').textContent = review.watermark.replace(/^wrist-mounted · /, '');
    $('archive-fingerprint').textContent = 'SHA-256 ' + expected;
    for (const [id, key] of Object.entries(download)) $(id).href = urls[key];
    $('archive').download = 'dumbbell-curl-' + expected.slice(0, 16) + '.zip';
    $('checks').replaceChildren(...review.checks.map(text => {
      const item = document.createElement('li');
      item.textContent = text;
      return item;
    }));
    frames.max = Math.round(review.duration_s * review.fps) - 1;
    camera.value = 'front';
    showTime(0);
    $('result').hidden = false;
    status.textContent = 'Package integrity PASS · Engineering ' + review.engineering + ' · Human review pending' +
      (viewer ? '' : ' · 3D preview unavailable');
    window.curlReview = {snapshot:() => ({camera:camera.value, presentedTime, pose:viewer?.pose(),
      archiveSha256:review.archive_sha256, engineering:review.engineering})};
  } catch (error) {
    clear();
    status.textContent = 'NOT VERIFIED. ' + error.message;
  } finally {
    submit.disabled = false;
  }
};
