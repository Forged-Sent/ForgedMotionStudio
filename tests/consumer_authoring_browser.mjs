// Manual test of a checked private catalog and the real Studio settings importer. Never start a job.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {studioJourney} from '../studio/capture_evidence.mjs';

const [folder, pin, pagePin, directory] = process.argv.slice(2);
if (!directory) throw Error('Supply authoring folder, catalog and page SHA-256 and fresh evidence directory.');
const hash = raw => createHash('sha256').update(raw).digest('hex');
const raw = await readFile(join(folder, 'catalog.json'));
const page = await readFile(join(folder, 'index.html'));
assert.equal(hash(raw), pin);
assert.equal(hash(page), pagePin);
const index = JSON.parse(raw);
assert.equal(index.public_ready, false);
const url = pathToFileURL(resolve(folder, 'index.html')).href;
const key = 'Goblet Squat', setup = 'Bodyweight Only';

async function save(page, link, file) {
  const started = page.waitForEvent('download');
  await link.click();
  const download = await started;
  await download.saveAs(file);
  return readFile(file);
}

async function studioImport(browser, origin, files, row, out, errors) {
  const tab = await browser.newPage({viewport:row.viewport, hasTouch:row.touch});
  tab.setDefaultTimeout(15000);
  tab.on('pageerror', error => errors.push(error.message));
  // A file-backed POST can lose its response in Chromium's inspector cache.
  // Observe a clone of the original response while Studio consumes it.
  await tab.addInitScript(() => {
    const send = window.fetch.bind(window);
    window.receipts = [];
    window.fetch = async (...args) => {
      const response = await send(...args);
      if (new URL(response.url).pathname === '/api/exercise-requests')
        window.receipts.push(response.clone().json());
      return response;
    };
  });
  await tab.route('**/*', route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin === origin && (request.method() === 'GET' ||
        (url.pathname === '/api/exercise-requests' && request.method() === 'POST'))) return route.continue();
    errors.push('Unexpected request ' + request.method() + ' ' + url.pathname);
    return route.abort();
  });
  await tab.goto(origin + '/studio/exercise_studio.html#air-squat');
  await tab.locator('#generate:enabled').waitFor();
  for (const [path, request] of files) {
    const posted = tab.waitForResponse(r => r.url() === origin + '/api/exercise-requests');
    await tab.locator('#settings-file').setInputFiles(path);
    const response = await posted;
    assert.ok(response.ok());
    await tab.locator('#status').filter({hasText:/Settings loaded/}).waitFor();
    assert.deepEqual(await tab.evaluate(() => window.receipts.shift()), request);
    await tab.locator('#generate:enabled').waitFor();
    const href = await tab.locator('#save-settings').getAttribute('href');
    assert.deepEqual(JSON.parse(decodeURIComponent(href.split(',')[1])), request);
    row.accepted.push({variation:request.variation_id, parameters:request.parameters,
      inputs:await tab.locator('#source-state').innerText()});
    assert.match(row.accepted.at(-1).inputs,/Local inputs checked/);
  }
  await tab.screenshot({path:join(out,'studio-' + row.viewport.width + '.png')});
  for (const id of ['standing-single-arm-dumbbell-supinated-biceps-curl','high-bar-barbell-back-squat']) {
    await tab.locator('#variations button[value="' + id + '"]').click();
    assert.equal(await tab.locator('#generate').isVisible(), false);
  }
  await tab.close();
}

async function inspect(browser, origin, width, out, report, corrupt) {
  const row = {viewport:{width,height:width === 320 ? 640 : 768},touch:width === 320,accepted:[],settings:[]};
  report.runs.push(row);
  const tab = await browser.newPage({viewport:row.viewport, hasTouch:row.touch, offline:true});
  tab.on('pageerror', error => report.errors.push(error.message));
  tab.on('request', request => {
    if (!request.url().startsWith('file:')) report.errors.push('Unexpected network request');
  });
  tab.setDefaultTimeout(10000);
  const screenshot = name => tab.screenshot({path:join(out,name + '-' + width + '.png'),fullPage:true});
  await tab.goto(url);
  await tab.locator('#workspace').waitFor();
  assert.equal(await tab.locator('#pin').textContent(),pin);
  const matches = tab.locator('#matches button');
  assert.equal(await matches.count(),index.summary.variations);
  await screenshot('catalog');
  const rows = await tab.evaluate(() => Array.from(document.querySelectorAll('#matches button'), button => {
    button.click();
    const detail = document.querySelector('#detail');
    return [detail.querySelector('code').textContent, detail.querySelectorAll('a[download]').length,
      detail.querySelectorAll('input').length, document.documentElement.scrollWidth];
  }));
  assert.deepEqual(rows,Object.values(index.variations).map(v =>
    [v.variation_id,v.settings.filter(s => s.request).length,0,width]));
  row.variations = rows.length;
  const files = [];
  for (const v of Object.values(index.variations).filter(v => v.settings.length)) {
    await tab.locator('#search').fill(v.variation_id);
    assert.equal(await matches.count(),1);
    const entries = v.settings.filter(s => s.request);
    for (const [i, item] of entries.entries()) {
      const path = join(out,'settings-' + width + '-' + files.length + '.json');
      const bytes = await save(tab, tab.locator('#detail a[download]').nth(i), path);
      assert.deepEqual(JSON.parse(bytes),item.request);
      files.push([path,item.request]);
      row.settings.push(hash(bytes));
    }
  }
  await tab.locator('#search').fill('standing-single-arm-dumbbell-supinated-biceps-curl');
  await screenshot('curl');
  await tab.locator('#search').fill('Bodyweight Squat');
  assert.equal(await tab.locator('#detail input').count(),0);
  await tab.locator('#lookup').click();
  const count = await tab.evaluate(pairs => {
    const id = name => document.getElementById(name);
    let eligible = 0;
    for (const pair of pairs) {
      id('movement').value = pair.movementId;
      id('setup').value = pair.equipment;
      id('setup').dispatchEvent(new Event('change'));
      const detail = id('detail');
      const match = pair.movementId === 'Goblet Squat' && pair.equipment === 'Bodyweight Only';
      if (!id('pair').textContent.startsWith(pair.displayName + ' · ' + pair.mapping + ' · ') ||
          (detail.querySelector('code')?.textContent ?? null) !== pair.variation_id ||
          Boolean(detail.querySelector('input')) !== match || detail.querySelector('a[download]') ||
          document.documentElement.scrollWidth > innerWidth) throw Error('Wrong lookup ' + JSON.stringify(pair));
      if (match) eligible++;
    }
    return eligible;
  },index.pairs);
  assert.equal(count,1);
  row.lookups = index.pairs.length;
  await tab.locator('#movement').selectOption('Farmer Carry');
  await tab.locator('#setup').selectOption('Dumbbells Only');
  await screenshot('carry');
  await tab.locator('#setup').selectOption(setup);
  assert.match(await tab.locator('#detail').innerText(),/Loaded Backpack Carry/);
  await tab.locator('#movement').selectOption(key);
  const cards = tab.locator('.film');
  const available = index.films.filter(f => f.problem === null);
  assert.equal(await cards.count(),available.length);
  for (const [i,f] of available.entries()) {
    const controls = cards.nth(i).locator('input');
    await controls.first().check();
    const p = f.parameters;
    if (f.presentation.camera === 'side' && p.duration_s === 4 && p.arm_path === 'counterbalance')
      await controls.last().check();
  }
  await tab.locator('#download').waitFor();
  await screenshot('selection');
  const choice = await save(tab,tab.locator('#download'),join(out,'selection-' + width + '.json'));
  row.selection_sha256 = hash(choice);
  assert.equal(row.selection_sha256,await tab.locator('#checksum').textContent());
  const request = JSON.parse(choice);
  assert.equal(request.catalog_sha256,pin);
  assert.equal(request.films.filter(f => f.include_model).length,1);
  assert.deepEqual(request.films.map(f => f.film_id),available.map(f => f.film_id));
  await tab.locator('#setup').selectOption('Full Gym');
  assert.equal(await cards.count(),0);
  await tab.locator('#clear').click();
  assert.equal(await tab.locator('#download').getAttribute('href'),null);
  await tab.locator('#setup').selectOption(setup);
  assert.equal(await tab.locator('input:checked').count(),0);
  await tab.goto(pathToFileURL(corrupt).href);
  await tab.getByText(/Catalog not verified/).waitFor();
  assert.equal(await tab.locator('#workspace').isVisible(),false);
  await tab.close();
  await studioImport(browser,origin,files,row,out,report.errors);
}

await studioJourney(directory, async ({out, browser, origin, report}) => {
  report.catalog_sha256 = pin;
  report.page_sha256 = pagePin;
  report.runs = [];
  const changed = Buffer.from(page);
  const offset = changed.indexOf(raw.toString('base64'));
  assert.ok(offset > 0);
  changed[offset] = changed[offset] === 65 ? 66 : 65;
  const corrupt = join(out,'tampered.html');
  await writeFile(corrupt, changed, {flag:'wx'});
  for (const width of [320,960]) await inspect(browser,origin,width,out,report,corrupt);
  assert.equal(report.runs[0].selection_sha256,report.runs[1].selection_sha256);
  assert.deepEqual(report.runs[0].settings,report.runs[1].settings);
});
