import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {lightAthleteScene} from './athlete_appearance.js';
import {sha256} from './review/packet.js';

const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const runName = /^carry-[a-z0-9]+(?:-[a-z0-9]+)*$/;
const route = '/api/animation-reviews';

async function checkedBytes(url, hash) {
  if (!/^[a-f0-9]{64}$/.test(hash ?? '')) throw Error('Missing file fingerprint');
  const response = await fetch(url, {cache:'no-store'});
  if (!response.ok) throw Error('Missing review asset');
  const bytes = await response.arrayBuffer();
  if (await sha256(bytes) !== hash) throw Error('Review asset differs from its fingerprint');
  return bytes;
}

async function record(response) {
  const data = await response.json();
  if (!response.ok) throw Error(data.error ?? 'Local review failed');
  return data;
}

function preview(host, capture) {
  const scene = new THREE.Scene();
  const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:capture});
  host.append(renderer.domElement);
  lightAthleteScene(THREE, renderer, scene);
  const grid = new THREE.GridHelper(12, 48, 0x808786, 0x989e9e);
  grid.position.y = .00005;
  scene.add(grid);
  const camera = new THREE.PerspectiveCamera(35, 1, .006, 30);
  const controls = new OrbitControls(camera, renderer.domElement);
  const loader = new GLTFLoader();
  let model, mixer, action, duration, travel, named;
  const draw = () => renderer.render(scene, camera);
  controls.addEventListener('change', draw);
  function resize() {
    if (!host.clientWidth || !host.clientHeight) return;
    camera.aspect = host.clientWidth/host.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    draw();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  function view(name) {
    const target = new THREE.Vector3(0, .85, travel/2);
    const positions = {side:[3.15, .27, 0], front:[0, .10, 3.72], oblique:[2.52, .46, 2.52]};
    let offset = positions[name];
    if (!offset) {
      const [side, detail] = name.split('-');
      const wrist = named.get('wrist.' + side.toUpperCase());
      wrist.getWorldPosition(target);
      const sign = side === 'l' ? 1 : -1;
      if (detail === 'palm') {
        target.y -= .071;
        offset = [sign*.19, -.03, .35];
      } else {
        target.y += .023;
        offset = [sign*.31, .07, .24];
      }
    }
    controls.target.copy(target);
    camera.position.copy(target).add(new THREE.Vector3(...offset));
    controls.update();
    draw();
  }
  function seek(time) {
    if (!Number.isFinite(time) || time < 0 || time > duration + 1e-5) throw Error('Invalid capture time');
    action.reset().play();
    mixer.setTime(Math.min(time, duration));
    model.updateMatrixWorld(true);
    draw();
    return action.time;
  }
  async function modelFrom(bytes, seconds, distance, url) {
    const gltf = await loader.parseAsync(bytes, url ?? '');
    if (gltf.animations.length !== 1 || Math.abs(gltf.animations[0].duration - seconds) > 1e-5) {
      throw Error('Carry GLB differs from the recorded stride clock');
    }
    if (model) {
      mixer.stopAllAction();
      mixer.uncacheRoot(model);
      scene.remove(model);
      model.traverse(o => {
        o.geometry?.dispose();
        o.skeleton?.dispose();
        for (const mat of Array.isArray(o.material) ? o.material : [o.material]) {
          if (mat) {
            for (const value of Object.values(mat)) if (value?.isTexture) value.dispose();
            mat.dispose();
          }
        }
      });
    }
    model = gltf.scene;
    duration = seconds;
    travel = distance;
    named = new Map();
    scene.add(model);
    model.traverse(o => {
      if (o.userData.name || o.name) named.set(o.userData.name || o.name, o);
      if (o.isMesh) o.castShadow = o.receiveShadow = true;
      if (o.isSkinnedMesh) o.frustumCulled = false;
    });
    mixer = new THREE.AnimationMixer(model);
    action = mixer.clipAction(gltf.animations[0]).setLoop(THREE.LoopOnce, 1);
    action.clampWhenFinished = true;
    action.play();
    seek(0);
    view('side');
    resize();
  }
  function parity(expected, joints, mounted) {
    const skinned = [];
    model.traverse(node => { if (node.isSkinnedMesh) skinned.push(node); });
    if (skinned.length !== 1) throw Error('Missing the animated MPFB skin');
    const [mesh] = skinned;
    const point = new THREE.Vector3();
    if (expected.length !== mesh.geometry.attributes.position.count*3) throw Error('Skin correspondence changed');
    let skin_m = 0, joint_m = 0;
    mesh.skeleton.update();
    for (let i = 0; i < expected.length/3; i++) {
      mesh.getVertexPosition(i, point).applyMatrix4(mesh.matrixWorld);
      skin_m = Math.max(skin_m, Math.hypot(point.x-expected[3*i], point.y-expected[3*i+1], point.z-expected[3*i+2]));
    }
    for (const [name, coordinates] of Object.entries(joints)) {
      named.get(name).getWorldPosition(point);
      joint_m = Math.max(joint_m, point.distanceTo(new THREE.Vector3(...coordinates)));
    }
    const equipment = {};
    for (const [name, data] of Object.entries(mounted)) {
      const node = named.get(name);
      if (!node || node.parent !== named.get(data.wrist)) throw Error('Misplaced wrist implement');
      const observed = [];
      node.traverse(child => {
        if (!child.isMesh) return;
        const vertices = child.geometry.attributes.position;
        for (let i = 0; i < vertices.count; i++) {
          point.fromBufferAttribute(vertices, i).applyMatrix4(child.matrixWorld);
          observed.push(point.clone());
        }
      });
      const witnesses = [];
      for (let i = 0; i < data.points.length; i += 3) witnesses.push(new THREE.Vector3(...data.points.slice(i, i+3)));
      const nearest = (a,b) => Math.max(...a.map(p => Math.sqrt(Math.min(...b.map(q => q.distanceToSquared(p))))));
      equipment[name] = Math.max(nearest(observed,witnesses), nearest(witnesses,observed));
    }
    return {skin_m, joint_m, equipment};
  }
  return {modelFrom, seek, view, parity,
    frame: () => renderer.domElement.toDataURL('image/png'),
    pose: () => ({time:action.time, root:named.get('root').getWorldPosition(new THREE.Vector3()).toArray()})};
}

function capture() {
  const run = params.get('capture');
  if (!runName.test(run ?? '') || run.length > 70) throw Error('Invalid capture run');
  const directory = new URL('../outputs/animation-recipes/' + run + '/', location.href);
  document.body.classList.add('capture');
  $('capture').hidden = false;
  const renderer = preview($('capture'), true);
  window.animationCapture = {...renderer, async load(item, plan) {
    const bytes = await checkedBytes(new URL(item.glb, directory), item.sha256);
    await renderer.modelFrom(bytes, plan.duration_s, plan.travel_m, directory.href);
  }};
}

function namedBytes(data, key, mime) {
  const bytes = Uint8Array.from(atob(data[key]), char => char.charCodeAt(0));
  return URL.createObjectURL(new Blob([bytes], {type:mime}));
}

function author() {
  const video = document.querySelector('video');
  const frames = $('frames');
  const message = $('status');
  const result = $('result');
  let viewer, review, urls = [], current;
  function setTime(time) {
    viewer?.seek(time);
    frames.value = Math.min(Number(frames.max), Math.round(time*review.fps));
    $('frame-status').textContent = (Number(frames.value)+1) + ' of ' + (Number(frames.max)+1) + ' · ' + time.toFixed(3) + ' s';
  }
  function presented(_, {mediaTime}) {
    if (review) setTime(Math.min(review.duration_s, mediaTime));
    video.requestVideoFrameCallback(presented);
  }
  if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(presented);
  else video.ontimeupdate = () => { if (review) setTime(video.currentTime); };
  function camera() {
    current = $('view').value;
    viewer?.view(current);
    const time = Number(frames.value)/review.fps;
    video.src = review.assets[current];
    video.currentTime = time;
    setTime(time);
  }
  $('view').onchange = camera;
  frames.oninput = () => {
    video.pause();
    const time = Number(frames.value)/review.fps;
    video.currentTime = time + .0001;
    setTime(time);
  };
  function clear() {
    review = null;
    result.hidden = true;
    video.pause();
    video.removeAttribute('src');
    video.load();
    urls.forEach(URL.revokeObjectURL);
    urls = [];
    delete window.animationReview;
  }
  async function show(item, archive) {
    const assets = {};
    for (const [key, mime] of Object.entries({glb:'model/gltf-binary', side:'video/mp4', front:'video/mp4',
                                            poster:'image/png', geometry:'application/json'})) {
      const url = namedBytes(item.assets, key, mime);
      assets[key] = url;
      urls.push(url);
    }
    assets.archive = URL.createObjectURL(archive);
    urls.push(assets.archive);
    review = {...item, assets};
    result.hidden = false;
    $('model').href = assets.glb;
    $('poster').href = assets.poster;
    $('report').href = assets.geometry;
    $('archive').href = assets.archive;
    $('archive').download = 'farmers-carry-' + item.archive_sha256.slice(0, 16) + '.zip';
    $('checks').replaceChildren(...item.checks.map(text => {
      const node = document.createElement('li');
      node.textContent = text;
      return node;
    }));
    frames.max = Math.round(item.duration_s*item.fps)-1;
    frames.value = 0;
    $('view').value = 'side';
    try {
      viewer ??= preview($('canvas-box'), false);
      await viewer.modelFrom(await (await fetch(assets.glb)).arrayBuffer(), item.duration_s, item.travel_m);
      $('canvas-box').hidden = false;
    } catch {
      viewer = null;
      $('canvas-box').replaceChildren();
      $('canvas-box').hidden = true;
    }
    video.poster = assets.poster;
    camera();
    message.textContent = 'Package integrity PASS · Engineering ' + item.engineering + ' · Human review pending';
    window.animationReview = {snapshot:() => ({camera:current, videoTime:video.currentTime, pose:viewer?.pose(),
      archiveSha256:item.archive_sha256, engineering:item.engineering})};
  }
  async function action(work) {
    clear();
    document.querySelectorAll('form button').forEach(button => { button.disabled=true; });
    try {
      const [item, archive] = await work();
      await show(item, archive);
    } catch (error) {
      clear();
      message.textContent = 'NOT VERIFIED. ' + error.message;
    } finally {
      document.querySelectorAll('form button').forEach(button => { button.disabled=false; });
    }
  }
  async function openRun(run) {
    const item = await record(await fetch(route + '/' + run, {cache:'no-store'}));
    const bytes = await checkedBytes(item.download, item.archive_sha256);
    return [item, new Blob([bytes], {type:'application/zip'})];
  }
  $('receiver').onsubmit = event => {
    event.preventDefault();
    action(async () => {
      const zip = $('review-file').files[0];
      const hash = $('review-sha').value.toLowerCase();
      if (!zip) throw Error('Choose a review ZIP');
      message.textContent = 'Checking ZIP and its evidence';
      const item = await record(await fetch(route, {method:'POST', headers:{
        'Content-Type':'application/zip', ...(hash ? {'X-Review-SHA256':hash} : {})}, body:zip}));
      return [item, zip];
    });
  };
  $('builder').onsubmit = event => {
    event.preventDefault();
    action(async () => {
      const url = '/api/animation-builds';
      const job = await record(await fetch(url, {method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({variation:$('variation').value, duration_s:Number($('duration').value)})}));
      for (;;) {
        const progress = await record(await fetch(url + '/' + job.run, {cache:'no-store'}));
        message.textContent = progress.stage;
        if (progress.state === 'ready') {
          history.replaceState(null, '', '?run=' + job.run);
          return openRun(job.run);
        }
        if (progress.state === 'failed') throw Error(progress.stage);
        await new Promise(resolve => setTimeout(resolve, 900));
      }
    });
  };
  if (params.has('run')) {
    const run = params.get('run');
    action(() => {
      if (!runName.test(run) || run.length > 70) throw Error('Invalid review run');
      return openRun(run);
    });
  }
}

if (params.has('capture')) capture();
else author();
