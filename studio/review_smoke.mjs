// Read existing proof files. Each smoke run owns a fresh folder of UI captures.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {chromium} from 'playwright';
import {examples, outputPaths} from './review/catalog.js';

const parent = 'output/playwright/studio-review';
await mkdir(parent, {recursive:true});
const out = await mkdtemp(parent + '/run-');
const report = {status:'FAIL', browser:null, captures:[], packets:[], errors:[], expectedMissing:[]};
const server = process.argv.includes('--demo-server') ? null : spawn('python', ['-u','-m','http.server','0','--bind','127.0.0.1'],
  {windowsHide:true, stdio:['ignore','pipe','ignore']});
let browser;
try {
  const port = server === null ? 8765 : await new Promise((resolve, reject) => {
    server.stdout.on('data', chunk => { const m = String(chunk).match(/port (\d+)/); if (m) resolve(m[1]); });
    server.once('error', reject);
    server.once('exit', code => reject(Error('Local server exited ' + code)));
  });
  const origin = 'http://127.0.0.1:' + port;
  report.origin = origin;
  const url = origin + '/studio/review/';
  browser = await chromium.launch({channel:'chromium'});
  report.browser = browser.version();
  function observe(page, negative = false) {
    page.on('pageerror', e => report.errors.push(e.message));
    page.on('console', message => {
      if (message.type() !== 'error') return;
      const path = message.location().url;
      if (negative && path.startsWith(origin + '/outputs/') && message.text().includes('404')) {
        report.expectedMissing.push(new URL(path).pathname);
      } else report.errors.push(message.text() + ' ' + path);
    });
    page.on('request', request => {
      if (!request.url().startsWith(origin + '/') && /^https?:/.test(request.url())) report.errors.push('External request: ' + request.url());
    });
  }
  async function ready(page) {
    await page.waitForFunction(() => !document.querySelector('#export')?.disabled && document.querySelector('#frames img, #frames .empty'));
    await page.locator('#frames img').evaluateAll(images => Promise.all(images.map(img => img.decode())));
  }
  async function capture(page, name) {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Horizontal overflow at ' + name);
    await page.screenshot({path:out + '/' + name + '.png', fullPage:true});
    report.captures.push(name + '.png');
  }
  async function download(page, saveAs) {
    const event = page.waitForEvent('download');
    await page.getByRole('button', {name:'Save packet'}).click();
    const file = await event;
    if (saveAs) await file.saveAs(out + '/' + saveAs);
    return JSON.parse(await readFile(await file.path(), 'utf8'));
  }
  const pins = JSON.parse(await readFile('studio/review/reviewed-files.json', 'utf8'));
  async function verifyDownload(packet) {
    assert.equal(packet.internalOnly, true);
    assert.equal(packet.publicReady, false);
    assert.equal(packet.statuses.human, 'Unapproved');
    const files = [packet.source, ...packet.outputs];
    const item = examples.find(entry => entry.id === (packet.variationId ?? packet.equipmentId));
    assert.deepEqual(files.map(file => file.path), [item.source, ...outputPaths(item)]);
    for (const file of files) {
      assert(Object.hasOwn(pins, file.path));
      const hash = createHash('sha256').update(await readFile(file.path)).digest('hex');
      assert.equal(hash, pins[file.path]);
      assert.equal(file.sha256, hash);
      assert.equal(file.expectedSha256, hash);
      assert.equal(file.state, 'matched');
    }
    report.packets.push({item:packet.variationId ?? packet.equipmentId, matchedFiles:files.length});
  }
  const desktop = await browser.newContext({viewport:{width:1280,height:900},recordVideo:{dir:out,size:{width:1024,height:720}}});
  const page = await desktop.newPage();
  observe(page);
  const requested = [];
  page.on('request', req => requested.push([req.method(), req.url()]));
  await page.goto(origin);
  await page.waitForURL('**/studio/review/');
  await ready(page);
  // Leave time to read each decision in the recorded walkthrough.
  await page.getByRole('link',{name:'Bodyweight squat',exact:true}).click();
  await ready(page);
  await page.waitForTimeout(1300);
  await page.getByRole('link',{name:'Dumbbell goblet squat',exact:true}).click();
  await ready(page);
  assert.equal(await page.locator('#title').textContent(), 'Dumbbell goblet squat');
  assert(!requested.some(([method,u]) => method === 'GET' && /\.glb$|node_modules|\.mp4$/.test(u)), 'Heavy startup');
  await capture(page,'desktop');
  await page.waitForTimeout(1500);
  await page.getByRole('link',{name:'Quick Peek'}).click();
  await page.waitForFunction(() => document.querySelector('video')?.videoWidth === 320);
  await page.getByRole('button',{name:'Side'}).click();
  await page.waitForFunction(() => {
    const video = document.querySelector('video');
    return video?.currentSrc.endsWith('/quick-side.mp4') && video.currentTime > 1.5;
  });
  await capture(page,'quick-peek-side');
  assert(!requested.some(([method,u]) => method === 'GET' && /\.glb$|node_modules/.test(u)), 'Heavy Quick Peek');
  await page.getByRole('link',{name:'Open interactive view'}).click();
  await page.waitForFunction(() => window.equipment?.ready && window.equipment.mode === 'demo');
  await capture(page,'interactive');
  const before = await page.evaluate(() => window.equipment.state().camera);
  const box = await page.locator('canvas').boundingBox();
  await page.mouse.move(box.x + box.width/2, box.y + box.height/2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width/2+70,box.y + box.height/2+16,{steps:8});
  await page.mouse.up();
  assert.notDeepEqual(await page.evaluate(() => window.equipment.state().camera), before);
  await page.waitForTimeout(1000);
  await page.getByRole('button',{name:'Grip detail'}).click();
  await page.waitForTimeout(1200);
  report.disposed = await page.evaluate(() => { window.equipment.dispose(); return window.equipment.resources(); });
  for (const key of ['activeMixers','geometries','textures','programs']) assert.equal(report.disposed[key], 0);
  assert.deepEqual(report.disposed.cacheKeys, []);
  await page.goBack();
  await page.goBack();
  await ready(page);
  await page.getByRole('button',{name:'Reference notes'}).click();
  await page.waitForTimeout(1400);
  await page.getByText('Complete source note').click();
  await page.waitForFunction(() => document.querySelector('dialog pre')?.textContent.includes('staff anecdote'));
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('dialog[open]').count(),0);
  await page.getByRole('button',{name:'Technical notes'}).click();
  await page.getByText('Complete source note').click();
  await page.waitForFunction(() => document.querySelector('dialog pre')?.textContent.includes('181 poses'));
  await page.getByRole('button',{name:'Close dialog'}).click();
  const packet = await download(page, 'sample-packet.json');
  assert.equal(packet.variationId, 'goblet-squat-experimental');
  assert.match(packet.statuses.technical,/^PASS/);
  assert.equal(packet.statuses.human,'Unapproved');
  await verifyDownload(packet);
  assert.match(await page.locator('#status').innerText(), /PASS \(recorded technical checks\)/);
  await page.waitForTimeout(1600);
  const video = page.video();
  await desktop.close();
  await video.saveAs(out + '/walkthrough.webm');
  await video.delete();

  const mobile = await browser.newPage({viewport:{width:320,height:800}});
  observe(mobile);
  await mobile.goto(url);
  await ready(mobile);
  await capture(mobile,'mobile');
  await mobile.getByLabel('Choose an example').selectOption('squat-technical');
  await ready(mobile);
  await mobile.getByRole('button',{name:'Quick Peek'}).click();
  await mobile.waitForFunction(() => document.querySelector('dialog video')?.videoWidth === 512);
  await mobile.getByRole('button',{name:'Close dialog'}).click();
  await mobile.locator('dialog video').waitFor({state:'detached'});
  await mobile.getByRole('link',{name:'Open 3D view'}).click();
  await mobile.waitForFunction(() => window.fms?.ready);
  await mobile.getByRole('button',{name:'Side',exact:true}).click();
  await mobile.getByRole('link',{name:'Return to evidence library'}).click();
  await ready(mobile);
  assert.equal(await mobile.locator('#picker').inputValue(), 'squat-technical');
  const bodyweight = await download(mobile);
  assert.match(bodyweight.statuses.technical,/^PASS/);
  await verifyDownload(bodyweight);
  for (const id of ['dumbbell','kettlebell','barbell']) {
    await mobile.getByLabel('Choose an example').selectOption(id);
    await ready(mobile);
    const packet = await download(mobile);
    assert.equal(packet.equipmentId,id);
    assert.equal(packet.variationId,null);
    assert.match(packet.statuses.technical,/^PASS/);
    await verifyDownload(packet);
    await mobile.getByRole('button',{name:'Quick Peek'}).click();
    await mobile.locator('dialog img').evaluate(img => img.decode());
    await mobile.keyboard.press('Escape');
    await mobile.getByRole('link',{name:'Open 3D gallery'}).click();
    await mobile.locator('#' + id).click();
    await mobile.waitForFunction(id => window.equipment?.state().selectedId === id && window.equipment.mode === 'inspect', id);
    await mobile.goBack();
    await ready(mobile);
    assert.equal(await mobile.locator('#picker').inputValue(), id);
  }
  const negative = await browser.newPage({viewport:{width:320,height:800}});
  observe(negative, true);
  await negative.route('**/outputs/**', route => route.fulfill({status:404}));
  await negative.goto(url);
  await ready(negative);
  assert.equal(await negative.locator('#actions').getByRole('link').count(),0);
  assert.equal(await negative.locator('#actions button').count(),0);
  await negative.getByText('Show affected files').click();
  assert.match(await negative.locator('#missing').innerText(), /goblet\.glb/);
  await negative.getByText('Show affected files').click();
  assert.match(await negative.locator('#status').innerText(), /Not verified/);
  assert.equal((await download(negative)).statuses.technical,'NOT VERIFIED');
  await negative.evaluate(() => scrollTo(0,0));
  await capture(negative,'missing-mobile');
  await negative.unroute('**/outputs/**');
  await negative.route('**/goblet.glb', route => route.fulfill({status:404}));
  await negative.reload();
  await ready(negative);
  await negative.getByRole('button',{name:'Quick Peek'}).click();
  await negative.waitForFunction(() => document.querySelector('dialog video')?.videoWidth === 320);
  assert.equal(await negative.getByRole('link',{name:'Open 3D view'}).count(),0);
  await negative.keyboard.press('Escape');
  await negative.unroute('**/goblet.glb');
  await negative.route('**/goblet.glb', route => route.fulfill({body:'Different model bytes'}));
  await negative.reload();
  await ready(negative);
  assert.match(await negative.locator('#status').innerText(), /files unchecked/);
  assert.equal((await download(negative)).statuses.technical, 'NOT VERIFIED');
  assert.match(await negative.locator('#status').innerText(), /NOT VERIFIED/);
  assert.doesNotMatch(await negative.locator('#status').innerText(), /Recorded pass/);
  await negative.unroute('**/goblet.glb');
  await negative.route('**/squat-technical.mp4', route => route.fulfill({status:404}));
  await negative.goto(url + '?item=squat-technical');
  await ready(negative);
  assert.equal(await negative.getByRole('button',{name:'Quick Peek'}).count(),0);
  await negative.getByRole('link',{name:'Open 3D view'}).click();
  await negative.waitForFunction(() => window.fms?.ready);
  await negative.unroute('**/squat-technical.mp4');
  await negative.route('**/milestone.json', route => route.fulfill({json:{technical_pass:true}}));
  await negative.goto(url);
  await ready(negative);
  assert.match(await negative.locator('#status').innerText(), /Not verified/);
  assert.equal((await download(negative)).statuses.technical,'NOT VERIFIED');
  await negative.unroute('**/milestone.json');
  await negative.route('**/reviewed-files.json', route => route.fulfill({body:'unreadable'}));
  await negative.reload();
  await ready(negative);
  assert.equal(await negative.getByRole('link',{name:'Quick Peek'}).count(),1);
  const unpinned = await download(negative);
  assert.equal(unpinned.statuses.technical,'NOT VERIFIED');
  assert.equal(unpinned.source.expectedSha256,null);
  await negative.goto(url + '?item=unknown');
  await negative.getByRole('heading',{name:'Unknown example'}).waitFor();
  assert.equal(await negative.locator('#actions>*').count(),0);
  assert.deepEqual(report.errors,[]);
  report.status = 'PASS';
} catch (error) {
  report.failure = String(error.stack);
  throw error;
} finally {
  console.log(out, report.status);
  await writeFile(out + '/smoke.json',JSON.stringify(report,null,2));
  await browser?.close();
  server?.kill();
}
