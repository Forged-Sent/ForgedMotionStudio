// The recording owns the presentation clock. Reuse one renderer across packages.
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {lightAthleteScene, parseAthleteModel, releaseModel, releaseRenderer, showMuscleOverlay, watchPreviewContext} from './athlete_appearance.js';
import {inspectShirt} from './athlete_shirt.js';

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
  let model, mixer, action, center, depth, shirt, detail;
  function retireBindings() {
    // Remove the old GL dispose listeners before Three creates a new
    // context. The paused pose and decoded images are needed for redraw.
    releaseModel(scene, {keepImages:true});
    shirt?.retireInactive();
    depth?.dispose();
  }
  function render() {
    renderer.render(scene,camera);
    // Register once per context generation, after its first allocations.
    // A restored context owns a different set of GL resources.
    renderer.domElement.addEventListener('webglcontextlost',retireBindings,{once:true});
  }
  const context = watchPreviewContext(renderer, render, onAvailability);
  const {draw, available} = context;
  // MPFB faces +Z. Aim from the outside at the base of the middle
  // finger, between the wrist and fingertips, on the exported skeleton.
  const hands = new Map();
  const anchor = new THREE.Vector3();
  const lateral = new THREE.Vector3(1, 0, 0), up = new THREE.Vector3();
  const localEye = new THREE.Vector3(), localTarget = new THREE.Vector3();
  let spine, neck, pitch, focus;
  const followingPrint = () => focus === 'chest' || focus === 'back-print';
  function frameHand(hand) {
    // Rebuild from the current knuckle and the last user offset. Adding
    // successive displacements made a repeated frame depend on seek order.
    hand.getWorldPosition(anchor);
    camera.position.copy(localEye).add(anchor);
    controls.target.copy(localTarget).add(anchor);
    camera.lookAt(controls.target);
  }
  function framePrint() {
    // Absolute torso-relative offsets make a scrub and a played frame
    // identical, independent of the number or order of preceding seeks.
    spine.getWorldPosition(anchor);
    neck.getWorldPosition(up).sub(anchor);
    pitch = Math.atan2(up.z, up.y);
    if (detail) {
      // The mixer just changed the pose. Update all bone matrices before
      // reading the tee, even if no render has happened since the seek.
      model.updateMatrixWorld(true);
      shirt.center(focus === 'chest', anchor);
    }
    camera.position.copy(localEye).applyAxisAngle(lateral, pitch).add(anchor);
    controls.target.copy(localTarget).applyAxisAngle(lateral, pitch).add(anchor);
    camera.lookAt(controls.target);
  }
  controls.addEventListener('change', () => {
    if (followingPrint()) {
      localEye.copy(camera.position).sub(anchor).applyAxisAngle(lateral, -pitch);
      localTarget.copy(controls.target).sub(anchor).applyAxisAngle(lateral, -pitch);
    } else if (hands.has(focus)) {
      localEye.copy(camera.position).sub(anchor);
      localTarget.copy(controls.target).sub(anchor);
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
  function view(name = 'body', closeUp = false) {
    detail = closeUp && !!shirt;
    if (['front','rear','three','side'].includes(name)) {
      const angle = {front:0, rear:Math.PI, side:Math.PI/2, three:Math.PI/4}[name];
      controls.target.set(0, .87, center + .06);
      camera.position.set(3.15 * Math.sin(angle), 1, center + .06 + 3.15 * Math.cos(angle));
    } else if (name === 'chest' || name === 'back-print') {
      // Track the actual Counterbalance torso so the full rear print stays
      // visible when the athlete leans forward. Units are metres.
      const front = name === 'chest';
      if (detail) localTarget.set(0,0,0);
      else localTarget.set(front ? .065 : 0, front ? .045 : -.036, 0);
      localEye.copy(localTarget);
      localEye.z = detail ? (front ? .235 : -.60) : (front ? .78 : -1.04);
    } else if (name === 'body') {
      controls.target.set(0, .85, center);
      camera.position.set(2.8, 1.15, center + 2.1);
    } else {
      localTarget.set(0,0,0);
      localEye.set(name === 'left' ? .46 : -.46, -.055, .085);
    }
    focus = name;
    if (followingPrint()) framePrint();
    else if (hands.has(name)) frameHand(hands.get(name));
    else controls.update();
    draw();
  }
  function clear(redraw = true) {
    if (!model) return;
    mixer?.stopAllAction();
    mixer?.uncacheRoot(model);
    scene.remove(model);
    hands.clear();
    spine = neck = null;
    focus = null;
    releaseModel(model);
    shirt?.retireInactive();
    shirt = null;
    depth?.dispose();
    model = mixer = action = depth = null;
    if (redraw) draw();
  }
  function seek(seconds) {
    action.reset().play();
    mixer.setTime(seconds);
    const hand = hands.get(focus);
    if (hand) frameHand(hand);
    else if (followingPrint()) framePrint();
    draw();
  }
  async function load(bytes, review, signal) {
    const asset = await parseAthleteModel(bytes, signal);
    const clothed = review.appearance === 'clothed';
    const muscle = review.appearance === 'muscle';
    let inspected;
    try {
      if (neutral && muscle) await showMuscleOverlay(asset.scene);
      if (neutral && clothed) {
        let surface;
        asset.scene.traverse(node => {
          if (node.isSkinnedMesh && node.material.name === 'Training tee') surface = node;
        });
        inspected = await inspectShirt(surface);
      }
    } catch (error) {
      releaseModel(asset.scene);
      throw error;
    }
    // A page close can run between the parser resolving and this continuation.
    // Never transfer a late scene to a retired renderer.
    if (signal.aborted || (neutral && renderer.getContext().isContextLost())) {
      releaseModel(asset.scene);
      signal.throwIfAborted();
      throw Error('Graphics interrupted before drawing the athlete.');
    }
    clear(false);
    model = asset.scene;
    shirt = inspected;
    try {
      if (asset.animations.length !== 1 || Math.abs(asset.animations[0].duration - review.parameters.duration_s) > 1e-5)
        throw Error('The GLB clock differs from the package.');
      center = review.travel_m / 2;
      // Keep the carry's extra shadow programs off the renderer-wide depth
      // material so releasing the two implements also releases their shaders.
      depth = new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
      const layers = new Set();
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
        if (node.isSkinnedMesh) {
          node.frustumCulled = false;
          const painted = (node.material.name === 'Graphite eyes' ||
            (muscle && node.material.name === 'Muscle overlay')) && node.material.vertexColors &&
            node.geometry.attributes.color?.count === node.geometry.attributes.position.count;
          if (neutral && node.visible && node.material.visible && (painted || node.material.map?.image?.width) &&
              node.skeleton.bones.length === 163) layers.add(node.material.name);
        }
      });
      if (hands.size !== 2) throw Error('The model is missing the MPFB hand joints.');
      if (neutral && (!spine || !neck)) throw Error('The model is missing the torso camera joints.');
      const skin = muscle ? 'Muscle overlay' : review.appearance === 'before' ? 'MPFB athlete skin v1' : 'MPFB graphite v1';
      if (neutral && (!layers.has(skin) ||
          layers.has('Graphite eyes') !== !!review.insets ||
          layers.size !== (clothed ? 3 : 1) + (review.insets ? 1 : 0) ||
          (clothed && (!layers.has('Training tee') || !layers.has('Gym shorts')))))
        throw Error('Incomplete athlete layers.');
      mixer = new THREE.AnimationMixer(model);
      action = mixer.clipAction(asset.animations[0]).setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
      scene.add(model);
      view();
      seek(0);
      resize();
      // One opaque draw per layer plus the Studio floor, after shadow passes.
      // Do not offer a partial first render as the clothed default.
      if (neutral) {
        const gl = renderer.getContext();
        if (!available() || gl.isContextLost() || gl.getError() !== gl.NO_ERROR ||
            renderer.info.render.calls !== layers.size + 1) throw Error('Incomplete athlete render.');
      }
    } catch (error) {
      clear(false);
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
  function unlitShirt(enabled) {
    shirt?.unlit(enabled);
    draw();
  }
  return {clear, view, seek, load, pose, available, unlitShirt, dispose() {
    context.dispose();
    renderer.domElement.removeEventListener('webglcontextlost',retireBindings);
    clear();
    observer.disconnect();
    controls.dispose();
    releaseModel(scene);
    releaseRenderer(renderer);
    renderer.domElement.remove();
  }};
}
