import {chromium} from 'playwright';
import {readFile,writeFile} from 'node:fs/promises';
const destination=process.argv[2]||'outputs/hand-deformation/status-gates.json';
const source=JSON.parse(await readFile('outputs/hand-capabilities/deform-02/lab-validation.json'));
const browser=await chromium.launch({headless:true,args:['--use-angle=d3d11']});
const report={status:'FAIL',checks:[],errors:[]};
try{
 for(const scenario of ['current','stale-manifest','wrong-asset','nonboolean-result']){
  const value=structuredClone(source);
  if(scenario==='stale-manifest')value.manifest_sha256='0'.repeat(64);
  const row=value.cases.find(x=>x.id==='pip-centred-wide-dqs');
  if(scenario==='wrong-asset')row.sha256='0'.repeat(64);
  if(scenario==='nonboolean-result')row.technical_pass='false';
  const page=await browser.newPage();
  await page.route('**/lab-validation.json',r=>r.fulfill({json:value}));
  await page.goto('http://127.0.0.1:8765/studio/hand-deformation.html');
  await page.locator('#load').click();
  await page.waitForFunction(()=>window.handLab?.ready||window.handLab?.error);
  if(await page.evaluate(()=>handLab.error))throw Error('Viewer failed to load');
  const text=await page.locator('#right .result').textContent();
  if(scenario==='current'?!text.includes('Technical PASS'):!text.includes('no acceptance claim'))throw Error(scenario+' status was not fail closed: '+text);
  report.checks.push({scenario,text});await page.close();
 }
 report.status='PASS';
}catch(e){report.errors.push(String(e));process.exitCode=1;}finally{await browser.close();await writeFile(destination,JSON.stringify(report,null,2),{flag:'wx'});}
