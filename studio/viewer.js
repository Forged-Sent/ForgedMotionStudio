// Adapted from OpenGym3D website/main.js, copyright 2026 SylvesterAssiamahGK, MIT.
const params = new URLSearchParams(location.search);
const fixture = params.get('fixture') ?? 'bodyweight';
const picked = fixture === 'review-file';
const portable = picked || fixture === 'portable-review';
const athlete = fixture === 'athlete-appearance';
const capture = params.has('capture');
const recordingAvailable = portable || !capture && ['bodyweight-contact', 'bodyweight-timed'].includes(fixture);
document.body.classList.toggle('capture', capture);
document.body.classList.toggle('athlete-benchmark', athlete);
document.querySelector('#appearance-entry').hidden = portable || athlete;
document.querySelector('#exercise-entry').hidden = portable && !picked;
const wrap = document.querySelector('#canvas-wrap');
let THREE, loader, renderer, rendererError, scene, camera, controls, clock, appearance;
try {
  const [three, {GLTFLoader}, {OrbitControls}] = await Promise.all([
    import('three'), import('three/addons/loaders/GLTFLoader.js'), import('three/addons/controls/OrbitControls.js'),
  ]);
  THREE = three;
  if (!athlete) loader = new GLTFLoader();
  renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:capture});
  renderer.setPixelRatio(1);
  wrap.prepend(renderer.domElement);
  scene = new THREE.Scene();
  if (athlete) {
    appearance = await import('./athlete_appearance.js');
    appearance.lightAthleteScene(THREE, renderer, scene);
  } else {
    scene.background = new THREE.Color(0x10151c);
    scene.add(new THREE.HemisphereLight(0xdfe8ff,0x30343a,1.6));
    const sun = new THREE.DirectionalLight(0xffffff,2.2); sun.position.set(3,5,2); scene.add(sun);
    scene.add(new THREE.GridHelper(6,30,0x526074,0x28303b));
  }
  camera = new THREE.PerspectiveCamera(35,1,.01,50);
  controls = new OrbitControls(camera,renderer.domElement);
  clock = new THREE.Clock();
} catch (error) {
  renderer = null;
  rendererError = error;
  document.body.classList.add('recording-only');
  wrap.closest('section').hidden = true;
  const status = document.querySelector('#renderer-status');
  if (!loader) status.textContent = recordingAvailable
    ? 'Recording view. Install the Studio’s local Three.js runtime and reload for interactive 3D.'
    : 'The Studio’s local Three.js runtime is unavailable. Install the project dependencies and reload for 3D.';
  status.hidden = false;
}
let mixer, playbackScene, actions=[],duration=0,time=0,playing=false, poses;
let reviewContextLost = false;
const scrub = document.querySelector('#scrub');
function render(){renderer?.render(scene,camera);}
controls?.addEventListener('change', () => { if (!playing) render(); });
function resize() {
  if (!renderer || !wrap.clientHeight) return;
  renderer.setSize(wrap.clientWidth, wrap.clientHeight, false);
  camera.aspect = wrap.clientWidth / wrap.clientHeight;
  camera.updateProjectionMatrix();
  render();
}
function view(name) {
  if (!controls) return;
  const positions = athlete ? {front:[0,1.02,3.25], side:[3.25,1.02,0], three:[1.94,1.15,2.6], rear:[0,1.02,-3.25]} :
    {front:[0,1.0,3.6], side:[3.6,1.0,0], three:[2.4,1.3,2.8], rear:[0,1.0,-3.6]};
  camera.position.set(...positions[name]);
  controls.target.set(0,.85,0);
  controls.update();
  if (athlete) document.querySelectorAll('[data-view]').forEach(button =>
    button.setAttribute('aria-pressed', String(button.dataset.view === name)));
  render();
}
function seek(t){
  mixer.setTime(t);
  updateClock(t);
  render();
}
function updateClock(t) {
  time = t;
  scrub.value = poses ? poses.nearestFrame(t) : t / duration * 1000;
  if (athlete) document.querySelector('#frame-status').textContent = `${t.toFixed(2)} / 4.00 s`;
}
window.addEventListener('resize',resize); view('three');resize();
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view));
function animate() {
  const speed = Number(document.querySelector('#speed').value);
  seek((time + clock.getDelta() * speed) % duration);
}
function setPlaying(active) {
  playing = active;
  if (playing) {
    clock.start();
    if (!athlete) document.querySelector('#frame-status').textContent = '';
  }
  renderer?.setAnimationLoop(playing ? animate : null);
  document.querySelector('#play').textContent = playing ? 'Pause' : 'Play';
}
document.querySelector('#play').onclick=()=>{
  if (playing && poses) poses.scrub(poses.nearestFrame(time));
  else setPlaying(!playing);
};
scrub.oninput=e=>{
  if (poses) return poses.scrub(Number(e.target.value));
  setPlaying(false);
  document.querySelector('#frame-status').textContent = '';
  seek(Number(e.target.value)/1000*duration);
};

function alignRecordedPose(cameraName, seconds, {focusModel, keepView}) {
  if (!mixer) return;
  setPlaying(false);
  if (!keepView) view(cameraName);
  seek(seconds);
  document.querySelector('#frame-status').textContent =
    keepView ? `3D pose at ${seconds.toFixed(3)} s of ${duration.toFixed(3)} s.` :
    `Inspected ${cameraName} recording at ${seconds.toFixed(3)} s of ${duration.toFixed(3)} s.`;
  if (focusModel) {
    document.querySelector('#play').focus({preventScroll:true});
    wrap.scrollIntoView({block:'start'});
  }
}

// A reviewer may lose the GPU after the ZIP or timed build is already open.
// The verified video is independent of WebGL. Keep its controls and evidence
// available while Three.js restores its renderer on the original canvas.
function showReviewContext(lost) {
  reviewContextLost = lost;
  const video = document.querySelector('video');
  if (lost) {
    if (playing && poses && video.paused && !video.seeking && video.readyState >= 2) {
      poses.scrub(poses.nearestFrame(time));
    }
    setPlaying(false);
  }
  wrap.closest('section').hidden = lost;
  document.body.classList.toggle('recording-only', lost);
  const notice = document.querySelector('#renderer-status');
  notice.textContent = 'Interactive 3D paused while the browser restores its graphics context. You can review the camera recording.';
  notice.hidden = !lost;
  document.querySelector('#inspect-frame').hidden = lost || !poses || !video.requestVideoFrameCallback;
  if (!lost) {
    // A paused mixer has no animation loop to repaint the restored canvas.
    resize();
  }
  if (mixer) {
    window.fms.ready = !lost;
    window.fms.mode = lost ? 'recording' : '3d';
  }
}

if (renderer && recordingAvailable && !capture) {
  renderer.domElement.addEventListener('webglcontextlost', () => showReviewContext(true));
  renderer.domElement.addEventListener('webglcontextrestored', () => showReviewContext(false));
}

function releasePlayback() {
  if (!mixer) return;
  setPlaying(false);
  mixer.stopAllAction();
  mixer.uncacheRoot(playbackScene);
  actions = [];
  scene.remove(playbackScene);
  appearance?.releaseModel(playbackScene);
  playbackScene = mixer = null;
}

function startPlayback(gltf, savedFrame) {
  // Prepare the replacement before releasing the last verified selection.
  const requireDisplay = () => {
    // A lost context can make render() return normally without drawing.
    // The loss event itself may still be queued when a texture resolves.
    if (athlete && renderer.getContext().isContextLost())
      throw Error('3D interrupted. Retry this appearance after graphics recover.');
  };
  requireDisplay();
  const next = new THREE.AnimationMixer(gltf.scene);
  const seconds = savedFrame == null ? 0 : savedFrame / 30;
  let clips;
  try {
    clips = gltf.animations.map(clip => next.clipAction(clip).setLoop(THREE.LoopRepeat).play());
    next.setTime(seconds);
    if (playbackScene) scene.remove(playbackScene);
    scene.add(gltf.scene);
    render();
    requireDisplay();
  } catch (error) {
    scene.remove(gltf.scene);
    if (playbackScene && !playbackScene.parent) scene.add(playbackScene);
    next.stopAllAction();
    next.uncacheRoot(gltf.scene);
    // A draw can throw while the renderer is targeting the shadow map.
    if (!renderer.getContext().isContextLost()) {
      renderer.setRenderTarget(null);
      renderer.renderLists.dispose();
      if (playbackScene) render();
    }
    throw error;
  }
  releasePlayback();
  playbackScene = gltf.scene;
  mixer = next;
  actions = clips;
  window.fms = {
    ready:true, duration, seek, view, pause:() => setPlaying(false),
    trackTimes:() => actions.map(action => action.time),
    positions() {
      const heads = {};
      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse(node => {
        if (node.isBone) heads[node.name] = node.getWorldPosition(new THREE.Vector3()).toArray();
      });
      return heads;
    },
    floor() {
      let minimum = Infinity;
      const point = new THREE.Vector3();
      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse(mesh => {
        if (!mesh.isSkinnedMesh) return;
        mesh.skeleton.update();
        for (let i = 0; i < mesh.geometry.attributes.position.count; i++) {
          mesh.getVertexPosition(i, point);
          point.applyMatrix4(mesh.matrixWorld);
          minimum = Math.min(minimum, point.y);
        }
      });
      return minimum;
    }
  };
  if (poses) {
    scrub.max = String(poses.lastFrame);
    scrub.setAttribute('aria-label', 'Review frame in 3D and recording');
  }
  updateClock(seconds);
  document.querySelector('#play').disabled = false;
  document.querySelector('#scrub').disabled = false;
  setPlaying(!capture && savedFrame == null && !reviewContextLost);
  if (reviewContextLost) showReviewContext(true);
}
async function openAppearanceBenchmark() {
  if (!appearance || !renderer) throw rendererError ?? Error('Interactive 3D is unavailable.');
  const notice = document.querySelector('#renderer-status');
  let resumeAfterLoss = false;
  const context = appearance.watchPreviewContext(renderer, resize, () => {
    const available = context.available();
    if (!available) {
      resumeAfterLoss = playing;
      setPlaying(false);
    }
    controls.enabled = available;
    for (const button of document.querySelectorAll('[data-appearance], [data-view]')) button.disabled = !available;
    document.querySelector('#play').disabled = scrub.disabled = !available || !mixer;
    notice.textContent = '3D paused. Waiting for graphics to recover before showing the athlete.';
    notice.hidden = available;
    if (mixer) {
      window.fms.ready = available;
      if (available && resumeAfterLoss) setPlaying(true);
    }
  });
  window.addEventListener('pagehide', event => {
    if (event.persisted || !renderer) return;
    window.removeEventListener('resize', resize);
    context.dispose();
    releasePlayback();
    controls.dispose();
    appearance.releaseModel(scene);
    appearance.releaseRenderer(renderer);
    renderer = controls = null;
    window.fms = {ready:false};
  });
  document.title = 'Forged Motion Studio | Athlete appearance';
  document.querySelector('header h1').textContent = 'Air squat appearance';
  document.querySelector('header small').textContent = 'Synthetic motion · Movement and anatomy unapproved';
  document.querySelector('aside h2').textContent = 'MPFB Counterbalance';
  for (const id of ['default-character-note','default-muscle-note','author-link']) document.getElementById(id).hidden = true;
  const back = document.querySelector('#switch-fixture');
  back.href = '?fixture=bodyweight-timed&build=c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675';
  back.textContent = 'Open source motion review';
  document.querySelector('#appearance-tools').hidden = false;
  document.querySelector('#appearance-notes').hidden = false;
  document.querySelector('#frame-status').removeAttribute('role');
  document.querySelector('#status').setAttribute('role', 'status');
  if (capture) document.querySelector('#label').hidden = true;
  await appearance.openAthleteAppearance(params.get('appearance'), (gltf, name, hash) => {
    if (!context.available()) throw Error('3D interrupted. Retry this appearance after graphics recover.');
    const switching = !!mixer;
    const resume = playing;
    duration = 4;
    startPlayback(gltf, switching ? time * 30 : null);
    if (switching && resume) setPlaying(true);
    Object.assign(window.fms, {appearance: name, modelSha256: hash});
  });
}
let contactBuildControls;
let recoverTimedBuild;
let missingContactPreview = false;
try {
 if (athlete) await openAppearanceBenchmark();
 else {
 if (capture && rendererError) throw rendererError;
 if (!['bodyweight', 'bodyweight-contact', 'bodyweight-counterbalance', 'bodyweight-timed', 'portable-review', 'review-file'].includes(fixture)) throw Error('Unknown bodyweight fixture');
 const contact = fixture === 'bodyweight-contact';
 const counterbalance = fixture === 'bodyweight-counterbalance';
 const timed = fixture === 'bodyweight-timed';
 const id = params.get('build');
 const authoring = (timed || (contact && !capture)) && await import('./squat_build_controls.js');
 if (contact && !capture) contactBuildControls = authoring.enableBuildControls;
 const base = portable ? '/portable-review/' : timed ? authoring.timedDirectory(id, capture, params.has('exercise-run')) : `../outputs/${fixture}/`;
 const recipe = timed && !capture ? authoring.timedRecipe(id) : null;
 if (recipe) {
   recoverTimedBuild = () => {
     authoring.enableBuildControls(recipe);
     document.querySelector('#build-status').textContent =
       `Build again to restore the ${recipe.duration_s}-second ${recipe.arm_path} preview.`;
   };
 }
 const selection = picked ? await (await import('./open_review.js')).chooseReview() : null;
 const fileUrl = name => selection ? selection.urls[name] : base + name;
 if (selection) resize();
 for (const link of document.querySelectorAll('aside [data-file]')) {
   const name = link.dataset.file;
   link.href = fileUrl(name);
   if (selection) {
     if (name.endsWith('.glb')) link.download = name;
     else link.target = '_blank';
   }
 }
 document.querySelector('#author-link').hidden = contact || counterbalance || timed || portable;
 if (portable) {
   document.querySelector('header p').hidden = !picked;
   if (picked) {
     const next = document.querySelector('header p a:last-child');
     next.href = '?fixture=review-file';
     next.textContent = 'Open another review ZIP';
   }
   document.querySelector('#switch-fixture').parentElement.hidden = true;
   document.querySelector('aside h2').textContent = 'Bodyweight squat · archived review';
 } else if (timed) {
   document.querySelector('aside h2').textContent = 'Bodyweight squat · timed build';
 } else if (contact) {
   document.querySelector('aside h2').textContent = 'Bodyweight squat · contact experiment';
   const switcher = document.querySelector('#switch-fixture');
   switcher.href = '?fixture=bodyweight';
   switcher.textContent = 'Open original squat';
 } else if (counterbalance) {
   document.querySelector('aside h2').textContent = 'Air squat · counterbalance study';
   document.querySelector('#switch-fixture').textContent = 'Open low-arm control';
 }
 if (!capture && !contact && !counterbalance && !timed && !portable) {
   const video = document.querySelector('video');
   video.poster = base + 'squat-technical.png';
   video.src = base + 'squat-technical.mp4';
 }
 const model = fileUrl('squat-technical.glb');
 if (!loader && !recordingAvailable) throw Error('The local 3D runtime is required to load this fixture.');
 let displayedBytes, gltf;
 if ((contact || counterbalance || timed || portable) && !capture) {
   const response = await fetch(model, {cache: 'no-store'});
   if (!response.ok) {
     missingContactPreview = contact && response.status === 404;
     throw Error(`Candidate GLB is unavailable (HTTP ${response.status}).`);
   }
   displayedBytes = await response.arrayBuffer();
   if (loader) gltf = await loader.parseAsync(displayedBytes, base);
 } else {
   gltf = await loader.loadAsync(model);
 }
 if (gltf) {
   if (!gltf.animations.length) throw new Error('Missing animation');
   duration = Math.max(...gltf.animations.map(c => c.duration));
 }
 let build;
 if (timed && !capture) {
   build = await authoring.readBuild(id, recipe.duration_s, recipe.arm_path);
   if (gltf && (gltf.animations.length !== 1 || duration !== build.duration_s)) {
     throw Error('The decoded GLB duration does not match the timed build.');
   }
   // enableArchive checks the exact exported bytes for this duration and arm path.
   duration = build.duration_s;
 }
 let archivedStatus;
 const poseReview = (portable || build) && await import('./squat_pose_review.js');
 const align = renderer ? alignRecordedPose : null;
 if (portable) {
   const {sha256} = await import('./review/packet.js');
   const read = async file => {
     const response = await fetch(base + file);
     if (!response.ok) throw Error('Missing archived ' + file);
     return response.json();
   };
   const [manifest, session] = selection ? [selection.manifest, selection.session] :
     await Promise.all([read('manifest.json'), read('session.json')]);
   const identity = manifest.identity;
   // Both ZIP readers verify the packaged GLB's stored time samples in Python.
   // Compare the decoded clip too whenever the local Three.js loader is installed.
   if ((gltf && (gltf.animations.length !== 1 || duration !== identity.duration_s)) ||
       await sha256(displayedBytes) !== identity.model_sha256) throw Error('Archive model or duration mismatch.');
   duration = identity.duration_s;
   view(session.camera);
   const video = document.querySelector('video');
   poses = poseReview.enablePoseReview(duration, align, selection?.frame);
   const [timeline, media] = await Promise.all(['timeline.json', 'media.json'].map(async name => {
     const evidence = await fetch(fileUrl(name));
     if (!evidence.ok || await sha256(await evidence.clone().arrayBuffer()) !== manifest.files[name].sha256) {
       throw Error(`Packaged ${name} failed its SHA-256 check.`);
     }
     return evidence.json();
   }));
   poses.evidence(timeline, identity.model_sha256, fileUrl('timeline.json'));
   poses.recording(media, identity.model_sha256, fileUrl('media.json'), media.recorded_body?.schema);
   poses.attach(fileUrl(manifest.presentation.preview), session.camera);
   const note = document.createElement('p');
   note.textContent = `Packaged ${session.camera} recording`;
   video.before(note);
   archivedStatus = `Stored rep: ${duration.toFixed(3)} s · ${identity.arm_path ?? 'low-arm'}\nHip and knee skin intersect at depth. Movement and anatomy are unapproved. Redistribution is unreviewed.\n` +
     `${session.expected_hash_matched ? 'Matched supplied ZIP SHA-256' : 'ZIP SHA-256'}: ${session.archive_sha256}`;
 } else if (counterbalance && !capture) {
   const {sha256} = await import('./review/packet.js');
   const response = await fetch(base + 'validation.json', {cache:'no-store'});
   const verdict = response.ok && await response.json();
   if (verdict.fixture !== 'mpfb-counterbalance' || verdict.technical_pass !== true ||
       verdict.movement_approved !== false || verdict.appearance_approved !== false ||
       verdict.public_ready !== false || verdict.glb_sha256 !== await sha256(displayedBytes)) {
     throw Error('The counterbalance study requires a matching qualified model and validation record.');
   }
   const video = document.querySelector('video');
   const recording = await fetch(base + 'comparison/side-before-after.mp4', {cache:'no-store'});
   if (!recording.ok) throw Error('Missing comparison recording.');
   const bytes = await recording.arrayBuffer();
   if (await sha256(bytes) !== verdict.comparison_sha256) throw Error('Comparison recording changed.');
   video.src = URL.createObjectURL(new Blob([bytes], {type:'video/mp4'}));
   window.addEventListener('pagehide', event => { if (!event.persisted) URL.revokeObjectURL(video.src); }, {once:true});
   const caption = document.createElement('p');
   caption.textContent = 'Side comparison · low-arm control on the left, counterbalance on the right.';
   video.before(caption);
   archivedStatus = 'Arm path and planted-foot checks passed. The inherited hip crease intersects at depth. Movement and anatomy await review.';
 } else if (displayedBytes) {
   const {enableArchive} = await import('./squat_archive.js');
   poses = build ? poseReview.enablePoseReview(duration, align) : null;
   const suspendArchive = await enableArchive(base, displayedBytes, build, poses);
   if (contact && !gltf) {
     duration = authoring.contactStudy.duration_s;
     archivedStatus = `Original Low Arm contact study · ${duration.toFixed(3)} s. Movement and anatomy are unapproved.`;
   }
   authoring.enableBuildControls(build, () => {
     setPlaying(false);
     suspendArchive();
   });
 }
 document.querySelector('#asset-files').hidden = false;
 recoverTimedBuild = null;
 document.querySelector('#status').textContent = archivedStatus || (build
   ? `Stored rep: ${duration.toFixed(3)} s · ${build.arm_path}\nHip and knee skin intersect at depth. Movement and anatomy are unapproved. Redistribution is unreviewed.\nBuild ID: ${id}`
   : `${gltf.animations.length} clip(s) · ${duration.toFixed(3)} s\nFinal GLB loaded.` + (renderer ? ' Drag to orbit.' : ''));
 if (renderer) {
   startPlayback(gltf, selection?.frame);
 } else {
   window.fms = {ready:false, mode:'recording', duration};
 }
 if (contact && !capture) {
   // A source-only checkout may have no qualified comparison yet.
   fetch('../outputs/bodyweight-counterbalance/validation.json', {cache:'no-store'})
     .then(response => response.ok && response.json()).then(verdict => {
       if (verdict?.fixture === 'mpfb-counterbalance' && verdict.technical_pass === true) {
         const link = document.createElement('a');
         link.href = '?fixture=bodyweight-counterbalance';
         link.textContent = 'Compare counterbalance study';
         document.querySelector('#switch-fixture').after(' · ', link);
       }
     }).catch(() => {});
 }
 }
} catch(e) {
 document.querySelector('#status').textContent = missingContactPreview ?
   'Choose a duration and build to load the squat preview.' : `FAILED: ${e.message}`;
 window.fms = {error:e.message};
 if (recoverTimedBuild) recoverTimedBuild();
 if (contactBuildControls) {
   contactBuildControls();
   document.querySelector('#build-status').textContent =
     'The first build can take several minutes. Studio checks the local files and generates missing squat models with the installed Blender and MPFB tools.';
 }
}
