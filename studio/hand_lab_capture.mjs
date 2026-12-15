/** Actual local-browser parity, overlays, lifecycle and deterministic MP4 capture. */
import {chromium} from 'playwright';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const run=process.argv[2]||'deform-02',label=process.argv[3]||'capture';
if(!/^deform-[a-z0-9-]+$/.test(run)||!/^capture(?:-[a-z0-9-]+)?$/.test(label))throw Error('Invalid output path');
const root='outputs/hand-capabilities/'+run,out=root+'/'+label;await mkdir(out);
const sha=async p=>createHash('sha256').update(await readFile(p)).digest('hex'),manifest=JSON.parse(await readFile(root+'/manifest.json')),reference=JSON.parse(await readFile(root+'/browser-reference.json'));
if(reference.manifest_sha256!==await sha(root+'/manifest.json'))throw Error('Stale browser reference');
const reusable=manifest.reusable===true,refined=reusable||manifest.cases.some(x=>x.id==='pip-centred-wide-dqs'),makeVideos=!process.argv.includes('--no-video');
const report={status:'FAIL',errors:[],cases:[],screenshots:[],videos:[],inputs:{},scope:'BrowserCPUskinned+morphed vertex correspondence and rendered evidence; no anatomical approval'};
for(const p of ['studio/hand-deformation.html','studio/hand_deformation_viewer.js','studio/hand_lab_capture.mjs','studio/hand_pose_driver.js','studio/hand_exact_reference.js',root+'/manifest.json',root+'/browser-reference.json',root+'/lab-validation.json'])report.inputs[p]=await sha(p);
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
try{
 const page=await browser.newPage({viewport:{width:1440,height:1120}});page.on('pageerror',e=>report.errors.push(e.message));await page.goto('http://127.0.0.1:8765/studio/hand-deformation.html?run='+run);
 const load=async(mode,variant)=>{await page.evaluate(()=>document.body.classList.remove('capture'));await page.locator('#motion').selectOption(mode);await page.locator('#variant').selectOption(variant);await page.locator('#load').click();await page.waitForFunction(()=>window.handLab?.ready||window.handLab?.error,{},{timeout:120000});const error=await page.evaluate(()=>handLab.error);if(error)throw Error(error);};
 const shot=async name=>{const p=out+'/'+name+'.png';await page.locator('article.chosen .surface').screenshot({path:p});report.screenshots.push({path:p,sha256:await sha(p)});};
 const seen=new Set();
 for(const row of manifest.cases.filter(x=>!x.id.endsWith('-original'))){
  const split=row.id.indexOf('-'),mode=row.id.slice(0,split),variant=row.id.slice(split+1),start=performance.now();await load(mode,variant);const loadMs=performance.now()-start;
  for(const [side,id]of [[0,mode+'-original'],[1,row.id]]){
   if(seen.has(id))continue;seen.add(id);const expected=reference.cases[id];const record={id,maximum_vertex_error_m:0,load_pair_ms:loadMs};
   for(const sample of expected.samples){await page.evaluate(t=>handLab.seek(t),sample.time);const actual=await page.evaluate(({side,ids})=>handLab.points(side,ids),{side,ids:expected.indices});const error=Math.max(...actual.map((p,i)=>Math.hypot(...p.map((v,k)=>v-sample.positions[i][k]))));record.maximum_vertex_error_m=Math.max(record.maximum_vertex_error_m,error);if(error>1e-5)throw Error(id+' browser morph/skin parity '+error);}
   await page.evaluate(()=>handLab.seek(3));for(const view of ['palm','side','three','joint'])for(const size of [960,320]){await page.evaluate(({side,size,view})=>{handLab.capture(side,size);handLab.view(view);},{side,size,view});await shot(id+'-'+view+'-'+size);}
   report.cases.push(record);console.log(id,record.maximum_vertex_error_m);
   if(refined&&makeVideos&&['pip-original','pip-centred-wide-dqs','full-original','full-hand-wide-dqs','pip-compact','full-compact'].includes(id)){
    for(const view of (reusable?['palm','side']:['three','joint'])){const frames=out+'/'+id+'-'+view+'-frames';await mkdir(frames);await page.evaluate(({side,view})=>{handLab.capture(side,320);handLab.view(view);},{side,view});const costs=[];
     for(let i=0;i<180;i++){const start=performance.now();await page.evaluate(t=>handLab.seek(t),i/30);costs.push(performance.now()-start);await page.locator('article.chosen canvas').screenshot({path:frames+'/'+String(i).padStart(4,'0')+'.png'});}
     const path=out+'/'+id+'-'+view+'.mp4';execFileSync('ffmpeg',['-n','-v','error','-framerate','30','-i',frames+'/%04d.png','-frames:v','180','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',path],{windowsHide:true});const p=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-show_format','-of','json',path],{encoding:'utf8',windowsHide:true})),s=p.streams.find(s=>s.codec_type==='video');if(s.width!==320||s.height!==320||Number(s.nb_frames)!==180||Math.abs(Number(p.format.duration)-6)>.001)throw Error('Invalid preview');costs.sort((a,b)=>a-b);report.videos.push({id,view,path,sha256:await sha(path),frames:180,fps:30,seconds:6,dimensions:[320,320],browser_seek_roundtrip_ms_p50:costs[90],browser_seek_roundtrip_ms_p95:costs[171]});
    }
   }
  }
 }
 await page.evaluate(()=>{document.body.classList.remove('capture');document.querySelectorAll('.surface').forEach(s=>{s.style.width='';s.style.height='';});window.dispatchEvent(new Event('resize'));handLab.seek(3);});
 for(const overlay of ['weight','strain']){await page.locator('#overlay').selectOption(overlay);await page.locator('#skeleton').check();await page.locator('#edges').check();await page.evaluate(()=>handLab.view('joint'));const p=out+'/'+overlay+'-comparison.png';await page.screenshot({path:p,fullPage:true});report.screenshots.push({path:p,sha256:await sha(p)});}
 await page.locator('#overlay').selectOption('none');await page.locator('#edges').uncheck();await page.locator('#skeleton').uncheck();await page.locator('#next').click();if(Math.abs(await page.evaluate(()=>handLab.time)-(3+1/30))>1e-8)throw Error('Frame step');await page.locator('#play').click();await page.waitForFunction(()=>handLab.time>3.2);await page.locator('#play').click();const paused=await page.evaluate(()=>handLab.time);await page.waitForTimeout(150);if(await page.evaluate(()=>handLab.time)!==paused)throw Error('Pause failed');
 const variant=reusable?'compact':refined?'centred-wide-dqs':'corrective';await load('pip',variant);const before=await page.evaluate(()=>handLab.resources());await load('pip',variant);const after=await page.evaluate(()=>handLab.resources());if(after.some((s,i)=>s.geometries>before[i].geometries||s.textures>before[i].textures||s.programs>before[i].programs))throw Error('Resource growth');report.resources={before,after};
 await page.evaluate(()=>{handLab.seek(3);handLab.view('three');});await page.screenshot({path:out+'/viewer.png',fullPage:true});report.screenshots.push({path:out+'/viewer.png',sha256:await sha(out+'/viewer.png')});
 const html='<!doctype html><meta charset="utf-8"><title>Experimental hand loops</title><style>body{background:#101722;color:#eee;font:16px system-ui}section{display:inline-block;margin:12px}a{color:#ffbf7d}</style><h1>Experimental hand loops — human review pending</h1><p>Corrected PIP is a limited technical result. Full-hand transfer is rejected. No exercise instruction.</p>'+report.videos.map(v=>'<section><p>'+v.id+' · '+v.view+'</p><video width="320" height="320" controls muted loop playsinline preload="metadata" src="'+v.path.split('/').pop()+'"></video></section>').join('');await writeFile(out+'/preview.html',html);
 if(report.videos.length){const requests=[];const preview=await browser.newPage();preview.on('request',r=>requests.push(r.url()));await preview.goto('http://127.0.0.1:8765/'+out+'/preview.html');await preview.waitForFunction(()=>[...document.querySelectorAll('video')].every(v=>v.readyState>=1));await preview.locator('video').first().evaluate(v=>v.play());await preview.waitForFunction(()=>document.querySelector('video').currentTime>.1);if(requests.some(x=>/\.glb|three.*js/.test(x)))throw Error('Preview loaded3D');report.video_only=true;await preview.close();}
 for(const [path,digest]of Object.entries(report.inputs))if(await sha(path)!==digest)throw Error('Changed input '+path);if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';
}catch(e){report.errors.push(String(e));process.exitCode=1;}finally{await browser.close();await writeFile(out+'/report.json',JSON.stringify(report,null,2));}
