// Isolated technical readback. This page has no authoring or catalog actions.
import * as THREE from 'three';
import {lightAthleteScene, parseAthleteModel, releaseModel, releaseRenderer} from './athlete_appearance.js';
import {sha256} from './review/packet.js';

const $ = selector => document.querySelector(selector);
const params = new URLSearchParams(location.search);
const run = params.get('run'), variation = params.get('variation');
const id = /^[a-z0-9][a-z0-9_-]*$/;
const folder = '../outputs/motion-clips/' + run + '/' + variation + '/';

async function checked(name, digest, base = folder, allowMissing = false) {
  if (!/^[a-f0-9]{64}$/.test(digest)) throw Error('Missing SHA-256');
  const reply = await fetch(base + name, {cache:'no-store'});
  if (allowMissing && reply.status === 404) return null;
  if (!reply.ok) throw Error('Missing ' + name);
  const bytes = await reply.arrayBuffer();
  if (await sha256(bytes) !== digest) throw Error('Changed ' + name);
  return bytes;
}

async function sourceReceipt(diagnostic, optional) {
  // Older standalone GLBs can play without a sidecar. Never offer
  // phase or source controls on a missing file or ignore a bad digest.
  const bytes = await checked('source.json', diagnostic.source_receipt_sha256, folder, optional);
  if (!bytes) return null;
  const receipt = JSON.parse(new TextDecoder().decode(bytes));
  const path = receipt.source.path;
  if (receipt.schema !== 'fms-source-clip/2' || receipt.profile.variation_id !== variation ||
      receipt.profile.movement_approved !== false || receipt.profile.public_ready !== false ||
      receipt.profile.clip !== diagnostic.source_clip || receipt.source.sha256 !== diagnostic.source_sha256 ||
      receipt.normalized.sha256 !== diagnostic.motion_sha256 || receipt.notice.sha256 !== diagnostic.notice_sha256 ||
      !/^motions\/cc0\/mesh2motion\/human-(addon|base)-animations\.glb$/.test(path)) {
    throw Error('Unexpected source receipt');
  }
  return receipt;
}

async function sourceAsset(diagnostic, receipt) {
  await checked('motions/cc0/mesh2motion/LICENSE-CC0.md', diagnostic.notice_sha256, '../');
  const asset = await parseAthleteModel(await checked(receipt.source.path, diagnostic.source_sha256, '../'));
  const clip = asset.animations[receipt.index];
  if (clip?.name !== diagnostic.source_clip || asset.animations.filter(a => a.name === clip.name).length !== 1) {
    releaseModel(asset.scene);
    throw Error('Missing or ambiguous source clip');
  }
  return {asset, clip};
}

async function open() {
  if (!id.test(run ?? '') || !id.test(variation ?? '')) throw Error('Invalid diagnostic path');
  const playback = params.get('playback') === '1';
  const bytes = await checked(playback ? 'playback.glb' : 'diagnostic.glb', params.get('sha256'));
  let asset = await parseAthleteModel(bytes);
  const diagnostic = asset.parser.json.asset.extras?.[playback ? 'playback' : 'diagnostic'];
  let [clip] = asset.animations;
  if (asset.animations.length !== 1 || clip.name !== (playback ? diagnostic?.source_clip : variation) ||
      !(clip.duration > 0) ||
      diagnostic?.variation !== variation || diagnostic.public_ready !== false ||
      !/^[a-f0-9]{64}$/.test(diagnostic.motion_sha256)) throw Error('Unexpected diagnostic clip');
  const source = params.get('source') === '1';
  const rolling = !playback && diagnostic.constraint === 'rolling-sole' && diagnostic.source_receipt_sha256;
  const receipt = !playback && (source || rolling) ? await sourceReceipt(diagnostic, !source) : null;
  if (playback) {
    if (source || diagnostic.schema !== 'fms-source-playback/1' || diagnostic.movement_approved !== false ||
        diagnostic.eligible_for_assessment !== false || diagnostic.engineering !== 'BLOCKED' ||
        !/^[a-f0-9]{64}$/.test(diagnostic.source_sha256)) throw Error('Unexpected playback derivative');
    await checked('motions/cc0/mesh2motion/LICENSE-CC0.md', diagnostic.notice_sha256, '../');
  } else if (source) {
    releaseModel(asset.scene);
    ({asset, clip} = await sourceAsset(diagnostic, receipt));
  }
  const mannequin = source || playback;
  const scene = new THREE.Scene();
  const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:params.has('capture')});
  lightAthleteScene(THREE, renderer, scene);
  const grid = new THREE.GridHelper(10, 40, 0x747d7a, 0x999f9b);
  grid.position.y = .00005;
  scene.add(grid, asset.scene);
  const meshes = [];
  asset.scene.traverse(node => { if (node.isMesh) meshes.push(node); });
  const [body] = meshes;
  if (meshes.length !== 1 || !body.isSkinnedMesh || body.skeleton.bones.length !== (mannequin ? 66 : 163)) {
    throw Error('Unexpected skin or skeleton');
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
    const detail = ['left','right','left-foot','right-foot'].includes(view);
    const foot = view.endsWith('-foot');
    let eye = view === 'front' ? [0, .10, 1] : [1, .10, 0];
    if (detail) {
      const left = view.startsWith('left');
      const side = mannequin ? (left ? '_l' : '_r') : (left ? '.L' : '.R');
      const [a,b] = foot ? ['foot', mannequin ? 'ball' : 'toe3-1'] :
        (mannequin ? ['hand','middle_01'] : ['wrist','finger3-1']);
      joints.get(a + side).getWorldPosition(target);
      target.lerp(joints.get(b + side).getWorldPosition(new THREE.Vector3()), .60);
      eye = [left ? 1 : -1, foot ? .13 : .32, foot ? .26 : .46];
    } else if (view === 'rear') eye = [0, .10, -1];
    else if (view !== 'front' && view !== 'side') throw Error('Unknown view');
    camera.zoom = 2 / (foot ? .4 : detail ? .35 : span);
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
    if (playback) throw Error('Playback derivatives are excluded from source and MPFB assessments');
    if (!/^(source-)?(quarter|sample)-[0-9]+(-surface)?\.f32$/.test(sample.surface)) throw Error('Invalid surface path');
    const expected = new Float32Array(await checked(sample.surface, sample.sha256));
    if (sample.vertices !== body.geometry.attributes.position.count || expected.length !== 3 * sample.vertices ||
        Object.keys(sample.joints).length !== joints.size || joints.size !== (source ? 66 : 163)) {
      throw Error('Incomplete skin or joints');
    }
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
  $('#status').textContent = variation + (playback ? ' · Blender playback copy' : source ? ' · source' : ' · MPFB');
  const slider = $('input'), view = $('select'), button = $('#play'), speed = $('#speed');
  const stops = new Map();
  speed.value = params.get('speed') ?? '1';
  if (!speed.value) throw Error('Invalid playback speed');
  const compare = $('#compare');
  compare.hidden = playback || !diagnostic.source_receipt_sha256 || (rolling && !receipt);
  compare.textContent = source ? 'Show MPFB' : 'Show source';
  function link() {
    const alternate = new URL(location.href);
    alternate.searchParams.set('view', view.value);
    alternate.searchParams.set('time', slider.value);
    alternate.searchParams.set('speed', speed.value);
    alternate.searchParams.set('source', source ? '0' : '1');
    compare.href = alternate;
  }
  slider.max = String(clip.duration);
  view.value = params.get('view') ?? primary;
  function seek(time) {
    draw(time, view.value);
    slider.value = String(time);
    $('output').value = time.toFixed(3) + ' s';
    for (const [t, control] of stops) control.setAttribute('aria-pressed', String(Math.abs(t-time) < 1e-9));
    link();
  }

  // Use the same source samples as the checked stills. A landing may
  // occur between video frames or after the last recorded pose.
  if (rolling && receipt) {
    const {samples, evidence, profile} = receipt;
    const panel = $('#landings');
    if (profile.contact !== 'stance-flight' || evidence.floor_band_m !== .001 ||
        !Array.isArray(samples) || samples.length < 3 || samples[0].time_s !== 0 ||
        Math.abs(samples.at(-1).time_s - clip.duration) > 1e-6) throw Error('Missing source phase evidence');
    function stop(name, time) {
      const control = document.createElement('button');
      control.type = 'button';
      control.textContent = name;
      control.onclick = () => { pause(); seek(time); };
      panel.append(control);
      stops.set(time, control);
    }
    const note = document.createElement('span');
    note.textContent = evidence.loop_pass ? 'Source phases · Plays once' :
      'Source phases · Plays once because the source endpoints differ';
    panel.append(note);
    stop('Start', 0);
    let flights = 0;
    for (const [i, row] of samples.entries()) {
      const gaps = ['sole.L','sole.R'].map(k => row.gaps_m[k]);
      if (!gaps.every(Number.isFinite) || row.flight !== gaps.every(v => v > evidence.floor_band_m) ||
          row.time_s !== i/384) throw Error('Inconsistent source phase');
      if (i && samples[i-1].flight !== row.flight) {
        if (row.flight) stop('Takeoff ' + (++flights), samples[i-1].time_s);
        else stop('Landing ' + flights, row.time_s);
      }
    }
    if (samples[0].flight || samples.at(-1).flight || flights !== 2) throw Error('Unexpected flight sequence');
    stop('End', clip.duration);
    panel.hidden = false;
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
  speed.onchange = () => { pause(); link(); };
  button.onclick = () => {
    if (request) return pause();
    const rate = Number(speed.value);
    const start = performance.now() - 1000 * (slider.valueAsNumber >= clip.duration ? 0 : slider.valueAsNumber) / rate;
    button.textContent = 'Pause';
    function tick(now) {
      const time = Math.min(clip.duration, Math.max(0, (now - start) * rate / 1000));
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
    source, playback, clip:clip.name, source_sha256:diagnostic.source_sha256,
    // Offline dense readback uses the same action and world space as draw().
    // Keep the rendered, double-precision parity checks above independent.
    vertices:body.geometry.attributes.position.count, joints:[...joints.keys()].sort(),
    coordinates(t) {
      pose(t);
      const n = body.geometry.attributes.position.count;
      const xyz = new Float32Array(3 * (n + joints.size));
      const point = new THREE.Vector3();
      for (let i = 0; i < n; ++i) {
        body.getVertexPosition(i, point).applyMatrix4(body.matrixWorld).toArray(xyz, 3*i);
      }
      this.joints.forEach((name, i) => joints.get(name).getWorldPosition(point).toArray(xyz, 3*(n+i)));
      return {time:action.time, xyz};
    },
    parity, frame(t, name) {
      // A capture can follow a different pose, camera or viewport. Draw
      // once at the requested state before reading back its repeated pose.
      draw(t, name);
      draw(t, name);
      return renderer.domElement.toDataURL('image/png');
    },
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
