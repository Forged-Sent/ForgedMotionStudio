import {chromium} from 'playwright';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const label=process.argv[2]||'viewer-capture';if(!/^viewer-[a-z0-9-]+$/.test(label))throw Error('Invalid capture label');
const out='outputs/hand-research/'+label;await mkdir(out);
const report={status:'FAIL',errors:[],checks:[],screenshots:[]};
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
try{
 const page=await browser.newPage({viewport:{width:1440,height:1100}});page.on('pageerror',e=>report.errors.push(e.message));
 await page.goto('http://127.0.0.1:8765/studio/hand-research.html');await page.waitForFunction(()=>window.handResearch?.ready);
 const shot=async name=>{const p=out+'/'+name+'.png';await page.screenshot({path:p,fullPage:true});report.screenshots.push({path:p,sha256:createHash('sha256').update(await readFile(p)).digest('hex')});};
 await shot('comparison');await page.locator('#load').click();await page.waitForFunction(()=>[...document.querySelectorAll('iframe')].every(f=>f.contentWindow.handCapabilities?.ready));
 const contact=await page.evaluate(()=>[...document.querySelectorAll('iframe')].map(f=>f.contentWindow.handCapabilities.state()));if(contact.map(x=>x.id).join()!=='baseline,handhold')throw Error('Wrong matched endpoints');report.checks.push('matched endpoints loaded');
 await page.locator('#mode').selectOption('cycle');await page.locator('#load').click();await page.waitForFunction(()=>[...document.querySelectorAll('iframe')].every(f=>f.contentWindow.handCapabilities?.ready));
 await page.locator('#next').click();let t=await page.evaluate(()=>[...document.querySelectorAll('iframe')].map(f=>f.contentWindow.handCapabilities.state().time));if(t.some(x=>Math.abs(x-1/30)>1e-8))throw Error('Frame stepping mismatch');
 await page.locator('#play').click();await page.waitForFunction(()=>Number(document.querySelector('#time').value)>.15);await page.locator('#play').click();report.checks.push('synchronized frame step/play/pause');
 await page.locator('#mode').selectOption('control');await page.waitForFunction(()=>window.handResearch?.object==='cylinder-25');await page.locator('#skeleton').check();await page.locator('#contacts').check();await page.locator('#collision').check();await shot('control-25');
 await page.locator('#collision').uncheck();await page.locator('#object').selectOption('cylinder-50');await page.waitForFunction(()=>window.handResearch.object==='cylinder-50');await shot('control-50');
 await page.locator('#object').selectOption('dumbbell-shaft');await page.waitForFunction(()=>window.handResearch.object==='dumbbell-shaft');await shot('control-dumbbell');
 await page.locator('#pose').selectOption('open');await page.waitForFunction(()=>window.handResearch.pose==='open');report.checks.push('geometry selection, open endpoint, skeleton, contact and collision overlays');
 await page.evaluate(()=>{document.querySelector('#object').value='cylinder-32';document.querySelector('#object').dispatchEvent(new Event('change'));document.querySelector('#mode').value='contact';document.querySelector('#mode').dispatchEvent(new Event('change'));});
 await page.waitForFunction(()=>window.handResearch.mode==='contact');await page.waitForTimeout(200);if(await page.evaluate(()=>window.handResearch.resources().objects))throw Error('Late object load survived mode change');report.checks.push('superseded object load discarded');
 report.resources=await page.evaluate(()=>window.handResearch.resources());await page.locator('#mode').selectOption('contact');report.after=await page.evaluate(()=>window.handResearch.resources());if(report.after.frames||report.after.objects||report.after.animation)throw Error('Retained cases on mode change');
 for(const f of ['studio/hand-research.html','studio/hand_research_viewer.js','studio/hand_research_capture.mjs']){report.inputs??={};report.inputs[f]=createHash('sha256').update(await readFile(f)).digest('hex');}
 if(report.errors.length)throw Error(report.errors.join('\n'));report.status='PASS';
}catch(e){report.errors.push(String(e));process.exitCode=1;}finally{await browser.close();await writeFile(out+'/report.json',JSON.stringify(report,null,2));}
