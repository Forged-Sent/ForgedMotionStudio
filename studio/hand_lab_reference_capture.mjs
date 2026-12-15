import {chromium} from 'playwright';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const label=process.argv[2]||'capture-reviewed';
if(!/^capture-[a-z0-9-]+$/.test(label))throw Error('Invalid evidence label');
const run=process.argv[3]||'deform-reference';
if(!/^deform-reference[a-z0-9-]*$/.test(run))throw Error('Invalid reference run');
const root='outputs/hand-capabilities/'+run,out=root+'/'+label;
await mkdir(out);
const report={status:'FAIL',errors:[],cases:[],screenshots:[],inputs:{}};
const hash=async p=>createHash('sha256').update(await readFile(p)).digest('hex');
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
try{
 const page=await browser.newPage({viewport:{width:1600,height:1300}});
 page.on('pageerror',e=>report.errors.push(e.message));
 await page.goto('http://127.0.0.1:8765/'+root+'/review.html');
 for(const motion of ['middle-pip','combined-fingers']){
  if(motion!=='middle-pip')await page.locator('#motion').selectOption(motion);
  await page.waitForFunction(()=>[...document.querySelectorAll('iframe')].length===2&&[...document.querySelectorAll('iframe')].every(f=>f.contentWindow.handCapabilities?.ready));
  await page.locator('#time').evaluate(e=>{e.value='3';e.dispatchEvent(new Event('input'));});
  const states=await page.evaluate(()=>[...document.querySelectorAll('iframe')].map(f=>({state:f.contentWindow.handCapabilities.state(),render:f.contentWindow.handCapabilities.renderCheck(),status:f.contentWindow.handCapabilities.displayedStatuses})));
  report.cases.push({motion,states});
  for(let i=0;i<states.length;i++){
   const s=states[i];if(s.state.id!==motion+(i?'-preserve-volume':'-lbs')||Math.abs(s.state.time-3)>1e-8||s.render.foregroundFraction<.01)throw Error('Reference render/selection/scrub mismatch');
   if(!s.status.Technical.startsWith('FAIL')||s.status['Bilateral progression']!=='BLOCKED')throw Error('Reference failure gate lost');
  }
  for(const view of ['palm','dorsal','side','three']){
   await page.evaluate(view=>{for(const f of document.querySelectorAll('iframe'))f.contentWindow.handCapabilities.view(view);},view);
   const path=out+'/'+motion+'-'+view+'.png';await page.screenshot({path,fullPage:true});report.screenshots.push({path,sha256:await hash(path)});
  }
  await page.locator('#play').click();await page.waitForFunction(()=>[...document.querySelectorAll('iframe')].every(f=>f.contentWindow.handCapabilities.state().time>3.1));
  await page.locator('#play').click();
  if(await page.evaluate(()=>[...document.querySelectorAll('iframe')].some(f=>f.contentWindow.handCapabilities.state().playing)))throw Error('Pause failed');
 }
 for(const p of ['studio/hand_lab_reference_capture.mjs','studio/hand_lab_reference_view.py','studio/hand-capabilities.html',root+'/review.html',root+'/manifest.json',root+'/validation.json'])report.inputs[p]=await hash(p);
 if(report.errors.length)throw Error(report.errors.join('\n'));
 report.status='PASS';report.scope='Reference loading, rendering, camera presets, shared scrub/play/pause and failure labels. Not native continuous-motion parity or anatomical approval.';
}catch(e){report.errors.push(String(e));process.exitCode=1;}finally{await browser.close();await writeFile(out+'/report.json',JSON.stringify(report,null,2));}
