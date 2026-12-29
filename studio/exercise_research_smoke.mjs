// Run from the repository root with one fresh evidence directory.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {studioJourney} from './capture_evidence.mjs';

const squat = 'air-squat', carry = 'farmers-carry-two-dumbbells';
const curl = 'standing-single-arm-dumbbell-supinated-biceps-curl', planned = 'high-bar-barbell-back-squat';
const diagnosticIds = ['jumping-jack', 'push-up'];
function rehash(index, motions = index.motions) {
  const sorted = (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]])) : value;
  const digest = (...values) => createHash('sha256').update(JSON.stringify([index.variations_sha256, ...values], sorted)).digest('hex');
  return {...index, motions, sources_sha256:digest(index.references, motions),
    projection_sha256:digest(index.variations, index.families, index.equipment)};
}

await studioJourney(process.argv[2], async ({out, browser, origin, report}) => {
  const url = origin + '/api/exercise-research';
  const response = await fetch(url);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  const index = await response.json();
  assert.equal(index.schema, 'fms-exercise-research/1');
  assert.equal(index.variations.length, 139);
  assert.equal(Object.keys(index.references).length, 170);
  assert.equal(index.sources_sha256, rehash(index, index.motions).sources_sha256);
  assert.equal(index.projection_sha256, rehash(index).projection_sha256);
  report.projection_sha256 = index.projection_sha256;
  assert.deepEqual(index.motions.map(m => m.variation_id).sort(), diagnosticIds);
  report.motions = index.motions;
  report.sources_sha256 = index.sources_sha256;
  const catalog = await (await fetch(origin + '/api/exercises')).json();
  const actions = Object.fromEntries(catalog.variations.map(item => [item.variation_id, item.action]));
  assert.deepEqual(actions, {[squat]:'generate', [carry]:'generate', [curl]:'review_only', [planned]:'planned'});
  const head = await fetch(url, {method:'HEAD'});
  assert.equal(head.status, 200);
  assert.equal(await head.text(), '');
  assert.equal((await fetch(url + '?action=generate')).status, 400);
  assert.equal((await fetch(url, {method:'POST'})).status, 404);
  for (const id of diagnosticIds) {
    assert.equal((await fetch(origin + '/api/exercises/' + id)).status, 404);
    assert.equal((await fetch(origin + '/api/exercises/' + id + '/sources')).status, 404);
    for (const route of ['exercise-requests', 'exercise-runs']) {
      const result = await fetch(origin + '/api/' + route, {method:'POST',
        headers:{Origin:origin, 'Content-Type':'application/json'},
        body:JSON.stringify({schema:catalog.request_schema, variation_id:id, equipment:{},
          parameters:{arm_path:'low-arm', duration_s:4},
          capability_sha256:catalog.variations.find(row => row.variation_id === squat).capability_sha256})});
      assert.equal(result.status, 400);
    }
  }
  report.variations_sha256 = index.variations_sha256;
  report.actions = actions;
  report.runs = [];
  for (const width of [960, 320]) {
    const page = await browser.newPage({viewport:{width, height:width === 960 ? 900 : 800}});
    const run = {width, researchReads:0, posts:0, motionFetches:0, checks:{}};
    report.runs.push(run);
    page.on('pageerror', error => report.errors.push(error.message));
    page.on('request', req => {
      if (req.method() === 'POST') run.posts++;
      if (req.url() === url) run.researchReads++;
      if (/\/motion-clips\/|\/motions\/cc0\/|\/reference-media\//.test(req.url())) run.motionFetches++;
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
    const items = page.locator('#research-results > details');
    assert.equal(await items.count(), 139);
    assert.equal(await page.locator('#research-family option').count(), 92);
    assert.equal(await page.locator('#research-equipment option').count(), 45);
    assert.equal(await page.locator('#research-results :is(form,button,a,input,iframe,video,img,canvas)').count(), 0);
    assert.deepEqual((await items.locator('code').allTextContents()).sort(), index.variations.map(v => v.id).sort());
    assert.equal(await items.filter({hasText:'Limited visual review'}).count(), 38);
    await shoot('research');
    for (const [search, id] of [['Star Jack','jumping-jack'], ['pushup','push-up'], ['chair-squat','chair-squat']]) {
      await at('query').fill(search);
      assert.equal(await items.first().locator('code').innerText(), id);
      const row = index.variations.find(r => r.id === id);
      const item = items.filter({has:page.getByText(id, {exact:true})});
      await item.locator(':scope > summary').click();
      assert.deepEqual(await item.locator('li').allTextContents(), [...row.missing_evidence, ...row.source_conflicts]);
      assert.deepEqual(await page.locator('#research, #research-results').evaluateAll(nodes =>
        nodes.map(el => el.scrollWidth - el.clientWidth)), [0, 0]);
      run.checks[id] = {gaps:row.missing_evidence.length, conflicts:row.source_conflicts.length};
      await shoot(id);
      const motion = index.motions.find(m => m.variation_id === id);
      assert.equal(await item.locator('.research-clip').count(), motion ? 1 : 0);
      if (!motion) continue;
      const detail = item.locator('.research-clip');
      const copy = await detail.innerText();
      assert.match(await item.locator(':scope > summary').innerText(), /CC0 candidate · BLOCKED/);
      for (const value of [motion.contact, motion.license, motion.asset, ...motion.surfaces]) assert.ok(copy.includes(value));
      if (motion.assessment) {
        const g = motion.assessment.gates;
        assert.ok(copy.includes('Blender ' + g.source_blender) && copy.includes('left ' + g.wrists.L + '/' + g.samples));
        assert.match(copy, /Engineering BLOCKED · Human review pending/);
        assert.match(copy, /Historical diagnostic assessment/);
        assert.match(copy, /These measurements apply only to the historical GLB/);
        const failed = [['floor contact', g.mpfb_contact], ['skin strain', g.mpfb_strain], ['loop closure', g.mpfb_loop]]
          .filter(([, passed]) => !passed).map(([name]) => name);
        assert.equal(copy.split('\n').find(line => line.startsWith('Failed MPFB checks')),
          failed.length ? 'Failed MPFB checks · ' + failed.join(', ') : undefined);
        assert.ok(copy.includes('Retarget source-direction preservation · ' +
          (g.original_directions ? 'PASS' : 'FAIL')));
        assert.equal(copy.includes('MPFB contact passed'), g.mpfb_contact);
        await detail.scrollIntoViewIfNeeded();
        await shoot(id + '-checks');
      } else assert.match(copy, /No matching local assessment/);
      await detail.locator('summary').click();
      assert.equal(await detail.locator('.research-command').textContent(),
        'python -B studio/exercise_factory_batch.py prepare-batch my-run ' + id);
      assert.deepEqual(await detail.locator('.research-hash').allTextContents(),
        [motion.source_sha256, motion.notice_sha256, motion.animation_sha256, motion.assessment?.sha256,
          motion.assessment?.target_glb_sha256].filter(Boolean));
      assert.equal(await at('results').evaluate(el => el.scrollWidth - el.clientWidth), 0);
      await detail.locator('.research-command').scrollIntoViewIfNeeded();
      await shoot(id + '-recipe');
    }
    await at('clear').click();
    await at('evidence').selectOption('recorded');
    assert.deepEqual((await items.locator('code').allTextContents()).sort(),
      index.motions.filter(m => m.assessment).map(m => m.variation_id).sort());
    for (const [filter, count] of [['limited',38], ['unseen',101], ['unmapped',137], ['clip',2]]) {
      await at('evidence').selectOption(filter);
      assert.equal(await items.count(), count);
    }
    assert.deepEqual((await items.locator('code').allTextContents()).sort(), diagnosticIds);
    await shoot('candidates');
    for (const [term, id] of [['StrengthLog','push-up'], ['NASM','jumping-jack'], ['stance-flight','jumping-jack'],
      ['motion/cc0/pushup','push-up'], ['ref.543f04ef593d','push-up'], ['palm.R','push-up']]) {
      await at('query').fill(term);
      assert.deepEqual(await items.locator('code').allTextContents(), [id]);
    }
    await at('query').fill('');
    await at('family').selectOption('push-up');
    await at('equipment').selectOption('bench');
    assert.equal(await items.count(), 0);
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
        assert.ok(await generate.isVisible(), run.checks[id]);
        const state = await page.locator('#source-state').getAttribute('data-state');
        assert.equal(await generate.isEnabled(), ['checked', 'prepare'].includes(state), run.checks[id]);
      } else {
        assert.ok(await generate.isHidden() && await generate.isDisabled());
        assert.equal(await page.locator('#diagnostic').isVisible(), id === curl);
      }
    }
    await page.reload();
    await page.locator('#editor').waitFor();
    const [a,b] = index.motions;
    const missingTarget = {...a.assessment};
    delete missingTarget.target_glb_sha256;
    const changePush = patch => ({...index, variations:index.variations.map(row =>
      row.id === 'push-up' ? {...row, ...patch} : row)});
    const bad = [
      changePush({name:'Different exercise'}),
      changePush({missing_evidence:['No further evidence needed']}),
      {...index, variations:index.variations.slice(1)},
      {...index, families:{...index.families, 'push-up':'Different family'}},
      {...index, equipment:{...index.equipment, bench:'Changed label'}},
      rehash(changePush({action:'generate'})), rehash(changePush({human_review:'approved'})),
      rehash({...index, variations:index.variations.slice(1)}),
      rehash({...index, equipment:{}}),
      {...index, motions:[{...a, clip:b.clip}, b]},
      rehash(index, [a, {...b, variation_id:'kneeling-push-up'}]),
      rehash(index, [a, {...b, reference_evidence:a.reference_evidence}]),
      rehash(index, [a, {...b, clip:a.clip}]),
      rehash(index, [a, {...b, index:a.index}]),
      rehash(index, [a, {...b, asset:a.asset}]),
      rehash(index, [a, a]), rehash(index, [a, {...b, license:'MIT'}]),
      rehash(index, [{...a, action:'generate'}, b]),
      rehash(index, [{...a, generation_state:'validated export'}, b]),
      rehash(index, [{...a, human_approved:true}, b]),
      rehash(index, [{...a, variation_id:'bad command input'}, b]),
      rehash(index, [a, {...b, public_ready:true}]),
      rehash(index, [{...a, variation_id:'air-squat'}, b]),
      rehash(index, [{...a, assessment:missingTarget}, b]),
      rehash(index, [{...a, assessment:{...a.assessment, target_glb_sha256:'invalid'}}, b]),
    ];
    for (const data of bad) {
      await page.route(url, route => route.fulfill({json:data}));
      await at('open').click();
      await at('status').filter({hasText:'Research unavailable'}).waitFor();
      assert.equal(await items.count(), 0);
      await at('close').click();
      await page.unroute(url);
    }
    run.rejected = bad.length;
    await page.route(url, route => route.fulfill({json:rehash(index, null)}));
    await at('open').click();
    await at('unavailable').waitFor();
    assert.equal(await items.count(), 139);
    const disabledFilters = () => at('evidence').locator('option').evaluateAll(options =>
      options.filter(option => option.disabled && option.matches(':disabled')).map(option => option.value));
    assert.deepEqual(await disabledFilters(), ['clip', 'recorded', 'unmapped']);
    assert.equal(await items.locator('.research-clip').count(), 0);
    await shoot('sources-unavailable');
    await at('close').click();
    await page.unroute(url);
    await at('open').click();
    await at('filters').waitFor();
    assert.equal(await items.count(), 139);
    assert.equal(await items.locator('.research-clip').count(), 2);
    assert.deepEqual(await disabledFilters(), []);
    assert.equal(await at('family').locator('option').count(), 92);
    await at('close').click();
    assert.equal(run.posts, 0);
    assert.equal(run.motionFetches, 0);
    await page.close();
  }
});
