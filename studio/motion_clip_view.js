// Isolated technical readback. This page has no authoring or catalog actions.
import * as THREE from 'three';
import {lightAthleteScene, parseAthleteModel, releaseModel, releaseRenderer} from './athlete_appearance.js';
import {sha256} from './review/packet.js';

const $ = selector => document.querySelector(selector);
const params = new URLSearchParams(location.search);
const run = params.get('run'), variation = params.get('variation');
const id = /^[a-z0-9][a-z0-9_-]*$/;
const folder = '../outputs/motion-clips/' + run + '/' + variation + '/';

async function checked(name, digest) {
  if (!/^[a-f0-9]{64}$/.test(digest)) throw Error('Missing SHA-256');
  const reply = await fetch(folder + name, {cache:'no-store'});
  if (!reply.ok) throw Error('Missing ' + name);
  const bytes = await reply.arrayBuffer();
  if (await sha256(bytes) !== digest) throw Error('Changed ' + name);
  return bytes;
}

async function open() {
  if (!id.test(run ?? '') || !id.test(variation ?? '')) throw Error('Invalid diagnostic path');
  const bytes = await checked('diagnostic.glb', params.get('sha256'));
  const asset = await parseAthleteModel(bytes);
  const diagnostic = asset.parser.json.asset.extras?.diagnostic;
  const [clip] = asset.animations;
  if (asset.animations.length !== 1 || clip.name !== variation || !(clip.duration > 0) ||
      diagnostic?.variation !== variation || diagnostic.public_ready !== false ||
      !/^[a-f0-9]{64}$/.test(diagnostic.motion_sha256)) throw Error('Unexpected diagnostic clip');
  const scene = new THREE.Scene();
  const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:params.has('capture')});
  lightAthleteScene(THREE, renderer, scene);
  const grid = new THREE.GridHelper(10, 40, 0x747d7a, 0x999f9b);
  grid.position.y = .00005;
  scene.add(grid, asset.scene);
  const meshes = [];
  asset.scene.traverse(node => { if (node.isMesh) meshes.push(node); });
  const [body] = meshes;
  if (meshes.length !== 1 || !body.isSkinnedMesh || body.skeleton.bones.length !== 163) {
    throw Error('Expected a single MPFB skin');
  }
  body.castShadow = body.receiveShadow = true;
  body.frustumCulled = false;
  const joints = new Map(body.skeleton.bones.map(node => [node.userData.name || node.name, node]));
  const mixer = new THREE.AnimationMixer(asset.scene);
  const action = mixer.clipAction(clip).setLoop(THREE.LoopOnce, 1);
  action.clampWhenFinished = true;
  function pose(t) {
    if (!Number.isFinite(t) || t < 0 || t > clip.duration + 1e-6) throw Error('Invalid pose time');
    action.reset().play();
    mixer.setTime(Math.min(t, clip.duration));
    asset.scene.updateMatrixWorld(true);
    body.skeleton.update();
    if (Math.abs(action.time - t) > 1e-6) throw Error('Animation clock drift');
  }

  // Fit a single fixed camera to the swept body, including overhead travel.
  const bounds = new THREE.Box3();
  for (let i = 0; i <= 16; i++) {
    pose(clip.duration * i / 16);
    bounds.expandByObject(body, true);
  }
  const extent = bounds.getSize(new THREE.Vector3());
  const span = Math.max(extent.x, extent.y, extent.z) * 1.16;
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, .01, 16);
  const primary = extent.z > extent.y ? 'side' : 'front';
  function draw(t, view) {
    pose(t);
    const target = bounds.getCenter(new THREE.Vector3());
    const detail = view === 'left' || view === 'right';
    let eye = view === 'front' ? [0, .10, 1] : [1, .10, 0];
    if (detail) {
      const side = view === 'left' ? '.L' : '.R';
      joints.get('wrist' + side).getWorldPosition(target);
      target.lerp(joints.get('finger3-1' + side).getWorldPosition(new THREE.Vector3()), .60);
      eye = [side === '.L' ? 1 : -1, .32, .46];
    } else if (view !== 'front' && view !== 'side') throw Error('Unknown view');
    camera.zoom = 2 / (detail ? .35 : span);
    camera.position.copy(target).add(new THREE.Vector3(...eye).normalize().multiplyScalar(detail ? .45 : 3.5));
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    const gl = renderer.getContext();
    if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR || renderer.info.render.calls < 3) {
      throw Error('Incomplete WebGL frame');
    }
  }

  async function parity(sample) {
    if (!/^[a-z0-9_-]+\.f32$/.test(sample.surface)) throw Error('Invalid surface path');
    const expected = new Float32Array(await checked(sample.surface, sample.sha256));
    if (sample.vertices !== body.geometry.attributes.position.count || expected.length !== 3 * sample.vertices ||
        Object.keys(sample.joints).length !== 163 || joints.size !== 163) throw Error('Incomplete skin or joints');
    draw(sample.time, primary);
    const point = new THREE.Vector3();
    let skin_m = 0, joint_m = 0;
    for (let i = 0; i < sample.vertices; ++i) {
      body.getVertexPosition(i, point).applyMatrix4(body.matrixWorld);
      skin_m = Math.max(skin_m, Math.hypot(point.x - expected[3*i], point.y - expected[3*i+1], point.z - expected[3*i+2]));
    }
    for (const [name, node] of joints) {
      const xyz = sample.joints[name];
      if (xyz?.length !== 3 || !xyz.every(Number.isFinite)) throw Error('Invalid expected joint ' + name);
      node.getWorldPosition(point);
      joint_m = Math.max(joint_m, point.distanceTo(new THREE.Vector3(...xyz)));
    }
    return {time:action.time, pixels:renderer.domElement.width, vertices:sample.vertices, joints:joints.size, skin_m, joint_m};
  }

  $('main').append(renderer.domElement);
  $('#status').textContent = variation;
  const slider = $('input'), view = $('select'), button = $('button');
  slider.max = String(clip.duration);
  view.value = params.get('view') ?? primary;
  function seek(time) {
    draw(time, view.value);
    slider.value = String(time);
    $('output').value = time.toFixed(3) + ' s';
  }
  function resize() {
    renderer.setSize($('main').clientWidth, $('main').clientWidth, false);
    seek(slider.valueAsNumber);
  }
  if (params.get('width') === '320') document.body.style.maxWidth = '320px';
  resize();
  seek(Number(params.get('time') ?? 0));
  let request;
  function pause() {
    cancelAnimationFrame(request);
    request = null;
    button.textContent = 'Play';
  }
  button.onclick = () => {
    if (request) return pause();
    const start = performance.now() - 1000 * (slider.valueAsNumber >= clip.duration ? 0 : slider.valueAsNumber);
    button.textContent = 'Pause';
    function tick(now) {
      const time = Math.min(clip.duration, Math.max(0, (now - start) / 1000));
      seek(time);
      if (time >= clip.duration) pause();
      else request = requestAnimationFrame(tick);
    }
    request = requestAnimationFrame(tick);
  };
  slider.oninput = () => { pause(); seek(slider.valueAsNumber); };
  view.onchange = () => seek(slider.valueAsNumber);
  addEventListener('resize', resize);
  $('footer').hidden = false;
  if (params.has('capture')) window.motionClip = {
    duration:clip.duration, primary, motion_sha256:diagnostic.motion_sha256, revision:THREE.REVISION,
    parity, frame(t, name) { draw(t, name); return renderer.domElement.toDataURL('image/png'); },
  };
  addEventListener('pagehide', () => {
    pause();
    removeEventListener('resize', resize);
    mixer.stopAllAction();
    mixer.uncacheRoot(asset.scene);
    releaseModel(scene);
    releaseRenderer(renderer);
  }, {once:true});
}

open().catch(error => {
  $('#status').textContent = 'Unavailable · ' + error.message;
  $('main').replaceChildren();
  window.motionClipError = error.message;
});
