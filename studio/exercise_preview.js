// The recording owns the presentation clock. Reuse one renderer across packages.
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {lightAthleteScene, parseAthleteModel, releaseModel, releaseRenderer, watchPreviewContext} from './athlete_appearance.js';

export function createPreview(host, onAvailability, {neutral = false} = {}) {
  const renderer = new THREE.WebGLRenderer({antialias:true});
  const scene = new THREE.Scene();
  // Preserve sub-millimetre depth separation at the sleeves in the
  // athlete comparison. Package previews retain their original near plane.
  const camera = new THREE.PerspectiveCamera(35, 1, neutral ? .05 : .006, 30);
  const controls = new OrbitControls(camera, renderer.domElement);
  lightAthleteScene(THREE, renderer, scene);
  if (neutral) {
    scene.traverse(light => {
      if (light.isLight) light.color.set(0xffffff);
      if (light.isHemisphereLight) light.groundColor.set(0xb0b0b0);
    });
    scene.background.set(0xd1d3d5);
  }
  host.append(renderer.domElement);
  const context = watchPreviewContext(renderer, () => renderer.render(scene, camera), onAvailability);
  const {draw, available} = context;
  let model, mixer, action, center, depth;
  // MPFB faces +Z. Aim from the outside at the base of the middle
  // finger, between the wrist and fingertips, on the exported skeleton.
  const hands = new Map();
  const anchor = new THREE.Vector3(), delta = new THREE.Vector3();
  const lateral = new THREE.Vector3(1, 0, 0), up = new THREE.Vector3();
  const localEye = new THREE.Vector3(), localTarget = new THREE.Vector3();
  let spine, neck, pitch, focus;
  const followingPrint = () => focus === 'chest' || focus === 'back-print';
  function framePrint() {
    // Absolute torso-relative offsets make a scrub and a played frame
    // identical, independent of the number or order of preceding seeks.
    spine.getWorldPosition(anchor);
    neck.getWorldPosition(up).sub(anchor);
    pitch = Math.atan2(up.z, up.y);
    camera.position.copy(localEye).applyAxisAngle(lateral, pitch).add(anchor);
    controls.target.copy(localTarget).applyAxisAngle(lateral, pitch).add(anchor);
    camera.lookAt(controls.target);
  }
  controls.addEventListener('change', () => {
    if (followingPrint()) {
      localEye.copy(camera.position).sub(anchor).applyAxisAngle(lateral, -pitch);
      localTarget.copy(controls.target).sub(anchor).applyAxisAngle(lateral, -pitch);
    }
    draw();
  });
  const resize = () => {
    if (!host.clientWidth || !host.clientHeight) return;
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    draw();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  function view(name = 'body') {
    if (['front','rear','three','side'].includes(name)) {
      const angle = {front:0, rear:Math.PI, side:Math.PI/2, three:Math.PI/4}[name];
      controls.target.set(0, .87, center + .06);
      camera.position.set(3.15 * Math.sin(angle), 1, center + .06 + 3.15 * Math.cos(angle));
    } else if (name === 'chest' || name === 'back-print') {
      // Track the actual Counterbalance torso so the full rear print stays
      // visible when the athlete leans forward. Units are metres.
      const front = name === 'chest';
      localTarget.set(front ? .065 : 0, front ? .045 : -.036, 0);
      localEye.copy(localTarget);
      localEye.z = front ? .78 : -1.04;
    } else if (name === 'body') {
      controls.target.set(0, .85, center);
      camera.position.set(2.8, 1.15, center + 2.1);
    } else {
      hands.get(name).getWorldPosition(anchor);
      controls.target.copy(anchor);
      camera.position.set(name === 'left' ? .46 : -.46, -.055, .085).add(anchor);
    }
    focus = name;
    if (followingPrint()) framePrint();
    else controls.update();
    draw();
  }
  function clear() {
    if (!model) return;
    mixer?.stopAllAction();
    mixer?.uncacheRoot(model);
    scene.remove(model);
    hands.clear();
    spine = neck = null;
    focus = null;
    releaseModel(model);
    depth?.dispose();
    model = mixer = action = depth = null;
    draw();
  }
  function seek(seconds) {
    action.reset().play();
    mixer.setTime(seconds);
    const hand = hands.get(focus);
    if (hand) {
      // Translate the orbit by the bone's displacement. Keep the user's
      // pan, zoom and viewing angle, even through seeks and loop wrap.
      hand.getWorldPosition(delta).sub(anchor);
      anchor.add(delta);
      controls.target.add(delta);
      camera.position.add(delta);
    } else if (followingPrint()) framePrint();
    draw();
  }
  async function load(bytes, review, signal) {
    const asset = await parseAthleteModel(bytes, signal);
    clear();
    model = asset.scene;
    try {
      if (asset.animations.length !== 1 || Math.abs(asset.animations[0].duration - review.parameters.duration_s) > 1e-5)
        throw Error('The GLB clock differs from the package.');
      center = review.travel_m / 2;
      // Keep the carry's extra shadow programs off the renderer-wide depth
      // material so releasing the two implements also releases their shaders.
      depth = new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
      model.traverse(node => {
        const name = node.userData.name || node.name;
        if (node.isBone && name === 'finger3-1.L') hands.set('left', node);
        if (node.isBone && name === 'finger3-1.R') hands.set('right', node);
        if (neutral && node.isBone && name === 'spine01') spine = node;
        if (neutral && node.isBone && name === 'neck01') neck = node;
        if (node.isMesh) {
          node.customDepthMaterial = depth;
          node.castShadow = node.receiveShadow = true;
        }
        if (node.isSkinnedMesh) node.frustumCulled = false;
      });
      if (hands.size !== 2) throw Error('The model is missing the MPFB hand joints.');
      if (neutral && (!spine || !neck)) throw Error('The model is missing the torso camera joints.');
      mixer = new THREE.AnimationMixer(model);
      action = mixer.clipAction(asset.animations[0]).setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
      scene.add(model);
      view();
      seek(0);
      resize();
    } catch (error) {
      clear();
      throw error;
    }
  }
  function pose() {
    if (!model || !available()) return null;
    const joints = {};
    model.traverse(node => {
      const name = node.userData.name || node.name;
      if (node.isBone || name.startsWith('Dumbbell')) joints[name] = node.getWorldPosition(new THREE.Vector3()).toArray();
    });
    return {time:action.time, joints, focus, target:controls.target.toArray(), camera:camera.position.toArray()};
  }
  return {clear, view, seek, load, pose, available, dispose() {
    context.dispose();
    clear();
    observer.disconnect();
    controls.dispose();
    releaseModel(scene);
    releaseRenderer(renderer);
    renderer.domElement.remove();
  }};
}
