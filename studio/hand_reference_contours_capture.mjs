/** Actual exact-reference playback, matched cameras and video-only review. */
import {chromium} from 'playwright';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const run=process.argv[2],label=process.argv[3]||'capture-reviewed';
const reuseVideos=process.argv.includes('--reuse-videos');
if(!/^deform-[a-z0-9-]+$/.test(run)||!/^capture-[a-z0-9-]+$/.test(label))throw Error('Invalid run');
const root='outputs/hand-capabilities/'+run,out=root+'/'+label;await mkdir(out);
const sha=async p=>createHash('sha256').update(await readFile(p)).digest('hex');
const reference=JSON.parse(await readFile(root+'/reference-browser.json'));
if(reference.manifest_sha256!==await sha(root+'/manifest.json'))throw Error('Stale reference');
const report={status:'FAIL',errors:[],cases:[],screenshots:[],videos:[],inputs:{}};
for(const p of ['studio/hand_deformation_viewer.js','studio/hand_exact_reference.js','studio/hand_reference_contours_capture.mjs',root+'/manifest.json',root+'/reference-browser.json',root+'/reference-validation.json'])report.inputs[p]=await sha(p);
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
try{
 const page=await browser.newPage({viewport:{width:1440,height:1120}});page.on('pageerror',e=>report.errors.push(e.message));
 await page.goto('http://127.0.0.1:8765/studio/hand-deformation.html?run='+run);
 const load=async mode=>{await page.evaluate(()=>{document.body.classList.remove('capture');document.querySelectorAll('.surface').forEach(s=>{s.style.width='';s.style.height='';});});await page.locator('#motion').selectOption(mode);await page.locator('#load').click();await page.waitForFunction(()=>handLab.ready||handLab.error);if(await page.evaluate(()=>handLab.error))throw Error(await page.evaluate(()=>handLab.error));};
 for(const mode of ['full','heldout']){
  await load(mode);
  for(const [side,id] of [[0,mode+'-original'],[1,mode+'-compact']]){
   const expected=reference.cases[id];let error=0;
   for(const sample of expected.samples){await page.evaluate(t=>handLab.seek(t),sample.time);const actual=await page.evaluate(({side,ids})=>handLab.points(side,ids),{side,ids:expected.indices});error=Math.max(error,...actual.map((p,i)=>Math.hypot(...p.map((v,k)=>v-sample.positions[i][k]))));}
   if(error>1e-5)throw Error(id+' parity '+error);report.cases.push({id,vertices:expected.indices.length,phases:expected.samples.length,maximum_error_m:error});
  }
 }
 await load('full');await page.evaluate(()=>handLab.seek(3));
 for(const view of ['palm','dorsal','side','three']){
  await page.evaluate(v=>handLab.view(v),view);const p=out+'/'+view+'-comparison.png';await page.screenshot({path:p,fullPage:true});report.screenshots.push({path:p,sha256:await sha(p)});
 }
 if(!reuseVideos)for(const [side,name]of [[0,'baseline'],[1,'candidate']])for(const view of ['palm','side']){
  await page.evaluate(({side,view})=>{handLab.capture(side,320);handLab.view(view);},{side,view});const frames=out+'/'+name+'-'+view+'-frames';await mkdir(frames);
  for(let i=0;i<180;i++){await page.evaluate(t=>handLab.seek(t),i/30);await page.locator('article.chosen canvas').screenshot({path:frames+'/'+String(i).padStart(4,'0')+'.png'});}
  const path=out+'/'+name+'-'+view+'.mp4';execFileSync('ffmpeg',['-n','-v','error','-framerate','30','-i',frames+'/%04d.png','-frames:v','180','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',path],{windowsHide:true});
  const probe=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-show_format','-of','json',path],{encoding:'utf8',windowsHide:true}));const stream=probe.streams[0];if(stream.width!==320||stream.height!==320||Number(stream.nb_frames)!==180||Number(probe.format.duration)!==6)throw Error('Bad MP4');
  report.videos.push({path,sha256:await sha(path),width:320,height:320,frames:180,duration:6});
 }
 if(reuseVideos)for(const name of ['baseline-palm','baseline-side','candidate-palm','candidate-side']){
  const path=root+'/capture-reviewed/'+name+'.mp4';const probe=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-show_format','-of','json',path],{encoding:'utf8',windowsHide:true}));const stream=probe.streams[0];if(stream.width!==320||stream.height!==320||Number(stream.nb_frames)!==180||Number(probe.format.duration)!==6)throw Error('Invalid recovered MP4');
  report.videos.push({path,sha256:await sha(path),width:320,height:320,frames:180,duration:6,recovered:true});
 }
 await load('full');await page.evaluate(()=>handLab.seek(3));const before=await page.evaluate(()=>handLab.resources());await load('full');const after=await page.evaluate(()=>handLab.resources());if(after.some((r,i)=>r.geometries>before[i].geometries||r.textures>before[i].textures))throw Error('Resource growth');report.resources={before,after};
 await page.evaluate(()=>handLab.pose({'finger3-2.L':84,'finger3-3.L':49}));if(!(await page.locator('#right .result').textContent()).includes('NOT VALIDATED'))throw Error('Live pose inherited clip PASS');
 await page.evaluate(()=>handLab.seek(3));await page.locator('#next').click();if(Math.abs(await page.evaluate(()=>handLab.time)-(3+1/30))>1e-8)throw Error('Frame step');await page.locator('#play').click();await page.waitForFunction(()=>handLab.time>3.2);await page.locator('#play').click();
 const requests=[];const preview=await browser.newPage();preview.on('request',r=>requests.push(r.url()));
 await writeFile(out+'/preview.html','<!doctype html><meta charset="utf-8"><title>Exact hand reference loops</title><style>body{background:#101722;color:white;font:16px system-ui}section{display:inline-block;margin:12px}</style><h1>Experimental exact-reference hand loops</h1><p>Scoped deformation improvement; natural fist and human approval remain pending. No exercise instruction.</p>'+report.videos.map(v=>'<section><p>'+v.path.split('/').pop()+'</p><video controls muted loop playsinline preload="metadata" width="320" height="320" src="'+(reuseVideos?'../capture-reviewed/':'')+v.path.split('/').pop()+'"></video></section>').join(''));
 await preview.goto('http://127.0.0.1:8765/'+out+'/preview.html');await preview.waitForFunction(()=>[...document.querySelectorAll('video')].every(v=>v.readyState>=1));await preview.locator('video').first().evaluate(v=>v.play());await preview.waitForFunction(()=>document.querySelector('video').currentTime>.1);if(requests.some(p=>/\.glb|three.*js/.test(p)))throw Error('Preview loaded3D');report.video_only=true;
 for(const [p,h]of Object.entries(report.inputs))if(await sha(p)!==h)throw Error('Changed input '+p);if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';
}catch(e){report.errors.push(String(e));process.exitCode=1;}
finally{await browser.close();await writeFile(out+'/report.json',JSON.stringify(report,null,2));}
