// Capture the live Exercise Studio canvas at exact raster sizes and exercise loss paths.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown, holdImage, interrupt} from './preview_lifecycle_checks.mjs';

const route = '/studio/exercise_studio.html?athlete#air-squat';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');

// Observe only the meshes the Studio actually draws on this canvas. Restore
// the observer in the same turn, including on a failed draw. No second mixer.
async function readCanvas(canvas, {time, step, probe, pixels}) {
  const THREE = probe && await import('three');
  const meshes = new Set();
  const proto = THREE && THREE.SkinnedMesh.prototype;
  const original = proto && proto.onAfterRender;
  const own = proto && Object.hasOwn(proto,'onAfterRender');
  if (proto) proto.onAfterRender = function(renderer,...args) {
    if (renderer.domElement === canvas) meshes.add(this);
    original.call(this,renderer,...args);
  };
  try {
    if (step) document.querySelector('#athlete-next').click();
    else {
      const s = document.querySelector('#athlete-time');
      s.value = time;
      s.dispatchEvent(new Event('input'));
    }
  } finally {
    if (own) proto.onAfterRender = original;
    else if (proto) delete proto.onAfterRender;
  }
  const shot = {pose:window.athleteReview.snapshot()};
  if (pixels) shot.pixels = canvas.toDataURL().split(',')[1];
  if (probe) {
    const v = new THREE.Vector3();
    shot.revision = THREE.REVISION;
    shot.surfaces = [...meshes].map(mesh => {
      const vertices = mesh.geometry.attributes.position.count;
      const xyz = new Float32Array(3*vertices);
      for (let k=0;k<vertices;k++)
        mesh.getVertexPosition(k,v).applyMatrix4(mesh.matrixWorld).toArray(xyz,3*k);
      const raw = new Uint8Array(xyz.buffer);
      let bytes = '';
      for (let k=0;k<raw.length;k+=16384) bytes += String.fromCharCode(...raw.subarray(k,k+16384));
      return {material:mesh.material.name, vertices, bytes:btoa(bytes)};
    }).sort((a,b) => b.vertices-a.vertices);
  }
  return shot;
}

await studioJourney(process.argv[2], async ({out, browser, origin, report}) => {
  report.route = route;
  report.views = [];
  for (const width of [960,320]) {
    const page = await browser.newPage({viewport:{width, height:1060}});
    page.on('pageerror', error => report.errors.push(error.message));
    await page.addInitScript(trackResources);
    const mode = page.locator('#athlete-mode');
    const canvas = page.locator('#athlete-view canvas');
    const ready = id => page.waitForFunction(id => window.athleteReview &&
      document.querySelector('#athlete-mode:enabled')?.value === id &&
      document.querySelector('#athlete-status').textContent.includes('pending'), id);
    await page.goto(origin + route);
    await page.waitForFunction(() => window.athleteReview || document.querySelector('#athlete-status').textContent.includes('NOT VERIFIED'));
    await mode.locator('option[value="before"]').waitFor({state:'attached'});
    await mode.locator('option[value="muscle"]').waitFor({state:'attached'});
    const modes = await mode.locator('option').evaluateAll(nodes => nodes.map(n=>n.value));
    const info = {width, modes, captures:[], cycles:[]};
    report.views.push(info);
    assert.deepEqual(modes,['clothed','gray','muscle','before'],await page.locator('#athlete-status').textContent());
    const current = modes[0];
    await ready(current);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
    info.viewport = await page.evaluate(() => ['view','play','phase'].map(id => {
      const {top,bottom} = document.getElementById('athlete-'+id).getBoundingClientRect();
      return {id,top,bottom};
    }));
    assert.ok(info.viewport.every(r => r.top >= 0 && r.bottom <= 1060 && r.top < r.bottom));
    await page.locator('#athlete').screenshot({path:join(out,'panel-' + width + '.png')});
    const pick = async id => {
      await mode.selectOption(id);
      await ready(id);
    };
    const seek = async t => page.locator('#athlete-time').evaluate((s,t) => {
      s.value = t;
      s.dispatchEvent(new Event('input'));
      return window.athleteReview.snapshot();
    },t);
    const camera = id => page.locator('#athlete-cameras button[value="' + id + '"]').click();
    const inspector = page.locator('#athlete-print');
    const zoom = page.locator('#athlete-detail'), flat = page.locator('#athlete-unlit');
    await page.locator('#athlete-view').evaluate((host,width) => {
      host.style.width = width + 'px';
      host.style.height = width + 'px';
    },width);
    await page.waitForFunction(w => document.querySelector('#athlete-view canvas')?.width === w,width);
    const poses = new Map();
    const reference = [];
    const capture = async (id, view, time, frame, study) => {
      const probe = !study && frame != null && view === 'front';
      const pixels = !!study || frame == null || (id === current && frame < 96);
      const shot = await canvas.evaluate(readCanvas,{time,step:frame>0,probe,pixels});
      const {model,...pose} = shot.pose;
      const key = (study && study!=='normal' ? 'detail-' : '') + view + '-' + time;
      assert.equal(pose.focus,view);
      assert.equal(Object.keys(pose.joints).length,163);
      assert.equal(pose.time,time);
      if (view === 'chest' || view === 'back-print') {
        const [x,y,z] = pose.joints.spine01;
        const [cx,cy,cz] = pose.camera;
        assert.ok(Math.abs(cy-y)<.55);
        const tolerance = study && study!=='normal' ? .001 : 1e-6;
        assert.ok(view === 'chest' ? cx>x && cz>z : Math.abs(cx-x)<tolerance && cz<z);
      }
      if (poses.has(key)) assert.deepEqual(pose,poses.get(key));
      else poses.set(key,pose);
      if (probe) {
        const expected = id === 'before' ? ['MPFB athlete skin v1'] :
          id === 'gray' ? ['MPFB graphite v1','Graphite eyes'] :
          ['MPFB graphite v1','Training tee','Gym shorts','Graphite eyes'];
        assert.deepEqual(shot.surfaces.map(s => s.material),expected);
        const files = [];
        for (const [i,{material,vertices,bytes}] of shot.surfaces.entries()) {
          const raw = Buffer.from(bytes,'base64');
          assert.equal(raw.length,12*vertices);
          const hash = digest(raw);
          if (id === 'before') reference.push({hash,model});
          else {
            if (!i) assert.equal(hash,reference[frame].hash,'Wrist benchmark moved');
            const file = (id === 'gray' ? 'gray-surface-' : 'surface-') + frame + '-' + i + '.f32';
            await writeFile(join(out,file),raw,{flag:'wx'});
            files.push({file,hash,vertices,material});
          }
        }
        if (id === 'gray') report.graphite.push({frame,seconds:time,model,files});
        if (id === current) {
          assert.equal(files[3].hash,report.graphite[frame].files[1].hash,'Graphite eyes moved');
          report.surfaces.push({frame,seconds:time,model,revision:shot.revision,
            before:reference[frame],files});
        }
      }
      if (!pixels) return;
      const file = study ? [study,view,width,String(frame).padStart(3,'0')].join('-')+'.png' :
        frame == null ? id + '-' + key + '-' + width + '.png' :
        view + '-frame-' + String(frame).padStart(3,'0') + '.png';
      const data = Buffer.from(shot.pixels,'base64');
      assert.equal(data.readUInt32BE(16),width);
      assert.equal(data.readUInt32BE(20),width);
      await writeFile(join(out,file),data,{flag:'wx'});
      const entry = {file,view,time,model,camera:pose.camera,target:pose.target,sha256:digest(data)};
      if (study) info.prints.push({...entry,study});
      else info.captures.push(entry);
      return entry.sha256;
    };
    for (const id of modes) {
      if (id !== current) await pick(id);
      const views = ['front','rear','side','three','left','right'];
      if (id === 'clothed') views.push('chest','back-print');
      assert.equal(await page.locator('#athlete-cameras [data-print]:visible').count(),id === 'clothed' ? 2 : 0);
      if (id === 'gray') assert.equal((await seek(0)).focus,'rear');
      for (const view of views) {
        await seek(0);
        await camera(view);
        for (const time of [0,1.25,2,2.75,4]) await capture(id,view,time);
        if (view === 'chest' || view === 'back-print') {
          await seek(.721);
          const {model,...scrubbed} = await seek(1.25);
          assert.deepEqual(scrubbed,poses.get(view + '-1.25'));
          await seek(4);
        }
      }
    }
    if (width === 960 && process.argv.includes('--loop')) {
      report.surfaces = [];
      await camera('front');
      assert.equal(await mode.inputValue(),'before');
      for (let i=0;i<=96;i++) await capture('before','front',i/24,i);
      await pick('gray');
      report.graphite = [];
      for (let i=0;i<=96;i++) await capture('gray','front',i/24,i);
      assert.equal(report.graphite.length,97);
      await pick(current);
      for (const view of ['front','side','three','rear','chest','back-print']) {
        await camera(view);
        for (let i=0;i<=96;i++) await capture(current,view,i/24,i);
      }
      assert.equal(report.surfaces.length,97);
    }
    if (process.argv.includes('--prints')) {
      info.prints = [];
      await pick(current);
      // The regular loop already records these at 960.
      if (width===320 || !process.argv.includes('--loop')) {
        for (const view of ['front','rear','chest','back-print']) {
          await camera(view);
          for (let i=0;i<=96;i++) await capture(current,view,i/24,i,'normal');
        }
      }
      await camera('chest');
      await zoom.click();
      for (const view of ['chest','back-print']) {
        await camera(view);
        assert.equal(await inspector.isVisible(),true);
        assert.equal(await zoom.getAttribute('aria-pressed'),'true');
        assert.equal(await page.locator('#athlete-swatches span').count(),view==='chest'?2:3);
        let lit;
        for (const study of ['detail','albedo']) {
          if (study==='albedo') await flat.click();
          const frames = [];
          for (let i=0;i<=96;i++) frames.push(await capture(current,view,i/24,i,study));
          assert.equal(frames[96],frames[0]);
          if (study==='detail') lit = frames;
          else assert.ok(frames.every((hash,i) => hash !== lit[i]),'Lighting control did not change the shirt');
          await seek(.721);
          const {model,...scrubbed} = await seek(1.25);
          assert.deepEqual(scrubbed,poses.get('detail-'+view+'-1.25'));
          if (study==='albedo') await flat.click();
        }
      }
      await flat.click();
      await pick('gray');
      assert.ok(await inspector.isHidden());
      assert.equal((await seek(2)).focus,'rear');
      await pick(current);
      await camera('back-print');
      for (const button of [zoom,flat]) assert.equal(await button.getAttribute('aria-pressed'),'false');
    }
    await camera('front');
    await pick(current);
    await page.locator('#athlete-phase').selectOption('48');
    const clock = () => page.evaluate(() => window.athleteReview.snapshot().time);
    assert.equal(await clock(),2);
    await page.locator('#athlete-prev').click();
    assert.equal(await clock(),47/24);
    await seek(1.987);
    await page.locator('#athlete-next').click();
    assert.equal(await clock(),2);
    const live = () => page.evaluate(() => ({...window.live}));
    info.baseline = await live();
    for (let i=0;i<4;i++) {
      await pick('before');
      await pick(current);
      info.cycles.push(await live());
      assert.deepEqual(info.cycles.at(-1),info.baseline);
    }
    // Alter one decoded float after the GLB passed its byte check. A failed
    // overlay must retain the previous dressed pose and release both maps.
    const prior = await page.evaluate(()=>athleteReview.snapshot());
    await page.evaluate(async()=>{
      const {BufferGeometry} = await import('three');
      const proto = BufferGeometry.prototype;
      const original = proto.setAttribute;
      proto.setAttribute = function(name, attribute) {
        if (name==='_muscle_heat') {
          proto.setAttribute = original;
          attribute.setX(0,0);
        }
        return original.call(this,name,attribute);
      };
    });
    await mode.selectOption('muscle');
    await page.locator('#athlete-status').filter({hasText:'changed muscle overlay'}).waitFor();
    info.refusedOverlay = await page.innerText('#athlete-status');
    assert.match(info.refusedOverlay,/NOT VERIFIED/);
    assert.equal(await mode.inputValue(),current);
    assert.equal(await mode.locator('option[value="muscle"]').count(),0);
    assert.deepEqual(await page.evaluate(()=>athleteReview.snapshot()),prior);
    assert.deepEqual(await live(),info.baseline);
    await seek(3.85);
    await page.locator('#athlete-play').click();
    await page.waitForFunction(() => window.athleteReview.snapshot().time < 1);
    await page.locator('#athlete-play').click();
    info.loopTime = (await page.evaluate(() => window.athleteReview.snapshot())).time;
    const bad = '**/wrist-supported.glb';
    await page.route(bad,async route => {
      const response = await route.fetch();
      const body = await response.body();
      body[200] ^= 1;
      await route.fulfill({response,body});
    });
    await mode.selectOption('before');
    await page.waitForFunction(() => document.querySelector('#athlete-status').textContent.includes('NOT VERIFIED'));
    assert.equal(await mode.inputValue(),current);
    assert.deepEqual(await live(), info.baseline);
    assert.equal(await mode.locator('option[value="before"]').count(),0);
    await page.unroute(bad);
    await page.locator('#athlete-retry').click();
    await ready(current);
    await pick('before');
    const resume = await holdImage(page, () => mode.selectOption(current));
    info.teardown = await checkTeardown(page, resume);
    await page.close();
    const offline = await browser.newPage({viewport:{width,height:1060}});
    offline.on('pageerror', error => report.errors.push(error.message));
    await offline.route('**/apparel.glb', r => r.fulfill({status:404}));
    await offline.goto(origin + route.replace('?athlete','?athlete=back-print'));
    await offline.locator('#athlete-fallback').waitFor();
    assert.equal(await offline.locator('#athlete-mode option[value="clothed"], #athlete-view canvas').count(),0);
    await offline.locator('#athlete-fallback').click();
    await offline.waitForFunction(() => window.athleteReview?.snapshot().model);
    assert.equal(await offline.locator('#athlete-mode').inputValue(),'gray');
    assert.equal(await offline.locator('#athlete-cameras [data-print]:visible').count(),0);
    assert.equal((await offline.evaluate(() => window.athleteReview.snapshot())).focus,'rear');
    for (const id of ['farmers-carry-two-dumbbells','standing-single-arm-dumbbell-supinated-biceps-curl','high-bar-barbell-back-squat']) {
      await offline.locator('#variations button[value="'+id+'"]').click();
      assert.ok(await offline.locator('#athlete').isHidden());
      assert.equal(await offline.locator('#athlete-view canvas').count(),0);
      assert.equal(await offline.locator('#generate').isVisible(),id==='farmers-carry-two-dumbbells');
    }
    info.fallback = 'Explicit technical skin. Missing apparel hidden. Other exercises unchanged.';
    await offline.unroute('**/apparel.glb');
    await offline.goto(origin + route.replace('?athlete','?athlete=side&frame=48'));
    await offline.waitForFunction(() => window.athleteReview?.snapshot()?.time === 2);
    const pose = () => offline.evaluate(() => window.athleteReview.snapshot());
    const linked = await pose();
    assert.equal(linked.focus,'side');
    const surface = offline.locator('#athlete-view canvas');
    await interrupt(surface,false);
    assert.equal(await pose(),null);
    assert.ok(await offline.locator('#athlete-tools').isHidden());
    assert.ok(await offline.locator('#athlete-transport').isHidden());
    await interrupt(surface,true);
    assert.deepEqual(await pose(),linked);
    assert.ok(await offline.locator('#athlete-transport').isVisible());
    const selector = offline.locator('#athlete-mode');
    await selector.selectOption('gray');
    await offline.waitForFunction(() => !document.querySelector('#athlete-mode').disabled);
    const technical = await pose();
    assert.equal(technical.time,2);
    assert.deepEqual(technical.joints,linked.joints);
    await offline.route('**/apparel.glb', r => r.fulfill({status:200,body:'stale model'}));
    await selector.selectOption('clothed');
    await offline.waitForFunction(() => document.querySelector('#athlete-status').textContent.includes('NOT VERIFIED'));
    assert.deepEqual(await pose(),technical);
    assert.equal(await selector.inputValue(),'gray');
    assert.equal(await selector.locator('option[value="clothed"]').count(),0);
    info.recovery = {camera:linked.focus, seconds:linked.time, contextRestored:true, staleOutfitRemoved:true};
    await offline.close();
  }
});
