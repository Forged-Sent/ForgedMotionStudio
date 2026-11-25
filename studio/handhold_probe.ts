/** Experimental adapter to unmodified MIT Handhold, kept outside the runtime. */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { AnimationMixer, CylinderGeometry, SphereGeometry, Matrix4, Vector3 } from '../work/hand-research/handhold/node_modules/three/build/three.module.js';
import { GLTFLoader } from '../work/hand-research/handhold/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import { bakeToTriMesh, subsetBaked } from '../work/hand-research/handhold/src/app/loaders';
import { analyzeHandMesh } from '../work/hand-research/handhold/src/core/hand/analyze';
import { locateHands } from '../work/hand-research/handhold/src/core/hand/locate';
import { onOwnSkeleton } from '../work/hand-research/handhold/src/app/ownSkeleton';
import { poseCharacter } from '../work/hand-research/handhold/src/app/characterRig';
import { createProceduralHand } from '../work/hand-research/handhold/src/core/sample/proceduralHand';
import { solveGrasp } from '../work/hand-research/handhold/src/core/grasp/solver';
import { GraspObject } from '../work/hand-research/handhold/src/core/grasp/object';
import { graspSpheres } from '../work/hand-research/handhold/src/core/grasp/pose';
import { poseMatrices } from '../work/hand-research/handhold/src/core/hand/model';

const sha=(b:Uint8Array)=>createHash('sha256').update(b).digest('hex');
function mesh(g:any){return {positions:new Float32Array(g.attributes.position.array),indices:new Uint32Array(g.index.array)};}
function jsonable(x:any):any {return ArrayBuffer.isView(x)?Array.from(x as any):x;}
async function loadNumerical(bytes:Buffer){
  const n=bytes.readUInt32LE(12),doc=JSON.parse(bytes.subarray(20,20+n).toString());
  doc.buffers[0].uri='data:application/octet-stream;base64,'+bytes.subarray(28+n).toString('base64');
  delete doc.images;delete doc.textures;delete doc.materials;
  for(const m of doc.meshes)for(const p of m.primitives)delete p.material;
  (globalThis as any).ProgressEvent ??= class {constructor(public type:string,public data:any){}};
  const gltf=await new GLTFLoader().parseAsync(JSON.stringify(doc),'');
  if(gltf.animations.length){const m=new AnimationMixer(gltf.scene);m.clipAction(gltf.animations[0]).play();m.setTime(0);}
  gltf.scene.updateMatrixWorld(true);return gltf;
}
export async function main(root:string,run:string,revision:string){
  if(!/^handhold-[a-z0-9-]+$/.test(run))throw Error('Invalid research run');
  const out=resolve(root,'outputs/hand-research',run);mkdirSync(out,{recursive:false});
  const report:any={schema:'handhold-feasibility/1',revision,approval:'UNAPPROVED',bilateral:'BLOCKED',cases:[],mpfb:{},source_hashes:{}};
  const write=()=>writeFileSync(resolve(out,'report.json'),JSON.stringify(report,(_,v)=>jsonable(v),2));
  const source='outputs/hand-capabilities/combined-bare/thumb-plane-m20.glb';
  const bytes=readFileSync(resolve(root,source));report.source_hashes[source]=sha(bytes);
  const jsonLength=bytes.readUInt32LE(12),doc=JSON.parse(bytes.subarray(20,20+jsonLength).toString());
  const bin=bytes.subarray(28+jsonLength);
  // Ignore materials only in this in-memory numerical load; original mesh, skin and file stay untouched.
  doc.buffers[0].uri='data:application/octet-stream;base64,'+bin.toString('base64');
  delete doc.images;delete doc.textures;delete doc.materials;
  for(const m of doc.meshes)for(const p of m.primitives)delete p.material;
  (globalThis as any).ProgressEvent ??= class {constructor(public type:string,public data:any){}};
  const loaded=await new GLTFLoader().parseAsync(JSON.stringify(doc),'');
  if(loaded.animations.length){const mixer=new AnimationMixer(loaded.scene);mixer.clipAction(loaded.animations[0]).play();mixer.setTime(0);}
  loaded.scene.updateMatrixWorld(true);
  const t=performance.now();const full=bakeToTriMesh(loaded.scene);
  try{
    const found=locateHands(full.mesh,{character:true});
    report.mpfb.locate={kind:found.kind,hands:found.hands.map(h=>({side:h.handedness,fingers:h.fingers,center:h.center,confidence:h.palmConfidence})),error:found.error};
    // Diagnose automatic mapping before permitting any pose write or retargeting.
    for(const h of found.hands.filter(h=>h.handedness==='left')){
      const baked=subsetBaked(full,h.keep),opts={flipPalm:h.flip};
      const own=onOwnSkeleton(loaded.scene,full,h.keep,baked,analyzeHandMesh(baked.mesh,opts),opts);
      const model=own.analysis.model;
      report.mpfb.mapping={pivots:own.pivots,handBone:own.char?.handBone.name,fingers:model.fingers.map(f=>({name:f.name,joints:f.joints.map(j=>model.joints[j].name)})),bones:own.char?.bones.map((b,i)=>({bone:b.name,joint:model.joints[own.char!.jointOf[i]].name})),warnings:own.analysis.warnings};
      if(!own.char)throw Error('No existing rig mapping');
      // The upstream attachment chose a metacarpal. Never use it as our wrist/attachment.
      report.mpfb.attachment_compatible=own.char.handBone.name==='wristL';
      for(const j of model.joints.filter(j=>j.name.startsWith('thumb')))for(const d of j.dofs)d.min=d.max=d.open=d.closed=0;
      const equipmentSource='outputs/hand-capabilities/combined-support/one-hand-support.glb';
      const equipmentBytes=readFileSync(resolve(root,equipmentSource));report.source_hashes[equipmentSource]=sha(equipmentBytes);
      const support=await loadNumerical(equipmentBytes),implement=support.scene.getObjectByName('Dumbbell');
      if(!implement)throw Error('Missing unchanged dumbbell');
      const eq=bakeToTriMesh(implement).mesh,object=new GraspObject(eq),start=performance.now();
      const grasps=await solveGrasp(model,object,{gripPoint:model.frame.origin,gripNormal:model.frame.normal,wrist:new Matrix4(),maxResults:1});
      report.mpfb.solve={elapsed_ms:performance.now()-start,solutions:grasps.length,fixed_wrist:true,fixed_thumb:true};
      if(grasps.length){
        const g=grasps[0];poseCharacter(own.char,model,g.angles);
        // Preserve all non-finger channels exactly, including validated thumb and palm rays.
        own.char.bones.forEach((b,i)=>{if(!/^finger[2-5]-[1-3]L$/.test(b.name)){b.quaternion.copy(own.char!.restLocal[i]);b.position.copy(own.char!.restPosition[i]);}});
        loaded.scene.updateMatrixWorld(true);
        const rotations=Object.fromEntries(own.char.bones.filter(b=>/^finger[2-5]-[1-3]L$/.test(b.name)).map(b=>[b.name.replace(/L$/,'.L'),b.quaternion.toArray()]));
        report.mpfb.solve.proxy={stable:g.stable,fingers:g.fingersTouching,thumb:g.thumbTouching,palm:g.palmTouching};
        writeFileSync(resolve(out,'mpfb-pose.json'),JSON.stringify({source,source_sha256:sha(bytes),rotations,scope:'Endpoint only. Original wrist, equipment and thumb fixed. Not approved.'},null,2));
        report.mpfb.solve.rotations=rotations;
        poseCharacter(own.char,model,null);
      }
    }
  }catch(e){report.mpfb.error=String(e);}
  report.mpfb.elapsed_ms=performance.now()-t;write();
  // Independent procedural control separates solver feasibility from MPFB skin quality.
  const generated=createProceduralHand(),analysis=analyzeHandMesh(generated.mesh),model=analysis.model;
  writeFileSync(resolve(out,'control-hand.json'),JSON.stringify({mesh:generated.mesh,skinIndices:analysis.skinIndices,skinWeights:analysis.skinWeights,model},(_,v)=>jsonable(v)));
  const specs:any[]=[];
  for(const diameter of [25,28,32,40,50,160]){
    const radius=diameter/2000,kind=diameter===160?'sphere':'cylinder';
    const geometry=kind==='sphere'?new SphereGeometry(radius,24,16):new CylinderGeometry(radius,radius,.3,32,4).rotateZ(Math.PI/2);
    specs.push({id:`${kind}-${diameter}`,diameter,tri:mesh(geometry),point:[0,radius,0],normal:[0,1,0]});geometry.dispose();
  }
  for(const [item,point,normal,label] of [
    ['dumbbell',[0,.017,0],[0,1,0],'dumbbell-shaft'],
    ['dumbbell',[.1255,0,0],[1,0,0],'dumbbell-head'],
    ['barbell',[-.25,.014,0],[0,1,0],'barbell'],
    ['kettlebell',[0,.076,0],[0,1,0],'kettlebell-handle'],
    ['kettlebell',[.076,0,0],[1,0,0],'kettlebell-horn']
  ] as const){
    const file=`outputs/equipment-library/${item}.glb`,bytes=readFileSync(resolve(root,file));report.source_hashes[file]=sha(bytes);
    const gltf=await loadNumerical(bytes);specs.push({id:label,tri:bakeToTriMesh(gltf.scene).mesh,point,normal,source:file});
  }
  for(const spec of specs){
    const {tri}=spec,object=new GraspObject(tri),start=performance.now();
    const grasps=await solveGrasp(model,object,{gripPoint:new Vector3(...spec.point),gripNormal:new Vector3(...spec.normal),maxResults:1});
    const g=grasps[0];
    const row:any={id:spec.id,diameter_mm:spec.diameter,source:spec.source,grip_point:spec.point,grip_normal:spec.normal,elapsed_ms:performance.now()-start,solutions:grasps.length,queries:object.queries};
    if(g){
      const spheres=graspSpheres(model,g);
      row.proxy={stable:g.stable,fingers:g.fingersTouching,thumb:g.thumbTouching,palm:g.palmTouching,segments:g.segmentsTouching,effort:g.effort,penetration_m:Math.max(0,...spheres.map(s=>s.radius-object.distance(s.center.x,s.center.y,s.center.z)))};
      row.angles=Array.from(g.angles);row.wrist=g.wrist.elements;
      const mats=poseMatrices(model,g.angles);row.jointMatrices=mats.map(m=>m.elements);
      row.contacts=g.contacts;row.skin_verified=false;row.motion_verified=false;
      writeFileSync(resolve(out,row.id+'.json'),JSON.stringify({mesh:tri,grasp:row},(_,v)=>jsonable(v)));
    }
    report.cases.push(row);write();
  }
  report.elapsed_note='Per-case wall times include synchronous geometry queries; no browser FPS or mobile claim';
  report.source_unchanged=sha(readFileSync(resolve(root,source)))===report.source_hashes[source];write();
}
