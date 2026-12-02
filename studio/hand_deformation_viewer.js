import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {correctiveWeights} from './hand_pose_driver.js';
import {ExactHandReference} from './hand_exact_reference.js';
const $=id=>document.getElementById(id),requestedRun=new URLSearchParams(location.search).get('run');
const currentRun='deform-contour-refine-01';
let run=requestedRun||currentRun,base,manifest,manifestHash,fallbackNote='';
const api=window.handLab={ready:false,error:null,time:0,loading:false,run};
const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
async function bytesAt(url,signal){const response=await fetch(url,{cache:'no-store',signal});if(!response.ok){const error=new Error(`HTTP ${response.status}: ${url}`);error.status=response.status;throw error;}return response.arrayBuffer();}
$('load').disabled=true;$('study').value=run;$('status').textContent='Loading study metadata…';
$('study').onchange=()=>{location.href='hand-deformation.html?run='+$('study').value;};
async function initialize(){
 if(!/^deform-[a-z0-9-]+$/.test(run))throw Error('Invalid lab run');
 let manifestBytes;
 try{manifestBytes=await bytesAt(`../outputs/hand-capabilities/${run}/manifest.json`);}
 catch(error){if(requestedRun||![404,410].includes(error.status))throw error;run='deform-02';fallbackNote='Current local comparison is not installed. Showing the historical deform-02 study. ';manifestBytes=await bytesAt(`../outputs/hand-capabilities/${run}/manifest.json`);}
 base=`../outputs/hand-capabilities/${run}/`;manifestHash=await hash(manifestBytes);
 try{manifest=JSON.parse(new TextDecoder().decode(manifestBytes));}catch{throw Error('Invalid JSON in '+base+'manifest.json');}
 if(!Array.isArray(manifest.cases)||!manifest.cases.length||new Set(manifest.cases.map(r=>r.id)).size!==manifest.cases.length||manifest.cases.some(r=>!/^[-a-z0-9]+\.glb$/.test(r.glb)))throw Error('Invalid lab manifest');
 api.run=run;if(![...$('study').options].some(o=>o.value===run))$('study').add(new Option('Historical study · '+run,run));$('study').value=run;
 let validation=null;try{const r=await fetch(base+'lab-validation.json',{cache:'no-store'});if(r.ok){const v=await r.json();if(v.schema==='hand-lab-validation/1'&&v.manifest_sha256===manifestHash&&Array.isArray(v.cases)&&new Set(v.cases.map(c=>c.id)).size===v.cases.length)validation=v;}}catch{}
if(manifest.cases.some(x=>x.id==='pip-centred-wide-dqs')){$('variant').replaceChildren(new Option('Centred middle PIP + wider weights + DQS','centred-wide-dqs'),new Option('Transfer to all PIPs — rejected','hand-wide-dqs'));}
if(manifest.reusable){$('variant').replaceChildren(new Option('Reusable compact corrective library','compact'));$('motion').append(new Option('Held-out asynchronous motion','heldout'));$('live-controls').hidden=false;$('motion').querySelector('[value=full]').textContent='Distinct-finger fist candidate — unapproved';const videoLink=document.querySelector('a[href*="deform-02/capture-reviewed"]');if(videoLink)videoLink.href=`../outputs/hand-capabilities/${run}/capture-reviewed/preview.html`;const noteLink=document.querySelector('a[href*="HAND_DEFORMATION_REVIEW"]');if(noteLink)noteLink.href='../docs/HAND_REUSABLE_REVIEW.md';}
let livePose={},live=false;
let referenceValidation=null;
if(manifest.reference_study){
 try{const response=await fetch(base+'reference-validation.json');if(response.ok){const v=await response.json();if(v.schema==='hand-reference-validation/1'&&v.manifest_sha256===manifestHash&&Array.isArray(v.cases)&&new Set(v.cases.map(c=>c.id)).size===v.cases.length)referenceValidation=v;}}catch{}
 $('study').value=run;
 $('motion').querySelector('[value=pip]').remove();$('motion').value='full';
 $('variant').replaceChildren(new Option('Wider linear transitions — exact reference','compact'));
 $('exact').checked=true;$('exact').disabled=true;$('correctives').disabled=true;
 $('left').querySelector('h2').textContent='Previous exact reference';$('right').querySelector('h2').textContent='Candidate exact reference';
 const noteLink=document.querySelector('a[href*="HAND_REUSABLE_REVIEW"]');if(noteLink)noteLink.href='../docs/HAND_REFERENCE_CONTOURS_REVIEW.md';
 const previewLink=document.querySelector('a[href*="capture-reviewed/preview.html"]');if(previewLink)previewLink.href=`../outputs/hand-capabilities/${run}/capture-complete/preview.html`;
}
const slots=[],loader=new GLTFLoader();let frame=null,last=0,serial=0,synchronizing=false,view='three',disposed=false,controller=null;
const oppositionReview=manifest.diagnostic_study?.opposition_review===true;
const independentFist=manifest.diagnostic_study?.independent_fist===true;
if(manifest.web_study){
 if(![...$('study').options].some(o=>o.value===run))$('study').add(new Option('MCP / palm-web isolation',run));$('study').value=run;
 $('motion').replaceChildren(...[['open','Neutral'],['index','Index MCP60'],['middle','Middle MCP60'],['both','Both MCP60'],['pipdip','Middle PIP84 / DIP49'],['full','Fist endpoint']].map(([v,n])=>new Option(n,v)));$('motion').value='middle';
 $('variant').replaceChildren(new Option('Middle MCP native-X hypothesis','native'));
 $('left').querySelector('h2').textContent='Current exact surface';$('right').querySelector('h2').textContent='Middle MCP axis candidate';
 document.querySelector('h1').nextElementSibling.textContent='Static diagnostic poses with portable skin + morph surfaces. Only the middle MCP axis changes. Anatomy and natural fist remain unapproved.';
 const panel=document.querySelector('[data-view=palm]').parentElement;
 const detailViews=oppositionReview||independentFist
  ? [['front','Knuckle front'],['thumb','Thumb opposition'],['thumb-web','Thumb web'],['pads','Finger pads']]
  : [['web','Web close-up']];
 for(const [v,n] of [...detailViews,['forearm','Hand and forearm']]){const button=document.createElement('button');button.dataset.view=v;button.textContent=n;panel.append(button);}
 const label=document.createElement('label');label.innerHTML='<input type="checkbox" id="witness" checked>Witness edge 38395–47559';panel.append(label);
 if(oppositionReview||independentFist){label.hidden=true;$('witness').checked=false;}
 $('witness').onchange=()=>slots.forEach(render);
 const silhouette=document.createElement('label');silhouette.innerHTML='<input type="checkbox" id="silhouette">Silhouette';panel.append(silhouette);
 $('silhouette').onchange=()=>slots.forEach(s=>{if(!s.silhouetteMaterial)s.silhouetteMaterial=new THREE.MeshBasicMaterial({color:0x000000});s.scene.overrideMaterial=$('silhouette').checked?s.silhouetteMaterial:s.comparisonMaterial;s.scene.background.set($('silhouette').checked?'#ffffff':'#121b26');render(s);});
 document.querySelector('a[href*="HAND_DEFORMATION_REVIEW"]').href='../docs/HAND_MCP_WEB_REVIEW.md';
 const reviewLink=document.querySelector('a[href*="capture-reviewed/preview"]');
 reviewLink.hidden=oppositionReview&&manifest.diagnostic_study.default_pose==='isolation';
 reviewLink.textContent=oppositionReview?'320-pixel Quick Peek':'MCP comparison gallery';
 reviewLink.href=base+(oppositionReview?'capture-complete/preview.html':'capture-complete/review.html');
 if(independentFist){
  reviewLink.textContent='Matched render gallery';
  reviewLink.href=base+'capture/review.html';
  $('motion').labels[0].firstChild.textContent='Pose ';
  $('load').textContent='Load pose';
  for(const id of ['overlay','edges','skeleton','speed','time'])$(id).closest('label').style.display='none';
  for(const id of ['play','back','next','seconds'])$(id).hidden=true;
  document.querySelectorAll('[data-view="joint"],[data-view="context"]').forEach(button=>button.hidden=true);
  document.querySelector('a[href*="deform-reference02/review.html"]').hidden=true;
  $('status').previousElementSibling.hidden=true;
 }
 for(const id of ['play','back','next','speed','time'])$(id).disabled=true;
}
if(manifest.diagnostic_study){
 const d=manifest.diagnostic_study;
 $('study').selectedOptions[0].textContent=(run===currentRun?'Current · ':'')+d.title;document.querySelector('h1').textContent=d.title;
 document.querySelector('h1').nextElementSibling.textContent=d.description;
 $('motion').replaceChildren(...d.pose_options.map(([v,n])=>new Option(n,v)));$('motion').value=d.default_pose;
 $('variant').selectedOptions[0].textContent=d.candidate_label;
 $('left').querySelector('h2').textContent=d.baseline_label;$('right').querySelector('h2').textContent=d.candidate_label;
 const link=document.querySelector('a[href*=HAND_MCP_WEB_REVIEW]');if(link)link.href=d.report;
}
for(const id of ['left','right']){
 const host=$(id).querySelector('.surface'),renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setPixelRatio(1);renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.9;host.prepend(renderer.domElement);
 const scene=new THREE.Scene();scene.background=new THREE.Color('#121b26');scene.add(new THREE.HemisphereLight(0xe8efff,0x34302a,2));for(const [p,i] of [[[3,5,4],2.7],[[-3,2,-3],1.3]]){const l=new THREE.DirectionalLight(0xffffff,i);l.position.set(...p);scene.add(l);}
 const camera=new THREE.PerspectiveCamera(35,1,.005,30),orbit=new OrbitControls(camera,renderer.domElement);orbit.minDistance=.035;orbit.maxDistance=5;
 const comparisonMaterial=independentFist?new THREE.MeshStandardMaterial({color:0xd6d6d6,roughness:.85}):null;
 scene.overrideMaterial=comparisonMaterial;
 const slot={id,host,renderer,scene,camera,orbit,comparisonMaterial,asset:null,mixer:null,mesh:null,skeleton:null,lines:null,row:null};slots.push(slot);
 orbit.addEventListener('change',()=>{if(synchronizing)return;synchronizing=true;for(const s of slots){if(s!==slot){s.camera.position.copy(camera.position);s.camera.up.copy(camera.up);s.orbit.target.copy(orbit.target);s.orbit.update();}render(s);}synchronizing=false;});
}
function render(s){if(disposed)return;if(s.reference?.object.visible){const m=s.reference.material;m.wireframe=$('wireframe').checked;m.vertexColors=s.mesh.material.vertexColors;m.color.copy(s.mesh.material.color);if(s.mesh.geometry.attributes.color)s.reference.geometry.setAttribute('color',s.mesh.geometry.attributes.color);m.needsUpdate=true;}s.renderer.render(s.scene,s.camera);
 if(manifest.web_study){
  if(!s.annotation){s.annotation=document.createElementNS('http://www.w3.org/2000/svg','svg');s.annotation.setAttribute('viewBox','0 0 1000 1000');Object.assign(s.annotation.style,{position:'absolute',inset:'0',width:'100%',height:'100%',pointerEvents:'none'});s.host.append(s.annotation);}
  s.annotation.replaceChildren();if(!api.ready||!s.mesh||!$('witness').checked)return;
  const positions=points(s,[38395,47559]).map(p=>new THREE.Vector3().fromArray(p).project(s.camera));
  if(positions.some(p=>p.z< -1||p.z>1))return;
  const a=positions.map(p=>[(p.x*.5+.5)*1000,(-p.y*.5+.5)*1000]);
  s.annotation.innerHTML=`<line x1="${a[0][0]}" y1="${a[0][1]}" x2="${a[1][0]}" y2="${a[1][1]}" stroke="#ff7b5e" stroke-width="4"/><circle cx="${a[0][0]}" cy="${a[0][1]}" r="8" fill="none" stroke="#ffdb77" stroke-width="3"/><text x="20" y="35" fill="#ffdb77" font-size="20">38395–47559 · projected witness (may be occluded)</text>`;
 }
}
function resize(){if(disposed)return;for(const s of slots){const n=s.host.clientWidth||960;s.renderer.setSize(n,n,false);s.camera.aspect=1;s.camera.updateProjectionMatrix();render(s);}}
function disposeAsset(asset){const geometries=new Set(),materials=new Set(),textures=new Set(),skeletons=new Set();asset.scene.traverse(n=>{if(n.geometry)geometries.add(n.geometry);if(n.skeleton)skeletons.add(n.skeleton);for(const m of Array.isArray(n.material)?n.material:n.material?[n.material]:[]){materials.add(m);Object.values(m).forEach(v=>{if(v?.isTexture)textures.add(v);});}});geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());textures.forEach(t=>t.dispose());skeletons.forEach(x=>x.dispose());}
function release(s){s.reference?.dispose();s.reference=null;if(s.mixer){s.mixer.stopAllAction();s.mixer.uncacheRoot(s.asset.scene);}if(s.asset){s.scene.remove(s.asset.scene);disposeAsset(s.asset);}for(const n of [s.lines,s.skeleton])if(n){s.scene.remove(n);n.geometry.dispose();n.material.dispose();}s.asset=s.mesh=s.mixer=s.skeleton=s.lines=s.row=s.driver=null;s.actions=[];s.validationText=s.referenceValidationText=null;s.annotation?.replaceChildren();s.host.querySelector('.mark').textContent='';$(s.id).querySelector('.result').textContent='No comparison loaded.';}
function controlsState(){const ready=api.ready&&!api.loading&&!disposed;$('load').disabled=api.loading||disposed;for(const id of ['motion','variant'])$(id).disabled=api.loading||disposed;const animated=!manifest.web_study||!!manifest.diagnostic_study&&slots.every(s=>s.row?.animation?.loop);for(const id of ['play','back','next','speed','time'])$(id).disabled=!ready||!animated;for(const id of ['overlay','edges','skeleton','digit','mcp','pip','dip','preset','wireframe'])$(id).disabled=!ready;for(const id of ['correctives','exact'])$(id).disabled=!ready||!!manifest.reference_study;document.querySelectorAll('[data-view]').forEach(button=>button.disabled=!ready);}
function clearPair(){slots.forEach(s=>{release(s);if(!disposed)render(s);});api.time=0;$('time').value=0;$('seconds').value='0.00s';}
function stop(){if(frame!==null)cancelAnimationFrame(frame);frame=null;$('play').textContent='Play';}
async function select(){if(api.loading||disposed)return false;api.loading=true;api.error=null;api.ready=false;live=false;livePose={};controller=new AbortController();const token=++serial;const names=[$('motion').value+'-original',$('motion').value+'-'+$('variant').value];stop();clearPair();controlsState();$('status').textContent='Loading comparison…';try{
 for(let k=0;k<2;k++){const s=slots[k];const row=manifest.cases.find(x=>x.id===names[k]);if(!row)throw Error('Comparison case missing: '+names[k]);const bytes=await bytesAt(base+row.glb,controller.signal);if(await hash(bytes)!==row.sha256)throw Error('GLB hash mismatch');const asset=await loader.parseAsync(bytes,base);if(disposed||token!==serial){disposeAsset(asset);return false;}s.row=row;s.asset=asset;asset.scene.visible=false;s.scene.add(asset.scene);s.mixer=new THREE.AnimationMixer(asset.scene);s.actions=[];for(const clip of asset.animations){const a=s.mixer.clipAction(clip);a.setLoop(THREE.LoopOnce,1);a.clampWhenFinished=true;a.play();s.actions.push(a);}
 const staticSurface=independentFist&&row.static_surface===true;
 asset.scene.traverse(node=>{if(staticSurface?node.isMesh&&!node.isSkinnedMesh:node.isSkinnedMesh)s.mesh=node;});
 if(!s.mesh)throw Error(staticSurface?'Missing static hand surface':'Missing MPFB skin');
 if(!independentFist){s.skeleton=new THREE.SkeletonHelper(asset.scene);s.skeleton.visible=false;s.scene.add(s.skeleton);prepare(s);}
 if(manifest.reusable){if(!/^driver-[a-z]+\.json$/.test(row.driver))throw Error('Invalid driver path');const bytes=await bytesAt(base+row.driver,controller.signal);if(disposed||token!==serial)return false;if(await hash(bytes)!==row.driver_sha256)throw Error('Driver hash mismatch');s.driver=JSON.parse(new TextDecoder().decode(bytes));if(s.driver.library_sha256!==row.library_sha256)throw Error('Driver library mismatch');}
 if(row.reference){if(!/^reference-[a-z]+\.json$/.test(row.reference))throw Error('Invalid reference path');const bytes=await bytesAt(base+row.reference,controller.signal);if(disposed||token!==serial)return false;if(await hash(bytes)!==row.reference_sha256)throw Error('Reference hash mismatch');const data=JSON.parse(new TextDecoder().decode(bytes));if(data.library_sha256!==row.library_sha256)throw Error('Reference library mismatch');s.reference=new ExactHandReference(s.mesh,data);s.scene.add(s.reference.object);}
 const v=validation?.cases?.find(x=>x.id===row.id&&x.sha256===row.sha256&&typeof x.technical_pass==='boolean'&&Number.isFinite(x.minimum_edge));const rv=referenceValidation?.cases?.find(x=>x.id===row.id&&x.glb_sha256===row.sha256&&x.reference_sha256===row.reference_sha256&&typeof x.technical_pass==='boolean'&&Number.isFinite(x.minimum_edge));s.referenceValidationText=rv?`Exact reference ${rv.technical_pass?'PASS within sampled clip scope':'FAIL'} \u00b7 minimum edge ${rv.minimum_edge.toFixed(3)}\u00d7 \u00b7 Human PENDING`:'Exact reference validation missing/stale; no acceptance claim';
 s.validationText=v?`Technical ${v.technical_pass?'PASS within measured scope':'FAIL'} · minimum edge ${v.minimum_edge.toFixed(3)}× · Human PENDING`:'Validation missing, stale or invalid; no acceptance claim';
 }if(disposed||token!==serial)return false;for(const s of slots){s.asset.scene.visible=true;s.host.querySelector('.mark').textContent=s.row.id+' · EXPERIMENTAL · HUMAN PENDING';$(s.id).querySelector('.result').textContent=s.validationText;}api.ready=true;seek(0);cameraView(view);resize();
 const diagnostic=manifest.diagnostic_study;
 const animated=diagnostic&&slots.every(s=>s.row.animation?.loop);
 if(diagnostic)for(const id of ['play','back','next','speed','time'])$(id).disabled=!animated;
 if(independentFist){
  $('status').textContent='Matched static poses. Compare thumb placement and finger shape from both sides.';
 }else if(oppositionReview){
  $('status').textContent=animated
   ? 'Six-second bare-hand comparison. Play or scrub to inspect the thumb and finger motion.'
   : 'Matched static poses for close inspection.';
 }else if(animated){
  $('status').textContent='Experimental portable path bake. Scrub or play the open/close cycle. Approximation, deformation and anatomical review have separate results.';
 }else $('status').textContent=manifest.web_study?'Static exact surface exports. No trajectory interpolation claim. Witness marker is projected through the surface; hide it for unobstructed review.':manifest.reference_study?'Exact CPU reference comparison. Skeleton GLB alone does not contain this surface; no corrective library was refitted.':manifest.reusable?'Loaded fixed corrective library. Live pose controls are development-only and unapproved; exported playback uses standard glTF channels.':'Loaded. Visual assessment remains separate from numerical tests.';
 if(manifest.reusable){$('digit').replaceChildren(...slots[1].driver.models.filter(m=>m.digit).map(m=>new Option(['','','Index','Middle','Ring','Pinky'][m.digit],m.digit)));$('asset-size').textContent=slots.map(s=>s.row.id+': '+(s.asset.parser.json.buffers[0].byteLength/1e6).toFixed(2)+' MB binary').join(' · ');for(const id of ['mcp','pip','dip'])$(id).value=0;}
 return true;
 }catch(error){if(!disposed){clearPair();api.ready=false;api.error=error.message;$('status').textContent='FAILED: '+error.message;}if(!disposed)throw error;return false;}finally{api.loading=false;controller=null;controlsState();}
}
function prepare(s){const g=s.mesh.geometry,p=g.attributes.position,index=g.index.array,j=g.attributes.skinIndex,w=g.attributes.skinWeight,names=s.mesh.skeleton.bones.map(b=>b.userData.name||b.name);s.pip=names.findIndex(n=>/^finger3-2[.]?L$/.test(n));s.hand=new Uint8Array(p.count);s.weights=new Float32Array(p.count);for(let i=0;i<p.count;i++){let mass=0;for(let k=0;k<4;k++){const id=j.array[i*4+k],weight=w.array[i*4+k];if(/(finger|wrist|metacarpal).*L$/.test(names[id]))mass+=weight;if(id===s.pip)s.weights[i]+=weight;}s.hand[i]=mass>.5;}
 const seen=new Set();s.edges=[];const a=new THREE.Vector3(),b=new THREE.Vector3();for(let i=0;i<index.length;i+=3)for(const [u,v]of [[index[i],index[i+1]],[index[i+1],index[i+2]],[index[i+2],index[i]]]){if(!s.hand[u]||!s.hand[v])continue;const key=Math.min(u,v)+':'+Math.max(u,v);if(seen.has(key))continue;seen.add(key);a.fromBufferAttribute(p,u);b.fromBufferAttribute(p,v);const length=a.distanceTo(b);if(length>=.0005)s.edges.push([u,v,length]);}
 s.originalColor=s.mesh.material.color.clone();const original=s.mesh.material;s.mesh.material=original.clone();original.dispose();s.mesh.material.vertexColors=false;
}
function points(s,indices){s.asset.scene.updateMatrixWorld(true);s.mesh.skeleton?.update();const v=new THREE.Vector3();if(s.reference?.object.visible)return indices.map(i=>v.fromBufferAttribute(s.reference.geometry.attributes.position,i).toArray());return indices.map(i=>s.mesh.getVertexPosition(i,v).applyMatrix4(s.mesh.matrixWorld).toArray());}
function exact(s){if(!s.reference)return;const enabled=$('exact').checked;s.mesh.visible=!enabled;s.reference.object.visible=enabled;if(enabled)s.reference.update();s.host.querySelector('.mark').textContent=(manifest.reference_study?s.row.name:s.row.id)+(enabled?' · EXACT DQS REFERENCE · DEVELOPMENT ONLY':' · COMPACT GLTF')+' · HUMAN PENDING';$(s.id).querySelector('.result').textContent=enabled?(manifest.reference_study?(live?'Live exact-reference pose \u00b7 NOT VALIDATED \u00b7 Human PENDING':s.referenceValidationText):'Exact reference has separate validation; no anatomical acceptance claim'):s.validationText;}
function overlay(s){if(s.lines){s.scene.remove(s.lines);s.lines.geometry.dispose();s.lines.material.dispose();s.lines=null;}s.skeleton.visible=$('skeleton').checked;const mode=$('overlay').value,show=$('edges').checked,g=s.mesh.geometry;if(mode==='none'&&!show){s.mesh.material.vertexColors=false;s.mesh.material.color.copy(s.originalColor);s.mesh.material.needsUpdate=true;return;}
 const colors=new Float32Array(g.attributes.position.count*3);colors.fill(.65);const values=new Float32Array(s.hand.length);values.fill(1);const lines=[];
 if(mode==='strain'||show){const ids=Array.from(s.hand.keys()).filter(i=>s.hand[i]),p=points(s,ids),by=new Map(ids.map((i,k)=>[i,p[k]]));for(const [a,b,l]of s.edges){const x=by.get(a),y=by.get(b),r=Math.hypot(...x.map((v,k)=>v-y[k]))/l;values[a]=Math.min(values[a],r);values[b]=Math.min(values[b],r);if(r<.5||r>2){values[a]=values[b]=0;if(show)lines.push(...x,...y);}}}
 const color=new THREE.Color();for(let i=0;i<s.hand.length;i++){if(!s.hand[i])continue;if(mode==='weight')color.setRGB(s.weights[i],.2+.65*s.weights[i],1-s.weights[i]);else color.set(values[i]<.5?0xff344f:values[i]<.65?0xffbc48:0x438fbb);colors.set(color.toArray(),i*3);}g.setAttribute('color',new THREE.BufferAttribute(colors,3));s.mesh.material.vertexColors=mode!=='none';s.mesh.material.color.set(mode==='none'?s.originalColor:0xffffff);s.mesh.material.needsUpdate=true;if(lines.length){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(lines,3));s.lines=new THREE.LineSegments(g,new THREE.LineBasicMaterial({color:0xff3853,depthTest:false}));s.lines.renderOrder=5;s.scene.add(s.lines);}}
function seek(t){if(disposed||!api.ready)return;const restore=live;live=false;api.time=Math.max(0,Math.min(6,t));for(const s of slots)if(s.mixer){
 if(restore){s.mixer.stopAllAction();if(s.driver)for(const bone of s.mesh.skeleton.bones){const entry=Object.entries(s.driver.bones).find(([n])=>n.replaceAll('.','')===(bone.userData.name||bone.name).replaceAll('.',''));if(entry)bone.quaternion.fromArray(entry[1].base);}for(const action of s.actions)action.reset().play();}
 for(const action of s.actions){action.paused=false;action.enabled=true;}
 s.mixer.setTime(independentFist?(s.row.static_time??0):api.time);
 s.asset.scene.updateMatrixWorld(true);
 if(!independentFist){exact(s);overlay(s);}
 render(s);
 }$('time').value=api.time;$('seconds').value=api.time.toFixed(2)+'s';}

function poseNow(pose){if(!manifest.reusable||!api.ready)throw Error('Reusable comparison not loaded');correctiveWeights(slots[1].driver,pose);stop();seek(0);live=true;livePose={...pose};
 for(const s of slots){for(const [name,definition]of Object.entries(s.driver.bones)){const bone=s.mesh.skeleton.bones.find(b=>(b.userData.name||b.name).replaceAll('.','')===name.replaceAll('.',''));if(!bone)throw Error('Missing live pose bone');bone.quaternion.fromArray(definition.base).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3().fromArray(definition.axis),THREE.MathUtils.degToRad(pose[name]??0)));}
  if(s.mesh.morphTargetInfluences){let w=correctiveWeights(s.driver,pose);if(s.row.morph_encoding==='positive-negative-pairs')w=[w[0],...w.slice(1).flatMap(v=>[Math.max(v,0),Math.max(-v,0)])];if(w.length!==s.mesh.morphTargetInfluences.length)throw Error('Corrective target count');s.mesh.morphTargetInfluences.splice(0,w.length,...w.map(v=>$('correctives').checked?v:0));}
  s.asset.scene.updateMatrixWorld(true);s.mesh.skeleton.update();exact(s);overlay(s);s.mesh.material.wireframe=$('wireframe').checked;render(s);}
 $('status').textContent='LIVE DEVELOPMENT POSE · inside construction bounds, anatomical/held-out acceptance is not implied · no shapes regenerated';
}
for(const id of ['mcp','pip','dip'])$(id).oninput=()=>{const digit=$('digit').value;['mcp','pip','dip'].forEach((name,i)=>livePose[`finger${digit}-${i+1}.L`]=Number($(name).value));poseNow(livePose);};
$('digit').onchange=()=>['mcp','pip','dip'].forEach((name,i)=>$(name).value=livePose[`finger${$('digit').value}-${i+1}.L`]??0);
$('correctives').onchange=()=>{if(api.ready)poseNow(livePose);};$('wireframe').onchange=()=>{for(const s of slots)if(s.mesh){s.mesh.material.wireframe=$('wireframe').checked;render(s);}};
$('exact').onchange=()=>{if(!api.ready)return;if(live)poseNow(livePose);else seek(api.time);$('status').textContent=$('exact').checked?'EXACT REFERENCE · development CPU DQS with expanded weights · not standard glTF playback · anatomy unapproved':'Compact standard glTF playback';};
$('preset').onchange=()=>{const kind=$('preset').value,pose={};for(const m of slots[1]?.driver?.models.filter(m=>m.digit)||[]){const angles=kind==='open'?[0,0,0]:kind==='hook'?[0,82.3,51.2]:kind==='heldout'?[27.4,81.5,36.8]:[54-(m.digit-2),78+(m.digit-2),42+(m.digit-2)*2];angles.forEach((a,i)=>pose[`finger${m.digit}-${i+1}.L`]=a);}poseNow(pose);$('digit').onchange();};
function cameraView(name){
 view=name;
 synchronizing=true;
 try {
  for(const s of slots){
   if(!s.row)continue;
   const frame=s.row.handFrame;
   const target=new THREE.Vector3().fromArray(s.row.focus);
   const normal=new THREE.Vector3().fromArray(frame.normal);
   const across=new THREE.Vector3().fromArray(frame.across);
   const long=new THREE.Vector3().fromArray(frame.longitudinal);
   let direction=normal.clone(), distance=.46;
   s.camera.up.copy(long);
   const review=s.row.oppositionViews?.[name];
   if(review){
    target.fromArray(review.target);
    direction.fromArray(review.direction);
    distance=review.distance;
   }else if(name==='dorsal')direction.negate();
   else if(name==='side')direction=across;
   else if(name==='three'||name==='joint'){
    direction.multiplyScalar(.8).addScaledVector(across,.6).addScaledVector(long,.25).normalize();
    if(name==='joint'){
     const original=slots[0], bone=original.mesh.skeleton.bones[original.pip];
     target.copy(bone.getWorldPosition(new THREE.Vector3()));
     distance=.12;
    }
   }else if(name==='web'&&s.row.webFocus){
    target.fromArray(s.row.webFocus);
    distance=.065;
    direction.multiplyScalar(.85).addScaledVector(across,.3).normalize();
   }else if(name==='forearm'){
    target.addScaledVector(long,-.06);
    distance=.68;
   }else if(name==='context'){
    target.set(0,.9,0);
    distance=3.6;
    direction.set(.75,.25,1).normalize();
    s.camera.up.set(0,1,0);
   }
   // Capture the hand at matched depth, leaving interactive orbit and zoom unrestricted.
   const clipped=review&&document.body.classList.contains('capture');
   s.camera.near=clipped?Math.max(.005,distance-.19):.005;
   s.camera.far=clipped?distance+.19:30;
   s.camera.updateProjectionMatrix();
   s.camera.position.copy(target).addScaledVector(direction,distance);
   s.orbit.target.copy(target);
   s.orbit.update();
   render(s);
  }
 }finally{synchronizing=false;}
}
function tick(now){seek((api.time+(now-last)/1000*Number($('speed').value))%6);last=now;frame=requestAnimationFrame(tick);}
const safe=fn=>async()=>{try{await fn();}catch(e){api.error=e.message;$('status').textContent='FAILED: '+e.message;stop();}};
$('load').onclick=safe(select);$('play').onclick=()=>{if(!api.ready)return;if(frame!==null)stop();else{last=performance.now();frame=requestAnimationFrame(tick);$('play').textContent='Pause';}};$('time').oninput=e=>{stop();seek(Number(e.target.value));};$('next').onclick=()=>{stop();seek(api.time+1/30);};$('back').onclick=()=>{stop();seek(api.time-1/30);};for(const id of ['overlay','edges','skeleton'])$(id).onchange=()=>{if(live)poseNow(livePose);else seek(api.time);};document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>cameraView(b.dataset.view));window.addEventListener('resize',resize);function dispose(){if(disposed)return;disposed=true;serial++;controller?.abort();stop();api.ready=false;clearPair();slots.forEach(s=>{s.orbit.dispose();s.silhouetteMaterial?.dispose();s.comparisonMaterial?.dispose();s.renderer.renderLists.dispose();s.renderer.dispose();});controlsState();}window.addEventListener('pagehide',dispose);window.addEventListener('pageshow',event=>{if(event.persisted&&disposed)location.reload();});
Object.assign(api,{select,seek,dispose,pose:poseNow,liveState:()=>({live,pose:livePose}),view:cameraView,points:(side,ids)=>points(slots[side],ids),resources:()=>slots.map(s=>({meshes:!!s.mesh,geometries:s.renderer.info.memory.geometries,textures:s.renderer.info.memory.textures,programs:s.renderer.info.programs.length,reference_ms:s.reference?.milliseconds??null,morph_cpu_bytes:s.mesh?Object.values(s.mesh.geometry.morphAttributes).flat().reduce((sum,a)=>sum+a.array.byteLength,0):0})),capture:(side,size=960)=>{document.body.classList.add('capture');slots.forEach((s,k)=>{$(s.id).classList.toggle('chosen',side===k);s.host.style.width=size+'px';s.host.style.height=size+'px';});resize();}});resize();
if(independentFist)api.cameras=()=>slots.map(({camera,orbit})=>({position:camera.position.toArray(),
 target:orbit.target.toArray(),up:camera.up.toArray(),fov:camera.fov,near:camera.near,far:camera.far}));
controlsState();$('status').textContent=fallbackNote+'Select Load comparison. Models are loaded on demand. Human approval remains pending.';
}
initialize().catch(error=>{api.ready=false;api.loading=false;api.error=error.message;$('status').textContent='FAILED: '+error.message+'. Choose an available study or reload after restoring the local outputs.';$('load').disabled=true;});
