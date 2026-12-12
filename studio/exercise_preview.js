// The recording owns the presentation clock. Reuse one renderer across packages.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {lightAthleteScene, releaseModel} from './athlete_appearance.js';

export function createPreview(host) {
  const renderer = new THREE.WebGLRenderer({antialias:true});
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(35, 1, .006, 30);
  const controls = new OrbitControls(camera, renderer.domElement);
  lightAthleteScene(THREE, renderer, scene);
  host.append(renderer.domElement);
  const draw = () => renderer.render(scene, camera);
  controls.addEventListener('change', draw);
  let model, mixer, action, center, depth;
  const resize = () => {
    if (!host.clientWidth || !host.clientHeight) return;
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    draw();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  function reset() {
    controls.target.set(0, .85, center);
    camera.position.set(2.8, 1.15, center + 2.1);
    controls.update();
    draw();
  }
  function clear() {
    if (!model) return;
    mixer?.stopAllAction();
    mixer?.uncacheRoot(model);
    scene.remove(model);
    releaseModel(model);
    depth?.dispose();
    model = mixer = action = depth = null;
    draw();
  }
  function seek(seconds) {
    action.reset().play();
    mixer.setTime(seconds);
    draw();
  }
  async function load(bytes, review) {
    clear();
    const asset = await new GLTFLoader().parseAsync(bytes, '');
    model = asset.scene;
    try {
      if (asset.animations.length !== 1 || Math.abs(asset.animations[0].duration - review.parameters.duration_s) > 1e-5)
        throw Error('The GLB clock differs from the package.');
      center = review.travel_m / 2;
      // Keep the carry's extra shadow programs off the renderer-wide depth
      // material so releasing the two implements also releases their shaders.
      depth = new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
      model.traverse(node => {
        if (node.isMesh) {
          node.customDepthMaterial = depth;
          node.castShadow = node.receiveShadow = true;
        }
        if (node.isSkinnedMesh) node.frustumCulled = false;
      });
      mixer = new THREE.AnimationMixer(model);
      action = mixer.clipAction(asset.animations[0]).setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
      scene.add(model);
      reset();
      seek(0);
      resize();
    } catch (error) {
      clear();
      throw error;
    }
  }
  function pose() {
    if (!model) return null;
    const joints = {};
    model.traverse(node => {
      const name = node.userData.name || node.name;
      if (node.isBone || name.startsWith('Dumbbell')) joints[name] = node.getWorldPosition(new THREE.Vector3()).toArray();
    });
    return {time:action.time, joints};
  }
  return {clear, reset, seek, load, pose, dispose() {
    clear();
    observer.disconnect();
    controls.dispose();
    releaseModel(scene);
    renderer.dispose();
    renderer.domElement.remove();
  }};
}
