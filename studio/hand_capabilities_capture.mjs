// Reproducible read-only case inspection. No existing output is overwritten.
import {chromium} from 'playwright';
import {readFile,writeFile,mkdir,realpath} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import path from 'node:path';
const args=process.argv.slice(2),value=flag=>{const i=args.indexOf(flag);return i<0?null:args[i+1];};
const run=value('--run'),label=value('--capture-label'),slug=/^[a-z0-9][a-z0-9_-]{0,70}$/;
const contactViews=args.includes('--contact-views');
const surfaceParity=args.includes('--surface-parity');
if(!run||!slug.test(run)||label&&!slug.test(label))throw Error('Use --run strict-slug [--capture-label new-slug] [--surface-parity]');
const root=`outputs/hand-capabilities/${run}`,manifestPath=root+'/manifest.json';
const manifest=JSON.parse(await readFile(manifestPath,'utf8'));
const namedGrip=manifest.review_profile==='fms-named-grip-study/1';
if(!Array.isArray(manifest.cases)||!manifest.cases.length)throw Error('No cases');
const out=root+'/capture'+(label?'/'+label:'');
const hash=async file=>createHash('sha256').update(await readFile(file)).digest('hex');
const sourceFiles=['studio/hand-capabilities.html','studio/hand_capabilities_capture.mjs'];
if(contactViews)sourceFiles.push('studio/hand_contact_capture.mjs');
const inputs=[manifestPath,...sourceFiles],absoluteRoot=await realpath(root);
const optionalFiles=['validation.json','visual-review.json'].map(name=>root+'/'+name),optionalPresence={};
for(const file of optionalFiles){try{await readFile(file);inputs.push(file);optionalPresence[file]=true;}catch(error){if(error.code!=='ENOENT')throw error;optionalPresence[file]=false;}}
for(const item of manifest.cases){
 if(!slug.test(item.id)||typeof item.glb!=='string'||!item.glb.endsWith('.glb')||!item.glb.split('/').every(part=>/^[a-zA-Z0-9_-]+(?:\.glb)?$/.test(part)))throw Error('Unsafe case identity/path');
 const file=root+'/'+item.glb,resolved=await realpath(file),relative=path.relative(absoluteRoot,resolved);
 if(relative.startsWith('..')||path.isAbsolute(relative))throw Error('GLB escapes run');inputs.push(file);
 if(surfaceParity)inputs.push(`${root}/${item.id}-surface.f32`);
}
const initial=Object.fromEntries(await Promise.all(inputs.map(async file=>[file,await hash(file)])));
for(const item of manifest.cases)if(item.sha256&&item.sha256!==initial[root+'/'+item.glb])throw Error('Manifest GLB hash mismatch: '+item.id);
if(label)await mkdir(root+'/capture',{recursive:true});await mkdir(out); // intentional EEXIST refusal
const report={schema:'hand-capabilities-browser/1',status:'FAIL',scope:'Static rendering, camera consistency, file integrity and exported node parity only; no clinical, anatomical or exercise approval',run,errors:[],file_sha256:initial,optional_presence:optionalPresence,served_sha256:{},cases:[],resource_cycles:[],screenshots:[]};
if(surfaceParity)report.scope='Static rendering, camera consistency, file integrity, node and skinned vertex parity; human approval is separate.';
if(contactViews){report.profile='contact-views/1';report.overlay_cycles=[];const cameraFields=['focus','handFrame','contextFocus','contextDistance','fingerFocus','wristFocus','contactDistance'];const reference=manifest.cases[0];for(const item of manifest.cases){if(!item.contactDiagnostics?.length)throw Error('Contact profile requires actual contact diagnostics for every case');for(const key of cameraFields)if(JSON.stringify(item[key])!==JSON.stringify(reference[key]))throw Error('Contact camera reference changed across cases: '+key);}}
const server=spawn('python',['-m','http.server','0','--bind','127.0.0.1'],{env:{...process.env,PYTHONUNBUFFERED:'1'},stdio:['ignore','pipe','ignore'],windowsHide:true});let browser;
try{
 const port=await new Promise((resolve,reject)=>{server.stdout.on('data',d=>{const match=d.toString().match(/port (\d+)/);if(match)resolve(match[1]);});server.on('error',reject);server.on('exit',code=>reject(Error('Server exit '+code)));});
 browser=await chromium.launch({channel:'chromium',args:['--use-angle=d3d11']});const page=await browser.newPage({viewport:{width:1440,height:1200}}),reads=[];
 page.on('pageerror',error=>report.errors.push(error.message));
 page.on('response',response=>{const file=decodeURIComponent(new URL(response.url()).pathname).replace(/^\//,'');if(initial[file]&&(file.endsWith('.glb')||file.endsWith('.json')))reads.push(response.body().then(body=>{const digest=createHash('sha256').update(body).digest('hex');report.served_sha256[file]=digest;if(digest!==initial[file])throw Error('Served bytes differ: '+file);}).catch(error=>report.errors.push(error.message)));});
 const url=`http://127.0.0.1:${port}/studio/hand-capabilities.html?run=${run}`;
 async function ready(){await page.waitForFunction(()=>window.handCapabilities?.ready||window.handCapabilities?.error);const error=await page.evaluate(()=>window.handCapabilities.error);if(error)throw Error(error);}
 async function screenshot(name,selector='#canvas-wrap'){const file=out+'/'+name+'.png';await page.locator(selector).screenshot({path:file});const record={path:file,sha256:await hash(file)};report.screenshots.push(record);return record;}
 await page.goto(url);await ready();await screenshot('viewer','body');
 report.review_evidence=await page.evaluate(()=>window.handCapabilities.evidence);
 if(await page.locator('video,input[type=range],button#play').count())throw Error('Static hand viewer exposes playback control');
 // Exercise the actual selector and orbit before deterministic captures.
 const last=manifest.cases.at(-1);await page.locator('#case').selectOption(last.id);await ready();
 const old=await page.evaluate(()=>window.handCapabilities.state().camera),box=await page.locator('canvas').boundingBox();
 await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();await page.mouse.move(box.x+box.width/2+80,box.y+box.height/2+30,{steps:8});await page.mouse.up();
 if(JSON.stringify(old)===JSON.stringify(await page.evaluate(()=>window.handCapabilities.state().camera)))throw Error('Orbit did not change camera');
 if(manifest.cases.length>1){
  const first=manifest.cases[0].id;report.rapid_selection=await page.evaluate(([first,last])=>Promise.all([window.handCapabilities.select(first),window.handCapabilities.select(last),window.handCapabilities.select(first)]),[first,last.id]);
  if((await page.evaluate(()=>window.handCapabilities.state())).id!==first)throw Error('Rapid selection chose stale case');
 }
 for(let cycle=0;cycle<2;cycle++){for(const item of manifest.cases){await page.evaluate(id=>window.handCapabilities.select(id),item.id);const resources=await page.evaluate(()=>window.handCapabilities.resources());if(resources.assetCount!==1||resources.activeMixers>1)throw Error('Asset/mixer ownership bound exceeded');report.resource_cycles.push({cycle,id:item.id,...resources});if(cycle===1)await screenshot(item.id+'-viewer','body');}}
 for(const item of manifest.cases){const rows=report.resource_cycles.filter(r=>r.id===item.id),before=rows[0],after=rows.at(-1);if(after.geometries>before.geometries||after.textures>before.textures||after.programs>before.programs)throw Error('Case resource counts grew: '+item.id);}
 if(contactViews){for(let cycle=0;cycle<2;cycle++)for(const item of manifest.cases){await page.evaluate(id=>window.handCapabilities.select(id),item.id);if((await page.evaluate(()=>window.handCapabilities.diagnosticSnapshot())).visible)throw Error('Overlay enabled by default');const before=await page.evaluate(()=>window.handCapabilities.resources());await page.locator('#contact-toggle').click();const on=await page.evaluate(()=>window.handCapabilities.resources()),snapshot=await page.evaluate(()=>window.handCapabilities.diagnosticSnapshot());if(!snapshot.visible||snapshot.objects!==3||on.geometries!==before.geometries+3)throw Error('Unexpected overlay resource ownership');await page.locator('#contact-toggle').click();const off=await page.evaluate(()=>window.handCapabilities.resources());if(off.geometries!==before.geometries||(await page.evaluate(()=>window.handCapabilities.diagnosticSnapshot())).visible)throw Error('Overlay resources survived toggle');report.overlay_cycles.push({cycle,id:item.id,before,on,off});}}
 await page.goto(url+'&capture');await ready();
 const views=contactViews?['front','side','three','palm','fingers','wrist']:
  namedGrip?['front','side','three','palm','wrist']:['palm','dorsal','side','three','context'];
 for(const item of manifest.cases){
  await page.evaluate(id=>window.handCapabilities.select(id),item.id);const nodes=await page.evaluate(()=>window.handCapabilities.nodeSnapshot());
  if(!nodes.length||nodes.some(node=>node.position.length!==3||node.matrixWorld.length!==16||[...node.position,...node.matrixWorld].some(v=>!Number.isFinite(v))))throw Error('Invalid exported node matrices: '+item.id);
  const parity={status:'NOT_VERIFIED',threshold_m:1e-5,compared:0,missing:[],max_error_m:0,worst_node:null};
  if(item.expectedPositions){for(const [name,position] of Object.entries(item.expectedPositions)){const node=nodes.find(node=>node.name===name);if(!node){parity.missing.push(name);continue;}if(!Array.isArray(position)||position.length!==3||position.some(v=>!Number.isFinite(v)))throw Error('Invalid expected node position');const error=Math.hypot(...position.map((v,i)=>v-node.position[i]));parity.compared++;if(error>parity.max_error_m){parity.max_error_m=error;parity.worst_node=name;}}parity.status=parity.compared>0&&!parity.missing.length&&parity.max_error_m<=parity.threshold_m?'PASS':'FAIL';if(parity.status==='FAIL')report.errors.push('Node parity failed: '+item.id);}
  const displayed=await page.evaluate(()=>window.handCapabilities.displayedStatuses);if(!displayed['Human approval'].startsWith('Pending')||displayed['Bilateral progression']!=='BLOCKED')throw Error('Approval/progression incorrectly promoted');
  const record={id:item.id,glb_sha256:initial[root+'/'+item.glb],statuses:item.statuses||null,displayed_statuses:displayed,nodes,parity,views:[]};
  if(surfaceParity){
   const file=`${root}/${item.id}-surface.f32`;
   const surface=await page.evaluate(async ({file,sha})=>{
    const response=await fetch('../'+file,{cache:'no-store'});
    if(!response.ok)throw Error('Static surface reference unavailable');
    const bytes=await response.arrayBuffer();
    const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
    if(Array.from(digest,v=>v.toString(16).padStart(2,'0')).join('')!==sha)throw Error('Static surface reference changed');
    return window.handCapabilities.staticSurfaceError(new Float32Array(bytes));
   },{file,sha:initial[file]});
   record.surface_parity={...surface,threshold_m:1e-5,status:surface.max_error_m<1e-5?'PASS':'FAIL'};
   if(record.surface_parity.status==='FAIL')report.errors.push('Skinned surface parity failed: '+item.id);
  }
  for(const pixels of [960,320]){
   await page.evaluate(pixels=>{const wrap=document.querySelector('#canvas-wrap');wrap.style.width=pixels+'px';wrap.style.height=pixels+'px';window.dispatchEvent(new Event('resize'));},pixels);
   for(const view of views){await page.evaluate(view=>window.handCapabilities.view(view),view);const state=await page.evaluate(()=>window.handCapabilities.state()),geometry=await page.evaluate(()=>window.handCapabilities.renderCheck());if(geometry.width!==pixels||geometry.height!==pixels||geometry.foregroundFraction<.005||!geometry.drawCalls||!geometry.triangles||!geometry.vertices)throw Error('Empty or wrong-sized render: '+item.id+'/'+view);const image=await screenshot(item.id+'-'+view+'-'+pixels);record.views.push({view,pixels,state,geometry,...image});}
   if(contactViews){const snapshot=await page.evaluate(()=>window.handCapabilities.diagnostics(true));if(snapshot.rows.length!==item.contactDiagnostics.length)throw Error('Missing actual contact rows');for(let i=0;i<snapshot.rows.length;i++){const row=snapshot.rows[i],expected=item.contactDiagnostics[i];if(row.region!==expected.region||row.gapMm!==expected.gapMm)throw Error('Contact metadata differs');for(const key of ['handPoint','equipmentPoint'])if(JSON.stringify(row[key])!==JSON.stringify(expected[key]))throw Error('Contact point changed');for(const [start,end] of [['handPoint','handNormalEnd'],['equipmentPoint','equipmentNormalEnd']])if(Math.abs(Math.hypot(...row[end].map((v,j)=>v-row[start][j]))-.01)>1e-8)throw Error('Normal display length differs');}const expectedSegments=item.contactDiagnostics.flatMap(row=>[...row.handPoint,...row.equipmentPoint]);for(const segment of snapshot.segments.slice(0,2))if(segment.positions.length!==expectedSegments.length||segment.positions.some((v,i)=>Math.abs(v-expectedSegments[i])>1e-6))throw Error('Rendered diagnostic endpoint differs from actual surface point');record.diagnostics??=[];for(const view of views){await page.evaluate(view=>window.handCapabilities.view(view),view);const state=await page.evaluate(()=>window.handCapabilities.state()),image=await screenshot(item.id+'-'+view+'-diagnostic-'+pixels);record.diagnostics.push({view,pixels,state,snapshot,...image});}await page.evaluate(()=>window.handCapabilities.diagnostics(false));}
  }
  report.cases.push(record);
 }
 // All hand-relative cameras retain common distance and focal length, independent of case rotation.
 const distance=Number(manifest.cameraDistance??.65);
 for(const record of report.cases)for(const view of record.views.filter(v=>!['context','front','fingers','wrist'].includes(v.view))){const actual=Math.hypot(...view.state.camera.map((v,i)=>v-view.state.target[i]));if(Math.abs(actual-distance)>1e-8||view.state.fov!==35)throw Error('Inconsistent hand camera distance/FOV');}
 if(namedGrip){
  for(const candidate of report.cases.filter(row=>row.id.endsWith('-candidate'))){
   const control=report.cases.find(row=>row.id===candidate.id.replace(/-candidate$/,'-open'));
   if(!control)throw Error('Named grip comparison has no open control');
   for(const view of candidate.views){
    const original=control.views.find(v=>v.view===view.view&&v.pixels===view.pixels);
    for(const key of ['camera','target','up','fov'])if(JSON.stringify(view.state[key])!==JSON.stringify(original.state[key]))throw Error('Unmatched named grip camera');
   }
  }
  const mobile=await browser.newPage({viewport:{width:320,height:900}});
  try{
   await mobile.goto(url+'&case='+last.id);
   await mobile.waitForFunction(()=>window.handCapabilities?.ready||window.handCapabilities?.error);
   const state=await mobile.evaluate(()=>({error:handCapabilities.error,width:document.documentElement.scrollWidth,
    statuses:handCapabilities.displayedStatuses,selection:document.querySelector('#case').value}));
   if(state.error||state.width>320||state.selection!==last.id||!state.statuses.Technical.startsWith('BLOCKED')){
    throw Error('Named grip mobile review failed: '+JSON.stringify(state));
   }
   const file=out+'/review-320.png';
   await mobile.screenshot({path:file,fullPage:true});
   report.mobile_review={...state,path:file,sha256:await hash(file)};
  }finally{await mobile.close();}
 }
 if(contactViews){const reference=report.cases[0];for(const record of report.cases)for(const view of record.views){const original=reference.views.find(v=>v.view===view.view&&v.pixels===view.pixels);for(const key of ['camera','target','up','fov'])if(JSON.stringify(view.state[key])!==JSON.stringify(original.state[key]))throw Error('Unmatched contact camera: '+record.id+'/'+view.view);}await page.evaluate(()=>window.handCapabilities.diagnostics(true));report.overlay_before_disposal=await page.evaluate(()=>window.handCapabilities.diagnosticSnapshot());}
 await page.evaluate(()=>window.handCapabilities.dispose());report.disposed=await page.evaluate(()=>window.handCapabilities.resources());if(report.disposed.assetCount||report.disposed.activeMixers||report.disposed.geometries||report.disposed.textures||report.disposed.programs)throw Error('Resources survived disposal');
 // Read-only routing proves missing/stale evidence cannot promote any review.
 report.sidecar_negative_checks=[];
 for(const scenario of ['missing-visual','stale-visual-manifest','stale-visual-validation','missing-validation','stale-validation']){
  const negative=await browser.newPage();negative.on('pageerror',error=>report.errors.push(error.message));
  const visual=scenario.includes('visual'),file=visual?'visual-review.json':'validation.json';
  await negative.route('**/'+file,async route=>{if(scenario.startsWith('missing'))return route.fulfill({status:404,body:'Missing test sidecar'});const content=JSON.parse(await readFile(root+'/'+file,'utf8'));content[scenario==='stale-visual-validation'?'validation_sha256':'manifest_sha256']='0'.repeat(64);await route.fulfill({contentType:'application/json',body:JSON.stringify(content)});});
  // Stale fixtures only make sense when that optional sidecar exists.
  if(!scenario.startsWith('missing')&&!optionalPresence[root+'/'+file]){await negative.close();continue;}
  await negative.goto(url);await negative.waitForFunction(()=>window.handCapabilities?.ready||window.handCapabilities?.error);const state=await negative.evaluate(()=>({error:window.handCapabilities.error,evidence:window.handCapabilities.evidence,statuses:window.handCapabilities.displayedStatuses}));
  if(state.error||!state.statuses['Engineering visual'].startsWith('NOT VERIFIED')||!visual&&!state.statuses.Technical.startsWith('NOT VERIFIED'))throw Error('Stale/missing review promoted: '+scenario);
  report.sidecar_negative_checks.push({scenario,...state});await negative.close();
 }
 if(namedGrip){
  report.grip_negative_checks=[];
  for(const file of ['grip-review-receipt.json','rig-calibration.json','poses.json','HANDHOLD-MIT.txt','open-neutral.glb',manifest.cases[0].glb]){
   const negative=await browser.newPage();
   try{
    await negative.route('**/'+file,route=>route.fulfill({status:200,body:'Altered local evidence'}));
    await negative.goto(url);
    await negative.waitForFunction(()=>window.handCapabilities?.ready||window.handCapabilities?.error);
    const state=await negative.evaluate(()=>({reason:window.handCapabilities.error??window.handCapabilities.evidence?.validation,
      technical:window.handCapabilities.displayedStatuses.Technical}));
    if(!state.reason||!state.technical.startsWith('NOT VERIFIED'))throw Error('Named grip evidence fault promoted: '+file);
    report.grip_negative_checks.push({file,...state});
   }finally{await negative.close();}
  }
 }
 if(contactViews){report.contact_negative_checks=[];for(const scenario of ['invalid-point','zero-normal','duplicate-region']){const negative=await browser.newPage();await negative.route('**/manifest.json',async route=>{const content=JSON.parse(JSON.stringify(manifest)),rows=content.cases[0].contactDiagnostics;if(scenario==='invalid-point')rows[0].handPoint[0]=null;else if(scenario==='zero-normal')rows[0].handNormal=[0,0,0];else rows.push({...rows[0]});await route.fulfill({contentType:'application/json',body:JSON.stringify(content)});});await negative.goto(url);await negative.waitForFunction(()=>window.handCapabilities?.ready||window.handCapabilities?.error);const result=await negative.evaluate(()=>({ready:window.handCapabilities.ready,error:window.handCapabilities.error,resources:window.handCapabilities.resources()}));if(result.ready||!result.error||result.resources.assetCount||result.resources.overlayObjects)throw Error('Invalid contact geometry accepted: '+scenario);report.contact_negative_checks.push({scenario,...result});await negative.close();}}
 await Promise.all(reads);for(const [file,digest] of Object.entries(initial))if(await hash(file)!==digest)throw Error('Input changed during capture: '+file);
 for(const [file,present] of Object.entries(optionalPresence))if(!present){try{await readFile(file);throw Error('Optional sidecar appeared during capture: '+file);}catch(error){if(error.code!=='ENOENT')throw error;}}
 if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';report.browser=browser.version();
}catch(error){report.errors.push(error.stack);throw error;}finally{await writeFile(out+'/report.json',JSON.stringify(report,null,2));await browser?.close();server.kill();}
