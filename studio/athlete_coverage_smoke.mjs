// Test sightlines independently of BVH crossings, shadows and fabric colour.
import assert from 'node:assert/strict';
import {studioJourney} from './capture_evidence.mjs';

await studioJourney(process.argv[2], async ({browser, origin, report}) => {
  const page = await browser.newPage({viewport:{width:960,height:960}});
  page.on('pageerror', error => report.errors.push(error.message));
  await page.goto(origin + '/studio/exercise_studio.html?athlete#air-squat');
  await page.waitForFunction(() => window.athleteReview &&
    document.querySelector('#athlete-mode').value === 'clothed');
  report.data = await page.evaluate(async () => {
    const THREE = await import('three');
    const {parseAthleteModel, releaseModel, releaseRenderer} = await import('./athlete_appearance.js');
    const {sha256} = await import('./review/packet.js');
    const model = window.athleteReview.snapshot().model;
    const url = new URL('apparel.glb', document.querySelector('#athlete-record').href);
    const bytes = await (await fetch(url)).arrayBuffer();
    if (await sha256(bytes) !== model) throw Error('Model changed since Studio verification');
    const asset = await parseAthleteModel(bytes);
    const mixer = new THREE.AnimationMixer(asset.scene);
    const action = mixer.clipAction(asset.animations[0]).setLoop(THREE.LoopOnce,1);
    action.clampWhenFinished = true;
    const camera = new THREE.PerspectiveCamera(35,1,.05,30);
    const renderer = new THREE.WebGLRenderer({antialias:false});
    const gl = renderer.getContext();
    const meshes = [];
    asset.scene.traverse(node => {
      if (node.isSkinnedMesh) {
        node.frustumCulled = false;
        meshes.push(node);
      }
    });
    const body = meshes.find(m => m.material.name === 'MPFB graphite v1');
    if (!body || meshes.length !== 3) throw Error('Expected body and both garments');
    const original = meshes.map(m => m.material);
    const position = body.geometry.attributes.position;
    const colors = new Float32Array(3*position.count);
    // Keep the original central bands. Also sample the shoulders and sleeve
    // interiors, leaving 20 mm around the actual open sleeve edge.
    for (let i=0; i<position.count; i++) {
      const x = Math.abs(position.getX(i)), y = position.getY(i);
      const core = x<.162 && y>.78 && y<1.39;
      const sleeve = Math.max(.203-x,.155-(.58*(x-.20)-.815*(y-1.386)));
      if (core || (x>=.162 && y>1.14 && y<1.43 && sleeve>.02))
        colors[3*i+(y<1.05 ? 1 : 0)] = 1;
    }
    body.geometry.setAttribute('color',new THREE.BufferAttribute(colors,3));
    for (const mesh of meshes) mesh.material = new THREE.MeshBasicMaterial({
      vertexColors:mesh===body, color:mesh===body ? 0xffffff : 0, side:THREE.DoubleSide
    });
    const samples = [];
    const angles = [...Array.from({length:24},(_,k)=>k*15),70,78,80,82,85,88,272,275,278,280,282,290];
    for (const seconds of [0,.5,.75,1,1.25,1.375,1.5,1.75,1.85,1.95,2,2.05,2.15,2.25,2.625,2.75,3,3.5,4]) {
      action.reset().play();
      mixer.setTime(seconds);
      const widths = [1.5,1.75,2].includes(seconds) ? [960,320,1440,1920] : [960,320];
      for (const width of widths) {
        renderer.setSize(width,width);
        const pixels = new Uint8Array(width*width*4);
        function count(dressed) {
          for (const mesh of meshes) mesh.visible = mesh===body || dressed;
          renderer.render(asset.scene,camera);
          gl.readPixels(0,0,width,width,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
          if (gl.isContextLost() || gl.getError() || renderer.info.render.calls !== (dressed ? 3 : 1))
            throw Error('Incomplete coverage render');
          let torso = 0, hips = 0;
          for (let i=0; i<pixels.length; i+=4) {
            if (pixels[i]>127) torso++;
            if (pixels[i+1]>127) hips++;
          }
          return {torso, hips};
        }
        for (const angle of angles) {
          const a = angle*Math.PI/180;
          camera.position.set(3.15*Math.sin(a),1,.06+3.15*Math.cos(a));
          camera.lookAt(0,.87,.06);
          samples.push({seconds,width,angle,control:count(false),dressed:count(true)});
        }
        // Level views miss lines of sight into the collar, sleeves and
        // inner leg openings. Orbit about the same target and keep both
        // the exposed positive control and the clothed depth buffer.
        if (width<=960 && [0,.75,1.25,1.5,1.75,2,2.25,2.75,4].includes(seconds)) {
          for (const elevation of [-12,15,30,45]) {
            const e = elevation*Math.PI/180, r = 3.15*Math.cos(e);
            for (let angle=0;angle<360;angle+=15) {
              const a = angle*Math.PI/180;
              camera.position.set(r*Math.sin(a),.87+3.15*Math.sin(e),.06+r*Math.cos(a));
              camera.lookAt(0,.87,.06);
              samples.push({seconds,width,angle,elevation,control:count(false),dressed:count(true)});
            }
          }
        }
      }
    }
    for (const [i,mesh] of meshes.entries()) {
      mesh.material.dispose();
      mesh.material = original[i];
    }
    releaseModel(asset.scene);
    releaseRenderer(renderer);
    return {model,revision:THREE.REVISION,near:camera.near,samples};
  });
  const {samples} = report.data;
  assert.equal(samples.filter(s => s.elevation === undefined).length,1584);
  assert.equal(samples.filter(s => s.elevation !== undefined).length,1728);
  assert.ok(samples.every(s => s.control.torso && s.control.hips), 'Missing positive control');
  assert.ok(samples.every(s => !s.dressed.torso && !s.dressed.hips), 'Visible covered skin');
});
