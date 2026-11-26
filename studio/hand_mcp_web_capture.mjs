/** Inspect actual portable diagnostic exports and preserve matched review views. */
import {chromium} from 'playwright';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const run=process.argv[2],label=process.argv[3]||'capture-reviewed';
if(!/^deform-[a-z0-9-]+$/.test(run)||!/^capture-[a-z0-9-]+$/.test(label))throw Error('Invalid run');
const root='outputs/hand-capabilities/'+run,out=root+'/'+label;await mkdir(out);
const sha=async p=>createHash('sha256').update(await readFile(p)).digest('hex');
const expected=JSON.parse(await readFile(root+'/web-browser.json'));
if(expected.manifest_sha256!==await sha(root+'/manifest.json'))throw Error('Stale reference');
const report={status:'FAIL',errors:[],cases:[],screenshots:[],inputs:{}};
for(const p of ['studio/hand_deformation_viewer.js','studio/hand_mcp_web_capture.mjs',root+'/manifest.json',root+'/web-browser.json'])report.inputs[p]=await sha(p);
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
try{
 const page=await browser.newPage({viewport:{width:1440,height:1200}});page.on('pageerror',e=>report.errors.push(e.message));
 await page.goto('http://127.0.0.1:8765/studio/hand-deformation.html?run='+run);
 const load=async mode=>{
  await page.evaluate(()=>{document.body.classList.remove('capture');document.querySelectorAll('.surface').forEach(s=>{s.style.width='';s.style.height='';});});
  await page.locator('#motion').selectOption(mode);await page.locator('#load').click();await page.waitForFunction(()=>handLab.ready||handLab.error);
  if(await page.evaluate(()=>handLab.error))throw Error(await page.evaluate(()=>handLab.error));
 };
 const shot=async name=>{const path=out+'/'+name+'.png';await page.screenshot({path,fullPage:true});report.screenshots.push({path,sha256:await sha(path)});};
 for(const mode of ['open','index','middle','both','pipdip','full']){
  const start=Date.now();await load(mode);
  for(const [side,variant]of [[0,'original'],[1,'native']]){
   const id=mode+'-'+variant,ref=expected.cases[id];let error=0;
   for(const sample of ref.samples){await page.evaluate(t=>handLab.seek(t),sample.time);const actual=await page.evaluate(({side,ids})=>handLab.points(side,ids),{side,ids:ref.indices});for(let i=0;i<actual.length;i++)error=Math.max(error,Math.hypot(...actual[i].map((v,k)=>v-sample.positions[i][k])));}
   if(error>1e-5)throw Error(id+' browser parity');report.cases.push({id,vertices:ref.indices.length,phases:ref.samples.length,maximum_error_m:error});
  }
  report.cases.at(-1).pair_load_and_check_ms=Date.now()-start;
  for(const view of ['palm','dorsal','side','three','web','forearm','context']){
   await page.evaluate(v=>handLab.view(v),view);await shot(mode+'-'+view);
  }
  if(['open','middle','full'].includes(mode)){
   await page.locator('#witness').uncheck();await page.evaluate(()=>handLab.view('web'));await shot(mode+'-web-unmarked');await page.locator('#witness').check();
   for(const [side,name]of [[0,'original'],[1,'native']]){
    await page.evaluate(side=>{handLab.capture(side,320);handLab.view('palm');},side);
    const path=out+'/'+mode+'-'+name+'-320.png';await page.locator('article.chosen .surface').screenshot({path});report.screenshots.push({path,sha256:await sha(path)});
    await page.evaluate(()=>{const w=document.getElementById('witness'),s=document.getElementById('silhouette');w.checked=false;w.onchange();s.checked=true;s.onchange();});const silhouette=out+'/'+mode+'-'+name+'-silhouette320.png';await page.locator('article.chosen canvas').screenshot({path:silhouette});report.screenshots.push({path:silhouette,sha256:await sha(silhouette)});await page.evaluate(()=>{const w=document.getElementById('witness'),s=document.getElementById('silhouette');s.checked=false;s.onchange();w.checked=true;w.onchange();});
   }
  }
 }
 await load('middle');await page.evaluate(()=>handLab.view('web'));const before=await page.evaluate(()=>handLab.resources());
 for(let i=0;i<3;i++)await load(i%2?'full':'middle');await load('middle');const after=await page.evaluate(()=>handLab.resources());
 if(after.some((r,i)=>r.geometries>before[i].geometries||r.textures>before[i].textures))throw Error('Resource growth');report.resources={before,after};
 const cameraBefore=await page.evaluate(()=>document.querySelector('#left canvas').toDataURL());await page.locator('#left canvas').hover();await page.mouse.down();await page.mouse.move(450,650,{steps:8});await page.mouse.up();
 if(await page.evaluate(()=>document.querySelector('#left canvas').toDataURL())===cameraBefore)throw Error('Camera did not rotate');report.rotation=true;
 for(const [p,h]of Object.entries(report.inputs))if(await sha(p)!==h)throw Error('Changed input '+p);
 if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';
 await writeFile(out+'/review.html','<!doctype html><meta charset="utf-8"><title>MCP web comparison</title><style>body{background:#101722;color:white;font:16px system-ui}img{max-width:100%}a{color:#ffc080}</style><h1>Experimental MCP web comparison</h1><p>Static portable poses. Technical metrics do not establish natural anatomy. Human approval pending; bilateral and Handhold blocked.</p><p><a href="../../../../studio/hand-deformation.html?run='+run+'">Interactive comparison</a></p>'+report.screenshots.filter(s=>/-(web|palm|dorsal|side|three|forearm|320|silhouette320)\.png$/.test(s.path)).map(s=>'<p>'+s.path.split('/').pop()+'</p><img loading="lazy" src="'+s.path.split('/').pop()+'">').join(''));
}catch(e){report.errors.push(String(e));process.exitCode=1;}
finally{await browser.close();await writeFile(out+'/report.json',JSON.stringify(report,null,2));}
