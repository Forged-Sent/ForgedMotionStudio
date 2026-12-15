// Matched garment close-ups. Load the unanimated skinned GLB before creating
// the mixer. Keep fixed cameras across revisions, including the old failures.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {studioJourney, trackResources} from './capture_evidence.mjs';
import {checkTeardown} from './preview_lifecycle_checks.mjs';

const models = {
  v16: 'ee38a48ad3036c3cd7331f117fb259f7f8d740a4b3a588418716ddd9f6610fbb',
  v15: 'e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd',
  v14: '4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6',
  v13: 'a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7',
  v12: 'e94448728781034c1e5de89a09b4119b9373ca981d831342e49ffe39a0d0b8ea',
  v11: '1d8627330bf8adf70d9ab67a2344f8258b0370d127474b6ce528b1d7fe5f7eaa'
};

// Targets in world metres for the standing, travel and bottom stations.
const views = {
  tee: {distance:1.36, targets:[[1.24,.03],[.98,-.05],[.83,-.10]]},
  shorts: {distance:1.02, targets:[[.85,.02],[.63,-.02],[.53,-.08]]}
};
const axes = {front:[0,0,1], rear:[0,0,-1], side:[1,0,0]};

await studioJourney(process.argv[2], async ({browser, origin, report, out}) => {
  report.assets = [];
  const reference = new Map();
  for (const [rev, sha] of Object.entries(models)) {
    const page = await browser.newPage({viewport:{width:960,height:960}});
    page.on('pageerror', e => report.errors.push(e.message));
    await page.addInitScript(trackResources);
    await page.goto(origin+'/studio/exercise_studio.html');
    const asset = await page.evaluate(async ({rev, sha}) => {
      const THREE = await import('three');
      const {sha256} = await import('./review/packet.js');
      const {parseAthleteModel,lightAthleteScene,releaseRenderer,releaseModel} =
        await import('./athlete_appearance.js');
      const raw = await (await fetch('/outputs/realistic-athlete/apparel-'+rev+'/apparel.glb')).arrayBuffer();
      if (await sha256(raw)!==sha) throw Error('Unexpected model '+rev);
      const model = await parseAthleteModel(raw);
      const meshes = new Map();
      model.scene.traverse(m => {
        if (!m.isMesh) return;
        if (!m.isSkinnedMesh || m.skeleton.bones.length!==163 || meshes.has(m.material.name))
          throw Error('Unexpected rig or mesh');
        meshes.set(m.material.name,m);
        m.frustumCulled = false;
        m.castShadow = m.receiveShadow = true;
      });
      const order = ['MPFB graphite v1','Training tee','Gym shorts','Graphite eyes'];
      if (meshes.size!==4 || model.animations.length!==1 || model.animations[0].duration!==4 ||
          order.some(name=>!meshes.has(name))) throw Error('Unexpected squat');
      const scene = new THREE.Scene();
      const renderer = new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
      lightAthleteScene(THREE,renderer,scene);
      scene.add(model.scene);
      const camera = new THREE.PerspectiveCamera(35,1,.05,30);
      let mixer;
      window.pose = async t => {
        if (t===null) {
          if (mixer) throw Error('Capture the A-pose before playback');
          // V12 defaulted to the first clothing morph on the bind rig.
          // Preserve that failing control exactly, including its weights.
          for (const [name,count] of [['Training tee',8],['Gym shorts',14]]) {
            const weights = meshes.get(name).morphTargetInfluences;
            if (weights.length!==count-(rev==='v11'?1:0) ||
                weights.some((v,i)=>v!==(rev==='v12' && i===0 ? 1 : 0)))
              throw Error('Unexpected default weights on '+name);
          }
        } else {
          if (!mixer) {
            mixer = new THREE.AnimationMixer(model.scene);
            const action = mixer.clipAction(model.animations[0]).setLoop(THREE.LoopOnce,1);
            action.clampWhenFinished = true;
            action.play();
          }
          mixer.setTime(t);
        }
        scene.updateMatrixWorld(true);
        return Promise.all(order.map(async name => {
          const m = meshes.get(name), point = new THREE.Vector3();
          const data = new Float32Array(3*m.geometry.attributes.position.count);
          for (let i=0;i<data.length/3;i++)
            m.getVertexPosition(i,point).applyMatrix4(m.matrixWorld).toArray(data,3*i);
          return sha256(data.buffer);
        }));
      };
      window.capture = ({position,target,size}) => {
        camera.position.set(...position);
        camera.lookAt(...target);
        renderer.setSize(size,size);
        renderer.render(scene,camera);
        if (renderer.getContext().isContextLost()) throw Error('Lost rendering context');
        return renderer.domElement.toDataURL().split(',')[1];
      };
      window.retire = () => { releaseModel(scene); releaseRenderer(renderer); };
      return {rev,sha,three:THREE.REVISION,order,fov:camera.fov,frames:[],stills:[]};
    }, {rev,sha});
    report.assets.push(asset);
    for (const t of [null,0,1.25,2,2.75,4]) {
      const hashes = await page.evaluate(t=>window.pose(t),t);
      if (!reference.has(t)) reference.set(t,hashes);
      for (const i of [0,3]) assert.equal(hashes[i],reference.get(t)[i]);
      if (t===4) assert.deepEqual(hashes,asset.frames.find(f=>f.t===0).hashes);
      if (t===0) assert.notEqual(hashes[0],asset.frames[0].hashes[0]);
      asset.frames.push({t,hashes});
      const station = t===2 ? 2 : (t===1.25 || t===2.75 ? 1 : 0);
      for (const [part,{distance,targets}] of Object.entries(views)) {
        const target = [0,...targets[station]];
        for (const [angle,axis] of Object.entries(axes)) {
          const position = axis.map((v,i)=>target[i]+v*distance);
          for (const size of [960,320]) {
            const args = {position,target,size};
            const png = Buffer.from(await page.evaluate(a=>window.capture(a),args),'base64');
            const name = [rev,t??'neutral',part,angle,size].join('-')+'.png';
            assert.equal(png.readUInt32BE(16),size);
            assert.equal(png.readUInt32BE(20),size);
            await writeFile(join(out,name),png,{flag:'wx'});
            asset.stills.push({name,t,part,angle,...args,sha:createHash('sha256').update(png).digest('hex')});
          }
        }
      }
    }
    await page.evaluate(()=>window.retire());
    asset.teardown = await checkTeardown(page);
    await page.close();
    console.log(rev,asset.stills.length);
  }
});
