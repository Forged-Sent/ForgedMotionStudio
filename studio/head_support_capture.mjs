// Read actual exported GLBs; write new evidence only. Existing runs are immutable.
import {chromium} from 'playwright';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
const args=process.argv.slice(2),runIndex=args.indexOf('--run');
const run=runIndex>=0?args[runIndex+1]:null;
if(!run||!/^[a-z0-9][a-z0-9_-]{0,70}$/.test(run))throw Error('Required --run unique-lowercase-label; existing evidence is never overwritten');
const catalogOnly=args.includes('--catalog-only'),previewOnly=args.includes('--preview-only'),frames=args.includes('--frames');
if(catalogOnly&&previewOnly||frames&&(catalogOnly||previewOnly))throw Error('Incompatible capture modes');
const library='outputs/equipment-library',base=library+'/head-support',final=base+'/final',out=base+'/review/'+run;
const hash=async path=>createHash('sha256').update(await readFile(path)).digest('hex');
const sourceFiles=['studio/equipment/viewer.js','studio/equipment/index.html','studio/equipment/style.css','studio/equipment/preview.html','studio/head_support_capture.mjs'];
const assetFiles=['catalog.json','dumbbell.glb','kettlebell.glb','barbell.glb','goblet.glb','variation.json'].map(name=>library+'/'+name);
if(!catalogOnly)assetFiles.push(final+'/goblet.glb',final+'/variation.json');
const initial=Object.fromEntries(await Promise.all([...assetFiles,...sourceFiles].map(async path=>[path,await hash(path)])));
const metadata=catalogOnly?null:JSON.parse(await readFile(final+'/variation.json','utf8'));
if(metadata&&metadata.id!=='dumbbell-goblet-head-support')throw Error('Unexpected head-support identity');
if(frames&&metadata.staticPrototype===true)throw Error('Static prototype has no full repetition; cannot capture animation frames');
await mkdir(base+'/review',{recursive:true});await mkdir(out); // fail if this run already exists
const report={schema:'head-support-browser/1',status:'FAIL',scope:catalogOnly?'catalog regression only':previewOnly?'lightweight preview':'matched grip comparison',errors:[],screenshots:[],samples:[],resources:[],file_sha256:initial,glb_sha256:initial[final+'/goblet.glb']||null,shaft_sha256:initial[library+'/goblet.glb'],staticPrototype:metadata?.staticPrototype===true};
const server=spawn('python',['-m','http.server','0','--bind','127.0.0.1'],{env:{...process.env,PYTHONUNBUFFERED:'1'},stdio:['ignore','pipe','pipe'],windowsHide:true});
let browser;
try{
 const port=await new Promise((resolve,reject)=>{server.stdout.on('data',d=>{const match=d.toString().match(/port (\d+)/);if(match)resolve(match[1]);});server.on('error',reject);server.on('exit',c=>reject(Error('Server exit '+c)));});
 browser=await chromium.launch({channel:'chromium',args:['--use-angle=d3d11']});
 const page=await browser.newPage({viewport:{width:1440,height:1200}}),requests=[],responseReads=[];
 report.served_sha256={};page.on('response',response=>{const path=decodeURIComponent(new URL(response.url()).pathname).replace(/^\//,'');if(initial[path]&&(/\.glb$/.test(path)||path.endsWith('/variation.json'))){responseReads.push(response.body().then(body=>{const digest=createHash('sha256').update(body).digest('hex');report.served_sha256[path]=digest;if(digest!==initial[path])throw Error('Served bytes differ from captured input: '+path);}).catch(error=>report.errors.push(error.message)));}});
 page.on('pageerror',error=>report.errors.push(error.message));page.on('request',request=>requests.push(request.url()));
 const root=`http://127.0.0.1:${port}/studio/equipment/`;
 async function ready(){await page.waitForFunction(()=>window.equipment?.ready||window.equipment?.error);const error=await page.evaluate(()=>window.equipment.error);if(error)throw Error(error);}
 async function screenshot(name,element='#canvas-wrap'){
  const path=out+'/'+name+'.png';await page.locator(element).screenshot({path});report.screenshots.push({path,sha256:await hash(path)});return path;
 }
 async function size(pixels){await page.evaluate(pixels=>{const wrap=document.querySelector('#canvas-wrap');wrap.style.width=pixels+'px';wrap.style.height=pixels+'px';window.dispatchEvent(new Event('resize'));},pixels);}
 async function sample(grip,phase){await page.evaluate(phase=>window.equipment.seek(phase),phase);const value=await page.evaluate(()=>({state:window.equipment.state(),positions:window.equipment.positions()}));if(!Object.keys(value.positions).length||Object.values(value.positions).some(p=>p.length!==3||p.some(v=>!Number.isFinite(v))))throw Error('Missing or nonfinite exported node samples');report.samples.push({grip,phase,...value});}
 async function preview(){
  const begin=requests.length;await page.goto(root+'preview.html?grip=head-support');await page.waitForFunction(()=>window.quickPeek?.ready);
  const state=await page.evaluate(()=>window.quickPeek);if(state.error)throw Error(state.error);
  if(state.staticPrototype){if(!await page.locator('video').isHidden()||!(await page.locator('#preview-status').textContent()).includes('STATIC PROTOTYPE'))throw Error('Static Quick Peek implies animated repetition');await screenshot('quick-static-unavailable','body');}
  else{for(const view of ['front','side']){if(view==='side')await page.locator('[data-view=side]').click();await page.waitForFunction(()=>document.querySelector('video').readyState>=2);await page.locator('video').evaluate(v=>v.play());await page.waitForTimeout(150);const v=await page.locator('video').evaluate(v=>({width:v.videoWidth,height:v.videoHeight,loop:v.loop,time:v.currentTime}));if(v.width!==320||v.height!==320||!v.loop||v.time<=0)throw Error('Quick Peek dimensions/loop/playback failed');const path=final+`/quick-${view}.mp4`;report.file_sha256[path]=await hash(path);await screenshot('quick-'+view,'body');}}
  const previewRequests=requests.slice(begin);if(previewRequests.some(url=>/\.glb(?:\?|$)|three\.module|viewer\.js/.test(url)))throw Error('Quick Peek loaded 3D');report.preview={state,requests:previewRequests};
 }
 if(previewOnly){await preview();}
 else{
  await page.goto(root);await ready();if(requests.some(url=>url.endsWith('.glb')))throw Error('Gallery eagerly loaded GLB');
  report.gallery={glb_requests:0,resources:await page.evaluate(()=>window.equipment.resources())};await screenshot('gallery','body');
  for(const id of ['dumbbell','kettlebell','barbell']){
   await page.locator('#'+id).click();await ready();const state=await page.evaluate(()=>window.equipment.state());if(state.selectedId!==id||state.mode!=='inspect')throw Error('Catalog item did not activate');
   await page.locator('#size').fill('110');await page.locator('#size').dispatchEvent('input');if(Math.abs((await page.evaluate(()=>window.equipment.state())).scale-1.1)>1e-8)throw Error('Inspection scale failed');await page.locator('#size').fill('100');await page.locator('#size').dispatchEvent('input');
   if(id!=='dumbbell'&&(!await page.locator('#grip-wrap').isHidden()||!await page.locator('#demo').isDisabled()))throw Error('Grip offered for incompatible equipment');
   await screenshot('catalog-'+id,'body');
  }
  await page.locator('#dumbbell').click();await ready();await page.locator('#choose-demo').click();await ready();
  if((await page.evaluate(()=>window.equipment.state())).grip!=='shaft')throw Error('Default grip changed');
  await page.locator('#play').click();await page.waitForTimeout(150);const state=await page.evaluate(()=>window.equipment.state());await page.evaluate(()=>window.equipment.pause());if(!state.playing||state.phase<=0)throw Error('Existing shaft playback failed');
  if(!catalogOnly){
   await page.locator('#grip').selectOption('head-support');await ready();
   const selected=await page.evaluate(()=>window.equipment.state());if(selected.grip!=='head-support'||selected.staticPrototype!==(metadata.staticPrototype===true))throw Error('Wrong grip/metadata selected');
   if(selected.staticPrototype){if(!await page.locator('#play').isDisabled()||!await page.locator('#scrub').isDisabled()||!await page.locator('#prototype-notice').isVisible())throw Error('Static controls imply animation');await page.evaluate(()=>window.equipment.seek(.5));if((await page.evaluate(()=>window.equipment.state())).phase!==0)throw Error('Static pose exposes fake phase');}
   report.displayed_statuses=await page.locator('#approval-status').innerText();await screenshot('head-support-ui','body');
   // Exercise the real selector both ways; latest rapid selection wins.
   await page.locator('#grip').selectOption('shaft');await ready();await page.locator('#grip').selectOption('head-support');await ready();
   await page.evaluate(()=>Promise.all([window.equipment.setGrip('shaft'),window.equipment.setGrip('head-support'),window.equipment.setGrip('shaft')]));
   if((await page.evaluate(()=>window.equipment.state())).grip!=='shaft')throw Error('Rapid grip selection race failed');
   for(let cycle=0;cycle<3;cycle++){for(const grip of ['head-support','shaft']){await page.evaluate(grip=>window.equipment.setGrip(grip),grip);const r=await page.evaluate(()=>window.equipment.resources());if(r.cacheKeys.length>2||r.activeMixers>1)throw Error('Grip resource bound exceeded');report.resources.push({cycle,grip,...r});}}
   const a=report.resources.at(-1),b=report.resources[1];if(a.geometries>b.geometries||a.textures>b.textures||a.programs>b.programs)throw Error('Repeated grip transitions leaked GPU resources');
   // Both variations use the exact same viewer, phase, camera coordinates and lighting.
   const cameras=['front','side','three','grip','front-close','thumb-side'];report.matched_cameras=[];
   for(const grip of ['shaft','head-support']){
    await page.goto(root+'?capture&demo&grip='+grip);await ready();
    for(const pixels of [960,320]){await size(pixels);for(const view of cameras){await page.evaluate(view=>{window.equipment.pause();window.equipment.seek(0);window.equipment.view(view);},view);const state=await page.evaluate(()=>window.equipment.state());report.matched_cameras.push({grip,pixels,view,camera:state.camera,target:state.target,phase:state.phase});await screenshot(`${grip}-${view}-${pixels}`);}}
    const staticPose=await page.evaluate(()=>window.equipment.staticPrototype);for(const phase of staticPose?[0]:[0,.25,.5,.75,1,.123,.337])await sample(grip,phase);
   }
   for(const current of report.matched_cameras.filter(c=>c.grip==='head-support')){const old=report.matched_cameras.find(c=>c.grip==='shaft'&&c.pixels===current.pixels&&c.view===current.view);if(JSON.stringify([old.camera,old.target,old.phase])!==JSON.stringify([current.camera,current.target,current.phase]))throw Error('Unmatched comparison cameras');}
   if(frames){
    const target=final+'/frames/'+run;await mkdir(final+'/frames',{recursive:true});await mkdir(target);await size(640);
    const duration=await page.evaluate(()=>window.equipment.duration),fps=30,count=Math.round(duration*fps);if(!(duration>0&&count>0))throw Error('No animation interval');
    for(const view of ['front','side']){await mkdir(target+'/'+view);await page.evaluate(view=>window.equipment.view(view),view);for(let i=0;i<count;i++){await page.evaluate(phase=>window.equipment.seek(phase),i/count);await page.locator('#canvas-wrap').screenshot({path:`${target}/${view}/${String(i).padStart(4,'0')}.png`});}}
    report.frames={path:target,fps,frame_count:count,duration,endpoint:'duplicate endpoint omitted'};
   }
   if(metadata.staticPrototype===true)await preview();else report.preview={status:'NOT_RUN',reason:'Run --preview-only with a new run label after encoding final videos.'};
  }
  if(catalogOnly){await page.evaluate(()=>window.equipment.dispose());report.disposed=await page.evaluate(()=>window.equipment.resources());if(report.disposed.cacheKeys.length||report.disposed.activeMixers||report.disposed.geometries||report.disposed.textures)throw Error('Disposal retained resources');}
 }
 await Promise.all(responseReads);
 for(const [path,before] of Object.entries(initial))if(await hash(path)!==before)throw Error('Input changed during capture: '+path);
 if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';report.browser=browser.version();
}catch(error){report.errors.push(error.stack);throw error;}finally{await writeFile(out+'/report.json',JSON.stringify(report,null,2));await browser?.close();server.kill();}
