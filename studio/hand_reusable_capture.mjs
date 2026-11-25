import {chromium} from 'playwright';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const run=process.argv[2]||'deform-reusable-portable',label=process.argv[3]||'live-reviewed';
if(!/^deform-[a-z0-9-]+$/.test(run)||!/^live-[a-z0-9-]+$/.test(label))throw Error('Invalid capture path');
const root='outputs/hand-capabilities/'+run,out=root+'/'+label;await mkdir(out);
const hash=async p=>createHash('sha256').update(await readFile(p)).digest('hex');
const expected=JSON.parse(await readFile(root+'/live-reference.json'));
if(expected.manifest_sha256!==await hash(root+'/manifest.json'))throw Error('Stale live reference');
const report={status:'FAIL',errors:[],poses:[],checks:[],screenshots:[],videos:[],inputs:{}};
for(const p of ['studio/hand-deformation.html','studio/hand_deformation_viewer.js','studio/hand_pose_driver.js','studio/hand_exact_reference.js','studio/hand_reusable_capture.mjs',root+'/manifest.json',root+'/live-reference.json'])report.inputs[p]=await hash(p);
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
try{
 const page=await browser.newPage({viewport:{width:1440,height:1180}});page.on('pageerror',e=>report.errors.push(e.message));await page.goto('http://127.0.0.1:8765/studio/hand-deformation.html?run='+run);
 await page.locator('#motion').selectOption('full');await page.locator('#load').click();await page.waitForFunction(()=>handLab.ready||handLab.error);
 if(await page.evaluate(()=>handLab.error))throw Error(await page.evaluate(()=>handLab.error));
 if(await page.locator('#digit option').count()!==4)throw Error('Invalid digit controls');
 const error=(actual,goal)=>Math.max(...actual.map((p,i)=>Math.hypot(...p.map((v,k)=>v-goal[i][k]))));
 const points=side=>page.evaluate(({side,ids})=>handLab.points(side,ids),{side,ids:expected.indices});
 for(const sample of expected.samples){
  await page.locator('#exact').uncheck();await page.evaluate(p=>handLab.pose(p),sample.pose);
  const original=error(await points(0),sample.original),compact=error(await points(1),sample.compact);
  await page.locator('#exact').check();const exact=error(await points(1),sample.exact);
  report.poses.push({pose:sample.pose,vertices:expected.indices.length,original_error_m:original,compact_error_m:compact,exact_reference_error_m:exact});
  if(Math.max(original,compact,exact)>1e-5)throw Error('Live pose representation correspondence failed');
 }
 await page.locator('#exact').uncheck();await page.evaluate(()=>handLab.seek(3));const held=await points(1);await page.evaluate(()=>handLab.seek(3));if(error(await points(1),held)>1e-8)throw Error('Repeated seek changed held pose');
 await page.evaluate(()=>handLab.seek(2.8));const a=await points(1);await page.evaluate(()=>handLab.seek(2.9));if(error(await points(1),a)>1e-8)throw Error('Constant hold changed pose');
 await page.evaluate(()=>handLab.pose({'finger3-1.L':24.8,'finger3-2.L':79.6,'finger3-3.L':34.1}));await page.evaluate(()=>handLab.seek(0));if(error(await points(1),expected.samples[0].compact)>1e-5)throw Error('Live-to-playback restoration failed');
 report.checks.push('Repeated seeks, constant holds and live-to-baked restoration pass');
 for(const view of ['palm','dorsal','side','three'])for(const exact of [false,true]){
  await page.locator('#exact').setChecked(exact);await page.evaluate(view=>{handLab.seek(3);handLab.view(view);},view);const path=out+'/'+view+(exact?'-exact':'-compact')+'.png';await page.screenshot({path,fullPage:true});report.screenshots.push({path,sha256:await hash(path)});
 }
 await page.locator('#wireframe').check();await page.screenshot({path:out+'/wireframe.png',fullPage:true});await page.locator('#wireframe').uncheck();
 report.resources=await page.evaluate(()=>handLab.resources());
 report.performance=[];
 for(const exact of [false,true]){
  await page.locator('#exact').setChecked(exact);await page.locator('#play').click();
  const intervals=await page.evaluate(()=>new Promise(resolve=>{const values=[];let last=performance.now();function step(now){values.push(now-last);last=now;if(values.length===90)resolve(values.slice(10));else requestAnimationFrame(step);}requestAnimationFrame(step);}));await page.locator('#play').click();intervals.sort((a,b)=>a-b);report.performance.push({exact,raf_interval_ms_p50:intervals[40],raf_interval_ms_p95:intervals[76],scope:'Observed headless desktop rAF intervals, not isolated GPU timing'});
 }
 // Actual CPU-reference loops, distinct from standard compact GLB videos.
 await page.locator('#exact').check();
 for(const view of (process.argv.includes('--no-video')?[]:['palm','side'])){
  const frames=out+'/exact-'+view+'-frames';await mkdir(frames);await page.evaluate(view=>{handLab.capture(1,320);handLab.view(view);},view);
  for(let i=0;i<180;i++){await page.evaluate(t=>handLab.seek(t),i/30);await page.locator('article.chosen canvas').screenshot({path:frames+'/'+String(i).padStart(4,'0')+'.png'});}
  const path=out+'/exact-'+view+'.mp4';execFileSync('ffmpeg',['-n','-v','error','-framerate','30','-i',frames+'/%04d.png','-frames:v','180','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',path],{windowsHide:true});report.videos.push({path,sha256:await hash(path),frames:180,fps:30,seconds:6,dimensions:[320,320]});
 }
 await page.evaluate(()=>{document.body.classList.remove('capture');document.querySelectorAll('.surface').forEach(s=>{s.style.width='';s.style.height='';});window.dispatchEvent(new Event('resize'));});
 const before=await page.evaluate(()=>handLab.resources());await page.locator('#load').click();await page.waitForFunction(()=>handLab.ready||handLab.error);const after=await page.evaluate(()=>handLab.resources());if(after.some((s,i)=>s.geometries>before[i].geometries||s.textures>before[i].textures))throw Error('Reference resource growth');report.lifecycle={before,after};
 await writeFile(out+'/preview.html','<!doctype html><meta charset="utf-8"><title>Exact reference loops</title><h1>Development-only expanded-weight DQS reference</h1><p>Full-hand deformation remains partial. Not approved exercise or anatomical instruction.</p>'+report.videos.map(v=>'<video width="320" height="320" controls muted loop playsinline src="'+v.path.split('/').pop()+'"></video>').join(''));
 for(const [p,digest]of Object.entries(report.inputs))if(await hash(p)!==digest)throw Error('Input changed '+p);
 if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';
}catch(e){report.errors.push(String(e));process.exitCode=1;}finally{await browser.close();await writeFile(out+'/report.json',JSON.stringify(report,null,2));}
