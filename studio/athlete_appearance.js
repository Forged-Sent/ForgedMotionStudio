import {sha256} from './review/packet.js';

const parent = '../outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675/';
const athlete = '../outputs/realistic-athlete/v1/';
const variants = {
  original: {label: 'Muscle overlay', directory: parent, file: 'squat-technical.glb',
    hash: '1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf'},
  skin: {label: 'Athlete skin', directory: athlete, file: 'athlete.glb',
    hash: '41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99'},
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

async function fetchFile(url) {
  const response = await fetch(url, {cache: 'no-store'});
  if (!response.ok) throw Error(`Missing ${new URL(url, location.href).pathname.split('/').at(-1)} (HTTP ${response.status}).`);
  return response;
}

async function loadVariant(loader, name) {
  const {directory, file, hash} = variants[name];
  const bytes = await (await fetchFile(directory + file)).arrayBuffer();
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
  const gltf = await loader.parseAsync(bytes, directory);
  if (gltf.animations.length !== 1 || gltf.animations[0].duration !== 4) {
    throw Error('Expected one four-second animation for this benchmark.');
  }
  gltf.scene.traverse(node => {
    if (node.isSkinnedMesh) node.castShadow = node.receiveShadow = true;
  });
  return gltf;
}

export async function openAthleteAppearance(loader, initial, showModel) {
  const buttons = [...document.querySelectorAll('[data-appearance]')];
  const status = document.querySelector('#status');
  const files = document.querySelector('#appearance-files');
  const loaded = new Map();
  let current, choice = 0;
  async function select(name) {
    const request = ++choice;
    const asset = variants[name];
    if (!current) window.fms = {ready:false};
    status.textContent = `Loading ${asset.label.toLowerCase()}…`;
    if (!loaded.has(name)) loaded.set(name, loadVariant(loader, name));
    try {
      const gltf = await loaded.get(name);
      if (request !== choice) return;
      if (current !== name) showModel(gltf, name, asset.hash);
      current = name;
      for (const button of buttons) button.setAttribute('aria-pressed', String(name === button.dataset.appearance));
      files.querySelector('[download]').href = asset.directory + asset.file;
      files.querySelector('[data-provenance]').href = asset.directory + 'provenance.json';
      files.querySelector('[data-attribution]').href = asset.directory + 'ATTRIBUTION.md';
      files.hidden = false;
      status.textContent = `${asset.label} · 4.000 s Counterbalance`;
    } catch (error) {
      loaded.delete(name);
      if (request !== choice) return;
      status.textContent = `Could not load ${asset.label.toLowerCase()}. ${error.message}` +
        (current ? ` Still showing ${variants[current].label.toLowerCase()}.` : ' Try the other appearance.');
      if (!current) window.fms = {ready: false, error: error.message};
    }
  }
  for (const button of buttons) button.onclick = () => select(button.dataset.appearance);
  await select(initial === 'original' ? 'original' : 'skin');
}
