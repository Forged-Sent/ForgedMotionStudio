// Run from the repository root with one fresh evidence directory.
import assert from 'node:assert/strict';
import {join} from 'node:path';
import {studioJourney} from './capture_evidence.mjs';

const squat = 'air-squat', carry = 'farmers-carry-two-dumbbells';
const curl = 'standing-single-arm-dumbbell-supinated-biceps-curl', planned = 'high-bar-barbell-back-squat';
await studioJourney(process.argv[2], async ({out, browser, origin, report}) => {
  const url = origin + '/api/exercise-research';
  const response = await fetch(url);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  const index = await response.json();
  assert.equal(index.schema, 'fms-exercise-research/1');
  assert.equal(index.variations.length, 139);
  const catalog = await (await fetch(origin + '/api/exercises')).json();
  const actions = Object.fromEntries(catalog.variations.map(item => [item.variation_id, item.action]));
  assert.deepEqual(actions, {[squat]:'generate', [carry]:'generate', [curl]:'review_only', [planned]:'planned'});
  const head = await fetch(url, {method:'HEAD'});
  assert.equal(head.status, 200);
  assert.equal(await head.text(), '');
  assert.equal((await fetch(url + '?action=generate')).status, 400);
  assert.equal((await fetch(url, {method:'POST'})).status, 404);
  for (const id of ['jumping-jack', 'push-up']) {
    assert.equal((await fetch(origin + '/api/exercises/' + id)).status, 404);
    const result = await fetch(origin + '/api/exercise-requests', {method:'POST',
      headers:{Origin:origin, 'Content-Type':'application/json'},
      body:JSON.stringify({schema:catalog.request_schema, variation_id:id, equipment:{},
        parameters:{arm_path:'low-arm', duration_s:4},
        capability_sha256:catalog.variations.find(row => row.variation_id === squat).capability_sha256})});
    assert.equal(result.status, 400);
  }
  report.variations_sha256 = index.variations_sha256;
  report.actions = actions;
  report.runs = [];
  for (const width of [960, 320]) {
    const page = await browser.newPage({viewport:{width, height:width === 960 ? 900 : 800}});
    const run = {width, researchReads:0, posts:0, checks:{}};
    report.runs.push(run);
    page.on('pageerror', error => report.errors.push(error.message));
    page.on('request', req => {
      if (req.method() === 'POST') run.posts++;
      if (req.url() === url) run.researchReads++;
    });
    await page.goto(origin + '/studio/exercise_studio.html');
    const at = id => page.locator('#research-' + id);
    const shoot = name => page.screenshot({path:join(out, name + '-' + width + '.png')});
    const choose = id => page.locator('#variations button[value="' + id + '"]').click();
    const generate = page.locator('#generate');
    await page.locator('#editor').waitFor();
    assert.equal(await page.locator('#variations button').count(), 4);
    assert.equal(run.researchReads, 0);
    await page.locator('#parameters input[value="counterbalance"]').check();
    const original = page.url();
    await shoot('studio');
    await at('open').click();
    await at('filters').waitFor();
    const items = page.locator('#research-results details');
    assert.equal(await items.count(), 139);
    assert.equal(await page.locator('#research-family option').count(), 92);
    assert.equal(await page.locator('#research-equipment option').count(), 45);
    assert.equal(await page.locator('#research-results :is(form,button,a,input)').count(), 0);
    assert.deepEqual((await items.locator('code').allTextContents()).sort(), index.variations.map(v => v.id).sort());
    assert.equal(await items.filter({hasText:'Limited visual review'}).count(), 38);
    await shoot('research');
    for (const [search, id] of [['Star Jack','jumping-jack'], ['pushup','push-up'], ['chair-squat','chair-squat']]) {
      await at('query').fill(search);
      assert.equal(await items.first().locator('code').innerText(), id);
      const row = index.variations.find(r => r.id === id);
      const item = items.filter({has:page.getByText(id, {exact:true})});
      await item.locator('summary').click();
      assert.deepEqual(await item.locator('li').allTextContents(), [...row.missing_evidence, ...row.source_conflicts]);
      assert.deepEqual(await page.locator('#research, #research-results').evaluateAll(nodes =>
        nodes.map(el => el.scrollWidth - el.clientWidth)), [0, 0]);
      run.checks[id] = {gaps:row.missing_evidence.length, conflicts:row.source_conflicts.length};
      await shoot(id);
    }
    await at('clear').click();
    await at('family').selectOption('push-up');
    await at('equipment').selectOption('bench');
    assert.deepEqual((await items.locator('code').allTextContents()).sort(), ['decline-push-up','incline-push-up']);
    await at('equipment').selectOption(':none');
    assert.equal(await items.count(), 3);
    await at('query').fill('definitely absent');
    assert.equal(await items.count(), 0);
    assert.equal(await at('status').textContent(), 'No matches');
    await at('clear').click();
    assert.equal(await items.count(), 139);
    await page.keyboard.press('Escape');
    assert.ok(await page.locator('#research').isHidden());
    assert.equal(page.url(), original);
    assert.ok(await page.locator('#parameters input[value="counterbalance"]').isChecked());
    for (const id of [curl, planned, carry, squat]) {
      await choose(id);
      if (actions[id] === 'generate') {
        await page.locator('#source-state:not([data-state="pending"])').waitFor();
        run.checks[id] = await page.locator('#source-state').innerText();
        assert.ok(await generate.isVisible() && await generate.isEnabled(), run.checks[id]);
      } else {
        assert.ok(await generate.isHidden() && await generate.isDisabled());
        assert.equal(await page.locator('#diagnostic').isVisible(), id === curl);
      }
    }
    await page.reload();
    await page.locator('#editor').waitFor();
    await page.route(url, route => route.fulfill({json:{...index,
      variations:[{...index.variations[0], action:'generate'}]}}));
    await at('open').click();
    await at('status').filter({hasText:'Research unavailable'}).waitFor();
    assert.equal(await items.count(), 0);
    await at('close').click();
    await page.unroute(url);
    await at('open').click();
    await at('filters').waitFor();
    assert.equal(await items.count(), 139);
    await at('close').click();
    assert.equal(run.posts, 0);
    await page.close();
  }
});
