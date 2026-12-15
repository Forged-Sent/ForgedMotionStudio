import {LoadingManager, MeshStandardMaterial} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {sha256} from './review/packet.js';
import {evidenceReader} from './hand_review_evidence.mjs';

const parent = '../outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675/';
const athlete = '../outputs/realistic-athlete/v1/';
const relaxedPath = 'outputs/realistic-athlete/wrist-relaxed-cycle006/';
const supportedPath = 'outputs/realistic-athlete/wrist-distal-cycle011/';
const variants = {
  original: {label: 'Muscle overlay', directory: parent, file: 'squat-technical.glb',
    hash: '1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf'},
  skin: {label: 'Athlete skin', directory: athlete, file: 'athlete.glb',
    hash: '41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99'},
  relaxed: {label: 'Relaxed hands', directory: '../' + relaxedPath, file: 'relaxed.glb',
    hash: '2557b8c531969d8155e1ab33469a8bf738bfc38580c18b81afc806b9c72792c9',
    review: {path: relaxedPath, receipt: 'f409f5be8fdd35f20075bdd40bc08335818c4e0d98f0fa1ba04ee8f71942ccbe',
      fields: {schema: 'fms-athlete-relaxed-review/1', engineering: 'PASS'}, status: 'Sampled geometry PASS'}},
  supported: {label: 'Wrist support', directory: '../' + supportedPath, file: 'wrist-supported.glb',
    hash: '60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c',
    review: {path: supportedPath, receipt: '08517f32aeb79c82412551df9e288bf2b1b30f018035e35083f29b2ccb40fdc9',
      fields: {schema: 'fms-athlete-wrist-support-review/1', engineering: 'PARTIAL', wrist_geometry: 'PASS'},
      status: 'Engineering PARTIAL · Sampled wrist geometry PASS'}},
};

export function lightAthleteScene(THREE, renderer, scene) {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  scene.background = new THREE.Color(0xcdcfcd);
  scene.fog = new THREE.Fog(0xcdcfcd, 4, 12);
  scene.add(new THREE.HemisphereLight(0xf5f8ff, 0xb5a89e, 1.55));

  const key = new THREE.DirectionalLight(0xfff1e4, 2.35);
  key.position.set(-2.8, 4.5, 3);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, {left: -1.75, right: 1.75, top: 1.75, bottom: -1.75, near: .1, far: 10});
  key.shadow.bias = -.00025;
  key.shadow.normalBias = .018;
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xe5edff, 1);
  rim.position.set(2.5, 2, -2.2);
  scene.add(rim);

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30),
    new THREE.MeshStandardMaterial({color: 0xb3b5b2, roughness: .95}));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);
}

// The MP4 clock and CPU pose keep advancing during an interruption. Three
// restores the renderer first. Redraw even a paused pose before showing it.
export function watchPreviewContext(renderer, render, changed) {
  const canvas = renderer.domElement;
  let available = !renderer.getContext().isContextLost();
  function lost(event) {
    event.preventDefault();
    available = false;
    changed();
  }
  function restored() {
    try {
      render();
      available = !renderer.getContext().isContextLost();
    } catch (error) {
      available = false;
      console.warn('Could not redraw the 3D preview', error);
    }
    changed();
  }
  canvas.addEventListener('webglcontextlost', lost);
  canvas.addEventListener('webglcontextrestored', restored);
  return {
    draw() { if (available) render(); },
    available:() => available,
    dispose() {
      available = false;
      canvas.removeEventListener('webglcontextlost', lost);
      canvas.removeEventListener('webglcontextrestored', restored);
    },
  };
}

// Only for a permanently closed page. Disposing a scene or replacing a ZIP
// must leave the shared context alive. Three r170 keeps renderer-owned
// fallback textures and a shadow program until the context itself goes away.
export function releaseRenderer(renderer) {
  renderer.dispose();
  if (!renderer.getContext().isContextLost()) renderer.forceContextLoss();
}

async function fetchFile(url) {
  const response = await fetch(url, {cache: 'no-store'});
  if (!response.ok) throw Error(`Missing ${new URL(url, location.href).pathname.split('/').at(-1)} (HTTP ${response.status}).`);
  return response;
}

async function readMeasuredAsset({review, file, hash}) {
  const reader = evidenceReader(new URL('../', import.meta.url).href);
  const {value: record} = await reader.json(review.path + 'review.json', review.receipt);
  const modelPath = review.path + file;
  if (record.variation !== 'air-squat' || record.duration_s !== 4 || record.model?.path !== modelPath ||
      record.model.sha256 !== hash || record.human_review !== 'pending' || record.public_ready !== false ||
      Object.entries(review.fields).some(([key, value]) => record[key] !== value)) {
    throw Error('Athlete review does not match the displayed model.');
  }
  await Promise.all(record.references.map(({path, sha256}) => reader.read(path, sha256)));
  return (await reader.read(modelPath, hash)).bytes;
}

// Only dispose owned scenes. A skeleton, material or bitmap may be shared
// between several meshes of one parsed GLB.
export function releaseModel(root, {keepImages = false} = {}) {
  const resources = new Set(), materials = new Set();
  root.traverse(node => {
    if (node.geometry) resources.add(node.geometry);
    if (node.skeleton) resources.add(node.skeleton);
    if (node.shadow) resources.add(node.shadow);
    for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
      if (material) materials.add(material);
    }
  });
  for (const resource of resources) resource.dispose();
  releaseMaterials(materials, keepImages);
}

function releaseMaterials(materials, keepImages) {
  const textures = new Set(), images = new Set();
  for (const material of materials) {
    for (const value of Object.values(material)) {
      if (!value?.isTexture) continue;
      textures.add(value);
      if (value.source?.data?.close) images.add(value.source.data);
    }
    material.dispose();
  }
  for (const texture of textures) texture.dispose();
  if (!keepImages) for (const image of images) image.close();
}

// athlete_material.py preserved the original Counterbalance COLOR_0 when
// adding the skin maps. Use that exact paint on a fresh Graphite scene,
// retaining the corrected wrist weights, eye inserts and animation.
export async function showMuscleOverlay(scene) {
  const meshes = [];
  scene.traverse(node => { if (node.isMesh) meshes.push(node); });
  const body = meshes.find(node => node.material.name === 'MPFB graphite v1');
  const heat = body?.geometry.attributes._muscle_heat;
  if (meshes.length !== 2 || !meshes.some(node => node.material.name === 'Graphite eyes') ||
      !body?.isSkinnedMesh || !heat?.isBufferAttribute || heat.itemSize !== 3 ||
      heat.count !== 70325 || heat.count !== body.geometry.attributes.position.count ||
      !(heat.array instanceof Float32Array) || heat.normalized ||
      await sha256(heat.array) !== 'e54812d4223057473fb46130dd323604221b5bd8b088cd81992d7a8b9450a643')
    throw Error('Missing or changed muscle overlay.');
  body.geometry.setAttribute('color',heat);
  body.geometry.deleteAttribute('_muscle_heat');
  const skin = body.material;
  body.material = new MeshStandardMaterial({
    name:'Muscle overlay', vertexColors:true, side:skin.side, metalness:0, roughness:.55
  });
  // The eye insert uses vertex colors only. No other mesh owns these maps.
  releaseMaterials([skin]);
}

// The pinned GLBs embed their images. Three r170 can resolve a model with a
// missing texture and only revokes the image URL on *successful* decode.
// Keep errors local to this parse, including when two selections overlap.
export async function parseAthleteModel(bytes, signal) {
  signal?.throwIfAborted();
  const manager = new LoadingManager();
  let failed = false;
  manager.onError = url => {
    failed = true;
    if (url.startsWith('blob:')) URL.revokeObjectURL(url);
  };
  const asset = await new GLTFLoader(manager).parseAsync(bytes, '');
  // URL allocation itself can fail before the image loader is notified.
  // The muscle overlay and timed squat have no skin maps.
  asset.scene.traverse(node => {
    if (['MPFB athlete skin v1', 'MPFB graphite v1'].includes(node.material?.name) &&
        (!node.material.map?.image || !node.material.roughnessMap?.image)) failed = true;
    if (node.material?.name === 'Training tee' && !node.material.map?.image) failed = true;
    if (node.material?.name === 'Gym shorts' && node.geometry.attributes.uv &&
        !node.material.map?.image) failed = true;
  });
  // The browser may finish decoding embedded images after the review page
  // has closed. Discard them before a retired player can acquire a scene.
  if (failed || signal?.aborted) {
    releaseModel(asset.scene);
    signal?.throwIfAborted();
    throw Error('Could not decode the athlete skin textures.');
  }
  return asset;
}

async function verifiedBytes(name) {
  const asset = variants[name];
  const {directory, file, hash, review} = asset;
  const bytes = review ? await readMeasuredAsset(asset) : await (await fetchFile(directory + file)).arrayBuffer();
  if (await sha256(bytes) !== hash) throw Error(`${file} does not match this benchmark's SHA-256.`);
  if (name === 'skin') {
    const provenance = await (await fetchFile(directory + 'provenance.json')).json();
    if (provenance.schema !== 'fms-athlete-presentation/1' || provenance.variation !== 'air-squat' ||
        new URL('../' + provenance.source, location.href).href !== new URL(parent + variants.original.file, location.href).href ||
        provenance.source_sha256 !== variants.original.hash || provenance.model_sha256 !== hash ||
        provenance.recipe?.arm_path !== 'counterbalance' || provenance.recipe.duration_s !== 4 ||
        provenance.appearance !== 'pending' || provenance.movement !== 'pending' ||
        provenance.human_review !== 'pending' || provenance.public_ready !== false) {
      throw Error('Athlete provenance does not match the four-second Counterbalance benchmark.');
    }
  }
  return bytes;
}

export async function openAthleteAppearance(initial, showModel) {
  for (const [name, asset] of Object.entries(variants)) {
    if (!asset.review) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.appearance = name;
    button.textContent = asset.label;
    button.setAttribute('aria-pressed', 'false');
    document.querySelector('#appearance-tools').append(button);
  }
  const buttons = [...document.querySelectorAll('[data-appearance]')];
  const status = document.querySelector('#status');
  const files = document.querySelector('#appearance-files');
  const provenance = files.querySelector('[data-provenance]');
  const download = files.querySelector('[download]');
  const gallery = document.createElement('span');
  const stills = document.createElement('a');
  stills.textContent = 'Matched stills and loops';
  gallery.append(' · ', stills);
  gallery.hidden = true;
  files.append(gallery);
  document.querySelector('#appearance-notes > p').textContent =
    'Each view uses the same four-second synthetic Counterbalance rep. Skin color and roughness use the bundled MPFB region masks.';
  let current, downloadUrl, choice = 0;
  window.addEventListener('pagehide', event => {
    if (event.persisted) return;
    choice++;
    for (const button of buttons) button.onclick = null;
    if (downloadUrl) URL.revokeObjectURL(downloadUrl);
    download.removeAttribute('href');
    files.hidden = true;
  });
  async function select(name) {
    const request = ++choice;
    const asset = variants[name];
    if (!current) window.fms = {ready:false};
    status.textContent = `Loading ${asset.label.toLowerCase()}…`;
    const review = asset.review;
    let pending, pendingUrl;
    try {
      const bytes = await verifiedBytes(name);
      if (request !== choice) return;
      if (current !== name) {
        pending = await parseAthleteModel(bytes);
        if (request !== choice) return;
        if (pending.animations.length !== 1 || pending.animations[0].duration !== 4) {
          throw Error('Expected one four-second animation for this benchmark.');
        }
        pending.scene.traverse(node => {
          if (node.isSkinnedMesh) node.castShadow = node.receiveShadow = true;
        });
      }
      // Stage the download before replacing the player. A failed allocation
      // or first draw must leave the previous model and its links together.
      pendingUrl = URL.createObjectURL(new Blob([bytes], {type:'model/gltf-binary'}));
      if (pending) {
        showModel(pending, name, asset.hash);
        pending = null; // The playback owner now holds the only live scene.
      }
      current = name;
      for (const button of buttons) button.setAttribute('aria-pressed', String(name === button.dataset.appearance));
      if (downloadUrl) URL.revokeObjectURL(downloadUrl);
      downloadUrl = pendingUrl;
      pendingUrl = null;
      download.href = downloadUrl;
      download.download = asset.file;
      provenance.href = asset.directory + (review ? 'review.json' : 'provenance.json');
      provenance.textContent = review ? 'Review evidence' : 'Provenance';
      files.querySelector('[data-attribution]').href = asset.directory + 'ATTRIBUTION.md';
      if (review) stills.href = asset.directory + 'review.html';
      gallery.hidden = !review;
      files.hidden = false;
      status.textContent = review ? `${asset.label} · ${review.status} · Human review pending`
        : `${asset.label} · 4.000 s Counterbalance`;
    } catch (error) {
      if (request !== choice) return;
      if (current === name) {
        files.hidden = true;
        download.removeAttribute('href');
        if (downloadUrl) URL.revokeObjectURL(downloadUrl);
        downloadUrl = null;
      }
      const unavailable = `${asset.label} · NOT VERIFIED.`;
      status.textContent = `${unavailable} ${error.message}` +
        (current ? ` Still showing ${variants[current].label.toLowerCase()}.` : ' Choose another appearance.');
      if (!current) window.fms = {ready: false, error: error.message};
    } finally {
      if (pendingUrl) URL.revokeObjectURL(pendingUrl);
      if (pending) releaseModel(pending.scene);
    }
  }
  for (const button of buttons) button.onclick = () => select(button.dataset.appearance);
  await select(Object.hasOwn(variants, initial) ? initial : 'skin');
}
