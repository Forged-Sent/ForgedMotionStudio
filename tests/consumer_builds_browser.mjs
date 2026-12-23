// Offline manual regression on a live, fully installed six-setting review catalog. Never launches a builder.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';
import {beginCapture, finishCapture} from '../studio/capture_evidence.mjs';

const [folder,pin,pagePin,directory] = process.argv.slice(2);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const file = name => pathToFileURL(resolve(name)).href;
const raw = await readFile(join(folder,'catalog.json'));
const html = await readFile(join(folder,'index.html'));
assert.equal(hash(raw),pin);
assert.equal(hash(html),pagePin);
const options = JSON.parse(raw);
const out = await beginCapture(directory);
const report = {status:'NOT VERIFIED',errors:[],runs:[],options_sha256:pin,page_sha256:pagePin,public_ready:false};
let browser;

async function inspect(width,broken) {
  const tab = await browser.newPage({viewport:{width,height:width === 320 ? 640 : 768},hasTouch:width === 320,offline:true});
  tab.setDefaultTimeout(8000);
  tab.on('pageerror',err => report.errors.push(err.message));
  tab.on('request',r => { if (!r.url().startsWith('file:')) report.errors.push(r.url()); });
  const boxes = tab.locator('input');
  const save = tab.locator('#save');
  await tab.goto(file(join(folder,'index.html')));
  await tab.locator('#workspace').waitFor();
  assert.equal(await tab.locator('#pin').textContent(),pin);
  assert.equal(await boxes.count(),8);
  assert.equal(await tab.locator('#blocked input,#blocked button,#blocked a').count(),0);
  assert.equal(await tab.locator('video,canvas').count(),0);
  assert.equal(await save.getAttribute('href'),null);
  const shot = name => tab.screenshot({path:join(out,name + '-' + width + '.png'),fullPage:true});
  await shot('empty');
  const plans = {};
  async function download(name,count) {
    await save.waitFor();
    const path = join(out,name + '-' + width + '.json');
    const pending = tab.waitForEvent('download');
    await save.click();
    await (await pending).saveAs(path);
    const bytes = await readFile(path);
    assert.equal(hash(bytes),await tab.locator('#checksum').textContent());
    const plan = JSON.parse(bytes);
    assert.equal(plan.options_sha256,pin);
    assert.equal(plan.choices.length,count);
    assert.equal(plan.public_ready,false);
    assert.equal(Object.values(plan.review).some(Boolean),false);
    plans[name] = hash(bytes);
    return plan;
  }
  // Same stride on two independent workout setups and one squat choice.
  for (const i of [6,4,3]) await boxes.nth(i).check();
  assert.equal(await tab.locator('#total').textContent(),'3 choices · 2 builds');
  const subset = await download('mixed',3);
  assert.equal(subset.choices[1].request.variation_id,'farmers-carry-two-dumbbells');
  assert.deepEqual(subset.choices[1].request,subset.choices[2].request);
  assert.notEqual(subset.choices[1].binding.equipment,subset.choices[2].binding.equipment);
  await shot('mixed');
  for (let i=7;i>=0;i--) await boxes.nth(i).check();
  assert.equal(await tab.locator('#total').textContent(),'8 choices · 6 builds');
  const all = await download('all',8);
  assert.deepEqual(all.choices,options.groups.flatMap(g =>
    g.jobs.flatMap(job => g.bindings.map(binding => ({...job,binding})))));
  for (const detail of await tab.locator('#choices summary').all()) await detail.click();
  await tab.locator('#jump').click();
  await shot('selected');
  const layout = await tab.evaluate(() => ({
    scrollWidth:document.documentElement.scrollWidth,
    minTarget:Math.min(...[...document.querySelectorAll('label,button,a,summary')].map(e => e.getBoundingClientRect().height))
  }));
  assert.equal(layout.scrollWidth,width);
  assert.ok(layout.minTarget >= 44);
  await tab.evaluate(() => {
    const box = document.querySelector('input');
    box.click();
    box.click();
    document.querySelector('#clear').click();
  });
  assert.equal(await tab.locator('input:checked').count(),0);
  assert.equal(await save.getAttribute('href'),null);
  assert.equal(await tab.locator('#checksum').textContent(),'');
  await tab.goto(file(broken));
  assert.equal(await tab.locator('#workspace').isVisible(),false);
  await tab.close();
  report.runs.push({width,plans,layout});
}

try {
  const changed = Buffer.from(html);
  const offset = changed.indexOf(raw.toString('base64'));
  assert.ok(offset > 0);
  changed[offset] ^= 1;
  const broken = join(out,'changed.html');
  await writeFile(broken,changed,{flag:'wx'});
  browser = await chromium.launch({channel:'chromium'});
  report.chromium = browser.version();
  for (const width of [320,960]) await inspect(width,broken);
  assert.deepEqual(report.runs[0].plans,report.runs[1].plans);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  report.failure = error.message;
  throw error;
} finally {
  await finishCapture(out,report,browser);
}
