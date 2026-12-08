// Bounded asset ownership: two cached assets, one serialized load, one active mixer.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const params=new URLSearchParams(location.search),capture=params.has('capture');
const output=params.has('baseline')?'baseline':params.get('output')||'library';
if(!['baseline','library'].includes(output))throw Error('Unknown equipment output');
const standalone=params.has('inspection');
const base=standalone?'../../outputs/equipment-inspection/dumbbell/'+encodeURIComponent(params.get('inspection'))+'/':
 `../../outputs/${output==='baseline'?'equipment-use':'equipment-library'}/`;
let delivery;
let selectedGrip=params.get('grip')||'shaft';
if(!['shaft','head-support'].includes(selectedGrip)||output==='baseline'&&selectedGrip!=='shaft')throw Error('Unknown grip for this output');
const demoBase=grip=>base+(grip==='head-support'?'head-support/final/':'');
const variations=new Map();
async function getVariation(grip){if(!variations.has(grip)){const response=await fetch(demoBase(grip)+'variation.json');if(!response.ok)throw Error('Variation metadata unavailable: '+grip);const value=await response.json();if(grip==='head-support'&&value.id!=='dumbbell-goblet-head-support')throw Error('Head-support variation identity mismatch');variations.set(grip,value);}return variations.get(grip);}
document.body.classList.toggle('capture',capture);document.body.classList.add('gallery');
const wrap=document.querySelector('#canvas-wrap'),api=window.equipment={ready:false,mode:'gallery'};
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:capture});renderer.setPixelRatio(1);wrap.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color(0x121b26);scene.add(new THREE.HemisphereLight(0xe2edff,0x36312b,2));
for(const [position,intensity] of [[[3,5,4],2.7],[[-3,2,-3],1.3]]){const light=new THREE.DirectionalLight(0xffffff,intensity);light.position.set(...position);scene.add(light);}
const grid=new THREE.GridHelper(4,24,0x536175,0x293649);scene.add(grid);grid.visible=false;
const camera=new THREE.PerspectiveCamera(35,1,.005,30),controls=new OrbitControls(camera,renderer.domElement);
controls.enableDamping=false;controls.addEventListener('change',()=>render());
const loader=new GLTFLoader(),cache=new Map(),CACHE_LIMIT=2,clock=new THREE.Clock();
let mode='gallery',model,mixer,actions=[],duration=0,start=0,phase=0,playing=false,catalog,variation,selectedId,staticPrototype=false;
let serial=0,pending=null,loading=false,disposed=false,currentKey=null,activeMixers=0,loads=0,evictions=0,staleDisposals=0;
const safeFile=name=>{if(typeof name!=='string'||!/^[a-zA-Z0-9_-]+\.(glb|png|webp|jpg)$/.test(name))throw Error('Invalid catalog filename');return name;};
function render(){if(disposed||mode==='gallery')return;scene.updateMatrixWorld(true);renderer.render(scene,camera);}
function resize(){if(mode==='gallery')return;const w=wrap.clientWidth,h=wrap.clientHeight;if(!w||!h)return;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();render();}
function pause(){playing=false;document.querySelector('#play').textContent='Play';}
function detach(){pause();if(mixer){mixer.stopAllAction();mixer.uncacheRoot(model);mixer=undefined;activeMixers--;}actions=[];if(model)scene.remove(model);model=undefined;currentKey=null;}
function disposeAsset(asset){const geometries=new Set(),materials=new Set(),textures=new Set(),skeletons=new Set();
 asset.scene.traverse(o=>{if(o.geometry)geometries.add(o.geometry);for(const material of (Array.isArray(o.material)?o.material:o.material?[o.material]:[])){materials.add(material);for(const value of Object.values(material))if(value?.isTexture)textures.add(value);}if(o.skeleton)skeletons.add(o.skeleton);});
 skeletons.forEach(s=>s.dispose());geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());textures.forEach(t=>{t.dispose();t.source?.data?.close?.();});}
function trimCache(){while(cache.size>CACHE_LIMIT){const key=[...cache.keys()].find(k=>k!==currentKey);disposeAsset(cache.get(key));cache.delete(key);evictions++;}}
function view(name){if(mode==='gallery'||!model)return;
 if(['grip','front-close','thumb-side'].includes(name)&&mode==='demo'){pause();seek(0);const close={grip:[[.65,1.35,1.3],[0,1.3,.2]],'front-close':[[0,1.35,1.1],[0,1.31,.25]],'thumb-side':[[.6,1.37,.35],[0,1.33,.28]]};camera.position.set(...close[name][0]);controls.target.set(...close[name][1]);controls.minDistance=.15;controls.maxDistance=8;controls.update();render();return;}
 if(mode==='demo'){const positions={front:[0,.97,3.6],side:[3.6,.97,0],three:[2.448,1.318,2.88]};camera.position.set(...positions[name]);controls.target.set(0,.85,0);controls.minDistance=.4;controls.maxDistance=8;}
 else{const box=new THREE.Box3().setFromObject(model),center=box.getCenter(new THREE.Vector3()),radius=Math.max(.01,box.getSize(new THREE.Vector3()).length()/2);
  const angle=Math.min(THREE.MathUtils.degToRad(camera.fov)/2,Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov)/2)*camera.aspect)),distance=radius/Math.sin(angle)*1.12;
  const direction={front:[0,.08,1],side:[1,.08,0],three:[.68,.32,.8]}[name];camera.position.copy(center).add(new THREE.Vector3(...direction).normalize().multiplyScalar(distance));controls.target.copy(center);controls.minDistance=radius*.7;controls.maxDistance=radius*20;camera.near=Math.max(.001,radius/100);camera.far=Math.max(30,radius*40);camera.updateProjectionMatrix();}
 controls.update();render();}
function seek(value){phase=staticPrototype?0:Math.max(0,Math.min(1,value));if(mixer){for(const action of actions){action.enabled=true;action.paused=false;}mixer.setTime(start+phase*duration);}
 document.querySelector('#scrub').value=phase*1000;document.querySelector('#phase').textContent=staticPrototype?'Static held setup · no repetition exported':phase<.05||phase>.95?'Setup / standing':phase<.45?'Descent':phase<.55?'Bottom transition':'Return to standing';
 document.querySelector('#direction').textContent=phase<.05||phase>.95?'Held setup':phase<.5?'↓ Lower':'↑ Return';render();}
function configure(){if(mode!=='inspect'||!model)return;const size=Number(document.querySelector('#size').value)/100;model.scale.setScalar(size);document.querySelector('#size-label').textContent=Math.round(size*100)+'%';const finish=document.querySelector('#finish').value;
 model.traverse(o=>{if(o.isMesh&&!o.userData.contact)for(const material of (Array.isArray(o.material)?o.material:[o.material])){material.userData.originalColor??=material.color.clone();material.color.copy(finish==='original'?material.userData.originalColor:new THREE.Color(finish==='steel'?0xb9c5d3:0x30343a));}});view('three');}
function metadata(item){document.querySelector('#equipment-name').textContent=item.name;document.querySelector('#description').textContent=item.description;const dimensions=document.querySelector('#dimensions');dimensions.replaceChildren();
 for(const [key,value] of Object.entries(item.dimensions||{})){const term=document.createElement('dt'),text=document.createElement('dd');term.textContent=key.replace(/([A-Z])/g,' $1');text.textContent=typeof value==='number'?`${(value*1000).toFixed(1)} mm`:String(value);dimensions.append(term,text);}
 const config=item.configuration||{};document.querySelector('#configuration').textContent=`Inspection scale ${Math.round((config.scale?.min??.8)*100)}–${Math.round((config.scale?.max??1.2)*100)}%. Original, bright steel or dark appearance. ${config.massKg==null?'No load rating is specified.':`Recorded mass: ${config.massKg} kg.`} Demonstration dimensions remain fixed.`;
 document.querySelector('#contact-list').replaceChildren(...(item.contactPoints||[]).map(p=>{const li=document.createElement('li');li.textContent=`${p.id} · ${p.kind} · [${p.position.map(v=>(v*1000).toFixed(1)).join(', ')}] mm`;return li;}));
 document.querySelector('#provenance').textContent=`${item.provenance?.source||'Procedurally generated geometry'}. License: ${item.license}. `;
 if(/^licenses\/[a-zA-Z0-9_.-]+$/.test(item.provenance?.licensePath||'')){const link=document.createElement('a');link.href=delivery?.licenseUrl || base+item.provenance.licensePath;link.textContent=' Read license';document.querySelector('#provenance').append(link);}
 if(/^pipeline\/[a-zA-Z0-9_.-]+\.py$/.test(item.provenance?.sourcePath||'')){const link=document.createElement('a');link.href='../../'+item.provenance.sourcePath;link.textContent=' · Generator source';document.querySelector('#provenance').append(link);}const provenanceLink=document.createElement('a');provenanceLink.href=delivery?.manifestUrl || base+(output==='baseline'?'equipment.json':'catalog.json');provenanceLink.textContent=' · Full provenance';document.querySelector('#provenance').append(provenanceLink);
 if(delivery){const link=document.createElement('a');link.href=delivery.modelUrl;link.download=item.geometry;link.textContent=' · Download verified GLB';document.querySelector('#provenance').append(link);}
 const range=item.configuration?.scale;document.querySelector('#size').min=String((range?.min??.8)*100);document.querySelector('#size').max=String((range?.max??1.2)*100);
 const compatible=!standalone&&item.id==='dumbbell'&&(item.compatibleVariations||[]).includes('goblet-squat-experimental');document.querySelector('#choose-demo').hidden=!compatible;document.querySelector('#no-demo').hidden=compatible;document.querySelector('#demo').disabled=!compatible;}
function variationMetadata(){
 const statuses=document.querySelector('#approval-status');statuses.replaceChildren();for(const [key,label] of [['technical','Recorded technical check'],['visual','Recorded visual review'],['movement','Movement'],['humanApproval','Human approval']]){const term=document.createElement('dt'),value=document.createElement('dd');term.textContent=label;value.textContent=variation[key]||'Not verified';statuses.append(term,value);}
 document.querySelector('#variation-title').textContent=selectedGrip==='head-support'?'Upper-head support':'Vertical shaft hold';
 document.querySelector('#variation-description').textContent=staticPrototype?'MPFB static grip prototype · held setup only. No exercise repetition is demonstrated.':'MPFB character · synthetic squat · experimental interaction proof.';
 document.querySelector('#setup').replaceChildren(...(variation.setupSteps||[]).map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));
 document.querySelector('#visual-limitations').replaceChildren(...(variation.visualLimitations||[]).map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));
 document.querySelector('#glb-link').href=demoBase(selectedGrip)+'goblet.glb';document.querySelector('#glb-link').textContent=staticPrototype?'Static prototype GLB':'Animated GLB';document.querySelector('#report-link').href=demoBase(selectedGrip)+'contact-validation.json';
 document.querySelector('.preview-link').href=`preview.html?output=${output}&grip=${selectedGrip}`;
 document.querySelector('#prototype-notice').hidden=!staticPrototype;
}
function addMarkers(asset,item){if(asset.scene.userData.markers)return;const markers=new THREE.Group();markers.name='inspection-contact-markers';for(const point of item.contactPoints||[]){const dot=new THREE.Mesh(new THREE.SphereGeometry(.007,12,8),new THREE.MeshBasicMaterial({color:0xff9d47}));dot.position.fromArray(point.position);dot.userData.contact=true;dot.name=point.id;markers.add(dot);}asset.scene.add(markers);asset.scene.userData.markers=markers;}
const evidenceLink=document.querySelector('#evidence-link');
const viewerTitle=document.querySelector('#viewer-title');
function updateNavigation(id, next, grip) {
 document.querySelector('#gallery-status').textContent='';
 document.querySelectorAll('#catalog button').forEach(card=>card.setAttribute('aria-pressed',String(card.id===id)));
 syncAddress(id,next,grip);
 document.querySelector('#gallery-back').hidden=false;
 const demo=next==='demo';
 const item=catalog.items.find(entry=>entry.id===id);
 const example=demo?'goblet-squat-experimental':id;
 const hasEvidence=standalone||output==='library' && (!demo || grip==='shaft');
 evidenceLink.href=hasEvidence?'../review/?item='+encodeURIComponent(example):'../review/';
 const demoTitle=grip==='head-support'?'Goblet squat · upper-head support':'Dumbbell goblet squat';
 viewerTitle.textContent=demo?demoTitle:item.name;
 document.title=viewerTitle.textContent+' | Forged Motion Studio';
 const preview=document.querySelector('.preview-link');
 preview.hidden=!demo;
 preview.href='preview.html?output='+output+'&grip='+grip;
}
function syncAddress(id, next, grip) {
 if(capture)return;
 const address=new URL(location.href);
 address.hash=next==='inspect'?id:'';
 if(next==='demo'){
  address.searchParams.set('demo','');
  address.searchParams.set('grip',grip);
 }else{
  address.searchParams.delete('view');
  address.searchParams.delete('demo');
  address.searchParams.delete('grip');
 }
 history.replaceState(null,'',address);
}
function activate(asset,request){detach();model=asset.scene;scene.add(model);currentKey=request.key;mode=request.mode;selectedId=request.id;document.body.classList.remove('gallery');grid.visible=mode==='demo';document.querySelector('#gallery-back').hidden=false;
 const item=catalog.items.find(i=>i.id===selectedId);metadata(item);document.querySelector('.tabs').hidden=document.querySelector('#demo').disabled;
 staticPrototype=false;duration=0;start=0;
 if(mode==='demo'){selectedGrip=request.grip;variation=request.variation;staticPrototype=variation.staticPrototype===true;
  if(!staticPrototype&&!asset.animations.length)throw Error('Demonstration has no animation');
  // Static exports may retain the original bind pose and encode the held pose as one key.
  // Evaluate that key through the same owned mixer, without exposing a playback interval.
  if(asset.animations.length){mixer=new THREE.AnimationMixer(model);activeMixers++;start=Math.min(...asset.animations.flatMap(c=>c.tracks.map(t=>t.times[0])));if(!Number.isFinite(start))throw Error('Demonstration has no keyed pose');duration=staticPrototype?0:Math.max(...asset.animations.map(c=>c.duration))-start;if(!staticPrototype&&!(duration>0))throw Error('Demonstration has no positive interval');actions=asset.animations.map(c=>{const a=mixer.clipAction(c).setLoop(THREE.LoopOnce,1);a.clampWhenFinished=true;return a.play();});}
  camera.near=.005;camera.far=30;variationMetadata();}
 else{addMarkers(asset,item);document.querySelector('#size').value='100';document.querySelector('#finish').value='original';model.scale.setScalar(1);model.userData.markers.visible=document.querySelector('#contacts').checked;}
 for(const id of ['play','scrub','speed-wrap','guidance','grip-view','front-close-view','thumb-side-view'])document.getElementById(id).hidden=mode!=='demo';for(const id of ['play','scrub','speed','indicators'])document.getElementById(id).disabled=staticPrototype;document.querySelector('#grip-wrap').hidden=standalone||selectedId!=='dumbbell'||output==='baseline';document.querySelector('#grip').value=selectedGrip;document.querySelector('#inspection').hidden=mode!=='inspect';document.querySelector('#direction').hidden=mode!=='demo'||staticPrototype||!document.querySelector('#indicators').checked;document.querySelector('#prototype-notice').hidden=mode!=='demo'||!staticPrototype;
 document.querySelector('#inspect').setAttribute('aria-pressed',String(mode==='inspect'));document.querySelector('#demo').setAttribute('aria-pressed',String(mode==='demo'));
 document.querySelector('#watermark').textContent=mode==='inspect'?'EQUIPMENT MODEL · INTERNAL REVIEW':staticPrototype?'EXPERIMENTAL STATIC GRIP PROTOTYPE · NO REPETITION':'EXPERIMENTAL TECHNICAL DEMONSTRATION · UNAPPROVED';
 document.body.classList.remove('awaiting-model');
 resize();if(mode==='inspect')configure();seek(0);view('three');document.querySelector('#status').textContent=mode==='demo'?(staticPrototype?'Experimental static grip prototype · no full repetition · drag to orbit':`Experimental interaction proof · ${duration.toFixed(3)} s loop · drag to orbit`):`${item.name} · drag to rotate · orange contact frames`;
 Object.assign(api,{ready:true,error:null,mode,duration,start,selectedId,grip:standalone?null:selectedGrip,staticPrototype});}
async function pump(){if(loading)return;loading=true;try{while(pending){const request=pending;pending=null;let asset,fromCache=false;try{if(request.mode==='demo')request.variation=await getVariation(request.grip);if(disposed||request.token!==serial){request.resolve(false);continue;}asset=cache.get(request.key);fromCache=!!asset;if(!asset){loads++;asset=delivery?await loader.parseAsync(delivery.model,''):await loader.loadAsync(request.url);}
 if(disposed||request.token!==serial){if(!fromCache){disposeAsset(asset);staleDisposals++;}request.resolve(false);continue;}
 cache.delete(request.key);cache.set(request.key,asset);activate(asset,request);trimCache();api.lastSelection={id:request.id,mode:request.mode,cacheHit:fromCache,elapsed_ms:performance.now()-request.startedAt,method:'Selection request to parsed scene setup and first render submission; excludes GPU completion'};request.resolve(true);
 }catch(error){if(request.token===serial&&!disposed){detach();if(asset){cache.delete(request.key);disposeAsset(asset);}api.error=error.message;api.ready=false;api.mode=mode='unavailable';document.body.classList.add('awaiting-model');document.querySelector('#status').textContent='Model unavailable. Return to the evidence library or choose another item.';request.reject(error);}else{if(asset&&!cache.has(request.key))disposeAsset(asset);request.resolve(false);}}}}finally{loading=false;}}
function select(id,next='inspect'){if(disposed)return Promise.reject(Error('Viewer has been disposed'));const item=catalog?.items.find(i=>i.id===id);if(!item)return Promise.reject(Error('Unknown equipment'));if(next==='demo'&&(standalone||id!=='dumbbell'||!item.compatibleVariations.includes('goblet-squat-experimental')))return Promise.reject(Error('No compatible demonstration'));
 updateNavigation(id,next,selectedGrip);
 const token=++serial;pending?.resolve(false);detach();
 selectedId=id;Object.assign(api,{selectedId,mode:'loading',ready:false,error:null});mode='loading';
 document.body.classList.remove('gallery');
 document.body.classList.add('awaiting-model');
 document.querySelector('#status').textContent='Loading '+item.name+'...';
 const grip=selectedGrip,url=next==='demo'?demoBase(grip)+'goblet.glb':base+safeFile(item.geometry);return new Promise((resolve,reject)=>{pending={token,id,mode:next,grip,key:next==='demo'?(grip==='shaft'?'demo:goblet':'demo:head-support'):`inspect:${id}`,url,startedAt:performance.now(),resolve,reject};pump();});}
function switchMode(next){return select(selectedId||'dumbbell',next);}
function setGrip(grip){if(!['shaft','head-support'].includes(grip)||output==='baseline'&&grip!=='shaft')return Promise.reject(Error('Unknown grip'));selectedGrip=grip;document.querySelector('#grip').value=grip;return select('dumbbell','demo');}
function gallery(){
 serial++;pending?.resolve(false);pending=null;detach();
 mode='gallery';grid.visible=false;api.ready=true;api.mode=mode;api.error=null;
 document.body.classList.remove('awaiting-model');
 document.body.classList.add('gallery');
 document.querySelector('#gallery-back').hidden=true;
 document.querySelector('.preview-link').hidden=false;
 viewerTitle.textContent='Equipment gallery';
 document.title='Equipment gallery | Forged Motion Studio';
}
function dispose(){if(disposed)return;disposed=true;serial++;pending?.resolve(false);pending=null;detach();cache.forEach(disposeAsset);cache.clear();grid.geometry.dispose();for(const material of (Array.isArray(grid.material)?grid.material:[grid.material]))material.dispose();renderer.setAnimationLoop(null);controls.dispose();if(delivery)for(const url of [delivery.licenseUrl,delivery.manifestUrl,delivery.modelUrl])URL.revokeObjectURL(url);
 renderer.renderLists.dispose();renderer.dispose();api.ready=false;}
Object.assign(api,{select,switchMode,setGrip,gallery,seek,view,pause,configure,dispose,
 state:()=>({mode,selectedId,grip:standalone?null:selectedGrip,staticPrototype,phase,playing,camera:camera.position.toArray(),target:controls.target.toArray(),scale:mode==='inspect'?model?.scale.x:undefined,contacts:model?.userData.markers?.visible,times:actions.map(a=>a.time)}),
 resources:()=>({cacheKeys:[...cache.keys()],cacheLimit:CACHE_LIMIT,activeMixers,loads,evictions,staleDisposals,loading,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,programs:renderer.info.programs?.length||0,drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles}),
 gpu:()=>{const gl=renderer.getContext(),ext=gl.getExtension('WEBGL_debug_renderer_info');return{vendor:gl.getParameter(gl.VENDOR),renderer:gl.getParameter(gl.RENDERER),unmaskedRenderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):null};},
 positions:()=>{const values={};model?.updateMatrixWorld(true);model?.traverse(o=>{if(o.isBone||/grip|contact|dumbbell/i.test(o.name))values[o.name]=o.getWorldPosition(new THREE.Vector3()).toArray();});return values;}});
document.querySelector('#gallery-back').onclick=()=>{
 gallery();
 syncAddress(null,'gallery',selectedGrip);
 (document.getElementById(selectedId)||document.querySelector('#catalog button'))?.focus();
};
document.querySelector('#inspect').onclick=()=>switchMode('inspect').catch(()=>{});
for(const id of ['demo','choose-demo'])document.getElementById(id).onclick=()=>switchMode('demo').catch(()=>{});
document.querySelector('#grip').onchange=event=>setGrip(event.target.value).catch(()=>{});
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view));document.querySelector('#play').onclick=()=>{if(staticPrototype||!mixer)return;playing=!playing;clock.getDelta();document.querySelector('#play').textContent=playing?'Pause':'Play';};
document.querySelector('#scrub').oninput=e=>{pause();seek(Number(e.target.value)/1000);};document.querySelector('#setup-view').onclick=()=>{pause();seek(0);view('three');};for(const id of ['size','finish'])document.getElementById(id).oninput=configure;
document.querySelector('#contacts').onchange=e=>{if(mode==='inspect'&&model){model.userData.markers.visible=e.target.checked;render();}};
document.querySelector('#indicators').onchange=e=>document.querySelector('#direction').hidden=!e.target.checked||mode!=='demo'||staticPrototype;document.querySelector('#form').onchange=e=>document.querySelector('#form-text').hidden=!e.target.checked;
window.addEventListener('resize',resize);window.addEventListener('pagehide',dispose);window.addEventListener('pageshow',event=>{if(event.persisted&&disposed)location.reload();});
try{const get=async file=>{const r=await fetch(base+file);if(!r.ok)throw Error('Missing '+file);return r.json();};
 if(standalone){
  document.body.classList.remove('gallery');
  document.body.classList.add('standalone','awaiting-model');
  document.querySelector('main nav').hidden=true;
  evidenceLink.href='../review/?item=dumbbell';
  document.querySelector('#status').textContent='Checking the prepared equipment and license…';
  const {openInspection}=await import('./inspection.js');
  delivery=await openInspection(params.get('inspection'),params.get('manifest'));
  if(disposed)throw Error('Equipment page closed.');
  delivery.modelUrl=URL.createObjectURL(new Blob([delivery.model],{type:'model/gltf-binary'}));
  delivery.licenseUrl=URL.createObjectURL(new Blob([delivery.license],{type:'text/plain'}));
  delivery.manifestUrl=URL.createObjectURL(new Blob([delivery.manifestBytes],{type:'application/json'}));
  catalog={schema:'equipment-catalog/1',items:[delivery.item]};
  document.querySelector('#no-demo').textContent='This inspection contains only the fixed equipment. The goblet and held-grip studies have separate evidence.';
 }else{
 [catalog,variation]=await Promise.all([output==='baseline'?get('equipment.json').then(item=>({schema:'equipment-catalog/1',items:[{...item,geometry:'dumbbell.glb',thumbnail:'inspection.png'}]})):get('catalog.json'),get('variation.json')]);
 if(catalog.schema!=='equipment-catalog/1'||!Array.isArray(catalog.items)||new Set(catalog.items.map(i=>i.id)).size!==catalog.items.length)throw Error('Invalid catalog');
 for(const item of catalog.items){if(!/^[a-z0-9-]+$/.test(item.id))throw Error('Invalid catalog id');safeFile(item.geometry);const card=document.createElement('button');card.id=item.id;card.className='card';card.setAttribute('aria-pressed','false');const img=document.createElement('img');img.src=base+safeFile(item.thumbnail);img.alt='';img.width=300;img.height=180;const title=document.createElement('strong');title.textContent=item.name;const caption=document.createElement('span');caption.textContent=item.compatibleVariations?.length?'Inspection + experimental demonstration':'Equipment inspection';card.append(img,title,caption);card.onclick=async()=>{
  if(await select(item.id).catch(()=>false))viewerTitle.focus();
 };document.querySelector('#catalog').append(card);}
 variations.set('shaft',variation);document.querySelector('.preview-link').href=`preview.html?output=${output}&grip=${selectedGrip}`;
 }
 api.items=catalog.items.map(i=>i.id);api.output=output;api.ready=true;
 const galleryStatus=document.querySelector('#gallery-status');
 async function openFragment(){
  const id=location.hash.slice(1);
  if(api.items.includes(id)){
   await select(id).catch(()=>false);
  }else{
   gallery();
   galleryStatus.textContent=id?'Unknown equipment. Choose an item below.':'';
   if(!catalog.items.length)galleryStatus.textContent='No equipment is available in this catalog.';
  }
 }
 if(standalone){
  await select('dumbbell');
 }else if(params.has('demo')||capture){
  const loaded=await select('dumbbell','demo').catch(()=>false);
  if(loaded && ['front','side'].includes(params.get('view')))view(params.get('view'));
 }
 else await openFragment();
 if(!standalone)window.addEventListener('hashchange',()=>openFragment().catch(()=>{}));
 renderer.setAnimationLoop(()=>{const delta=clock.getDelta();if(playing&&mode==='demo'&&!staticPrototype&&duration>0)seek((phase+delta*Number(document.querySelector('#speed').value)/duration)%1);});
}catch(error){api.error=error.message;api.ready=false;document.querySelector('#gallery-status').textContent='Equipment unavailable. Return to the evidence library or restore the local files.';document.querySelector('#status').textContent='Could not open this view: '+error.message;}
