// Test sightlines independently of BVH crossings, shadows and fabric colour.
import assert from 'node:assert/strict';
import {studioJourney} from './capture_evidence.mjs';
import {openingViews} from './athlete_evidence.js';

await studioJourney(process.argv[2], async ({browser, origin, report}) => {
  const page = await browser.newPage({viewport:{width:960,height:960}});
  page.on('pageerror', error => report.errors.push(error.message));
  await page.goto(origin + '/studio/exercise_studio.html?athlete#air-squat');
  await page.waitForFunction(() => window.athleteReview &&
    document.querySelector('#athlete-mode').value === 'clothed');
  const sweep = process.argv[3];
  const grid = sweep==='--oblique' ? openingViews.oblique : sweep==='--extended' ? openingViews.extended : null;
  if (sweep && !grid) throw Error('Expected --oblique or --extended');
  report.data = await page.evaluate(async grid => {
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
    if (!body || meshes.length !== 4 || !meshes.some(m => m.material.name === 'Graphite eyes'))
      throw Error('Expected the body, both garments and the eye inserts');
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
    const originalTimes = [0,.5,.75,1,1.25,1.375,1.5,1.75,1.85,1.95,2,2.05,2.15,2.25,2.625,2.75,3,3.5,4];
    const offsetTimes = [.5,.875,1.375,1.625,1.875,2,2.125,2.375,3.5];
    // Intermediate times and steeper sight lines expose small paths through
    // the collar, waist and leg openings. Keep the eyes in both renders here.
    const times = grid ? grid.times : new Set([...originalTimes,...offsetTimes]);
    const eyes = meshes[original.findIndex(m => m.name === 'Graphite eyes')];
    for (const seconds of times) {
      action.reset().play();
      mixer.setTime(seconds);
      const orbital = [1.875,2,2.125].includes(seconds);
      const widths = grid ? grid.widths : [1.5,1.75,2].includes(seconds) ? [960,320,1440,1920] :
        orbital ? [960,320,1920] : [960,320];
      for (const width of widths) {
        renderer.setSize(width,width);
        const pixels = new Uint8Array(width*width*4);
        function count(dressed) {
          for (const mesh of meshes) mesh.visible = mesh===body || dressed || Boolean(grid && mesh===eyes);
          renderer.render(asset.scene,camera);
          gl.readPixels(0,0,width,width,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
          if (gl.isContextLost() || gl.getError() || renderer.info.render.calls !== (dressed ? 4 : grid ? 2 : 1))
            throw Error('Incomplete coverage render');
          let torso = 0, hips = 0;
          const witnesses = [];
          for (let i=0; i<pixels.length; i+=4) {
            if (dressed && witnesses.length<20 && (pixels[i]>127 || pixels[i+1]>127))
              witnesses.push([i/4%width,width-1-Math.floor(i/4/width)]);
            if (pixels[i]>127) torso++;
            if (pixels[i+1]>127) hips++;
          }
          return witnesses.length ? {torso, hips, witnesses} : {torso, hips};
        }
        if (!grid && originalTimes.includes(seconds)) for (const angle of angles) {
          const a = angle*Math.PI/180;
          camera.position.set(3.15*Math.sin(a),1,.06+3.15*Math.cos(a));
          camera.lookAt(0,.87,.06);
          samples.push({seconds,width,angle,control:count(false),dressed:count(true)});
        }
        // Level views miss lines of sight into the collar, sleeves and
        // inner leg openings. Orbit about the same target and keep both
        // the exposed positive control and the clothed depth buffer.
        function orbit(elevations, azimuths) {
          for (const elevation of elevations) {
            const e = elevation*Math.PI/180, r = 3.15*Math.cos(e);
            for (const angle of azimuths) {
              const a = angle*Math.PI/180;
              camera.position.set(r*Math.sin(a),.87+3.15*Math.sin(e),.06+r*Math.cos(a));
              camera.lookAt(0,.87,.06);
              samples.push({seconds,width,angle,elevation,control:count(false),dressed:count(true)});
            }
          }
        }
        if (grid) {
          orbit(grid.elevations,grid.angles);
          continue;
        }
        if (width<=960 && [0,.75,1.25,1.5,1.75,2,2.25,2.75,4].includes(seconds))
          orbit([-12,15,30,45],angles.slice(0,24));
        // Interleave the previous azimuths and retain the failed 38° sweep.
        if (width<=960 && offsetTimes.includes(seconds)) orbit([-14,-6,23,38],angles.slice(0,24).map(a=>a+7.5));
        if (width===1920 && orbital) orbit([36,37,38,39,40],[0,3.75,7.5,11.25,15,345,348.75,352.5,356.25]);
      }
    }
    for (const [i,mesh] of meshes.entries()) {
      mesh.material.dispose();
      mesh.material = original[i];
    }
    releaseModel(asset.scene);
    releaseRenderer(renderer);
    return {model,revision:THREE.REVISION,near:camera.near,samples};
  }, grid);
  const {samples} = report.data;
  if (grid) {
    assert.equal(samples.length,sweep==='--oblique' ? 2288 : 6384);
    assert.ok(samples.every(s => s.control.torso && s.control.hips), 'Missing positive control');
    const hits = samples.filter(s => s.dressed.torso || s.dressed.hips);
    assert.equal(hits.length,0,'Views through garment openings with visible covered skin');
    return;
  }
  assert.equal(samples.filter(s => s.elevation === undefined).length,1584);
  assert.equal(samples.filter(s => s.elevation !== undefined && s.width<=960 && s.angle%15===0).length,1728);
  assert.equal(samples.filter(s => s.width<=960 && s.angle%15===7.5).length,1728);
  assert.equal(samples.filter(s => s.elevation !== undefined && s.width===1920).length,135);
  assert.ok(samples.every(s => s.control.torso && s.control.hips), 'Missing positive control');
  assert.ok(samples.every(s => !s.dressed.torso && !s.dressed.hips), 'Visible covered skin');
});
