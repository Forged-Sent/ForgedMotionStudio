/** Capture matched frames of the baked thumb-opposition experiment. */
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const [run, label] = process.argv.slice(2);
if (!/^deform-[a-z0-9-]+$/.test(run ?? '') || !/^[a-z0-9][a-z0-9-]*$/.test(label ?? '')) {
  throw Error('Usage: node studio/hand_opposition_capture.mjs <deform-run> <new-capture-name>');
}
const phaseTimes = Object.entries({ open: 0, quarter: 1.318872329579295, half: 1.6, threequarter: 1.881127670420705, closed: 3 });
const standardViews = ['palm', 'dorsal', 'side', 'three'];
const input = `outputs/hand-capabilities/${run}`;
const outputRoot = 'outputs/hand-opposition';
const out = `${outputRoot}/${label}`;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const manifestBytes = await readFile(`${input}/manifest.json`);
const manifest = JSON.parse(manifestBytes);
const opposition = manifest.diagnostic_study?.opposition_review === true;
const modes = opposition && manifest.diagnostic_study.default_pose === 'isolation' ? ['isolation'] : ['cycle'];
const sides = opposition ? [[0, 'control'], [1, 'candidate']] : [[1, 'control']];
const viewerSource = await readFile(new URL('hand_deformation_viewer.js', import.meta.url));
const report = { run, status: 'FAIL', manifest_sha256: sha(manifestBytes), viewer_sha256: sha(viewerSource), images: [] };
await mkdir(outputRoot, { recursive: true });
await mkdir(out);

function gallery(images) {
  const escape = value => value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  const labels = {
    control: escape(manifest.diagnostic_study?.baseline_label ?? 'Rounded-knuckle control'),
    candidate: escape(manifest.diagnostic_study?.candidate_label ?? 'Thumb-opposition candidate')
  };
  const names = { open: 'Open', quarter: 'Quarter closure', half: 'Half closure', threequarter: 'Three-quarter closure',
    closed: 'Closed', opposed: 'Isolated opposition', three: 'Three-quarter', 'thumb-web': 'Thumb web' };
  const phases = [...new Set(images.map(image => image.phase))];
  const sections = phases.map(phase => {
    const captures = images.filter(image => image.phase === phase);
    const views = [...new Set(captures.map(image => image.view))];
    return `<section><h2>${names[phase]}</h2>${views.map(view => {
      const label = names[view] ?? view[0].toUpperCase() + view.slice(1);
      const pair = captures.filter(image => image.view === view);
      return `<h3>${label}</h3><div class="pair">${pair.map(image => `<figure><a href="${image.file}"><img src="${image.file}" width="640" height="640" loading="lazy" alt="${label} ${image.identity} at ${names[phase]}"></a><figcaption>${labels[image.identity]}</figcaption></figure>`).join('')}</div>`;
    }).join('')}</section>`;
  }).join('');
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Hand closure review</title>
<style>body{max-width:1050px;margin:2rem auto;padding:0 1rem;background:#121b26;color:#eef2f6;font:1rem/1.5 system-ui}a{color:#ffbf80}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}figure{margin:0}img{display:block;width:100%;height:auto}section{margin-block:2rem;border-top:1px solid #435062}figcaption{color:#c6d1df}@media(max-width:560px){.pair{grid-template-columns:1fr}}</style>
<h1>Hand closure review</h1><p>Experimental anatomy. Human review is pending.</p>
<p><a href="../../../studio/hand-deformation.html?run=${run}">Open the interactive comparison</a></p>${sections}</html>`;
}

const browser = await chromium.launch({ headless: true, args: ['--use-angle=d3d11'] });
try {
  const page = await browser.newPage({ viewport: { width: 1360, height: 1140 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(`http://127.0.0.1:8765/studio/hand-deformation.html?run=${run}`);
  for (const mode of modes) {
    await page.locator('#motion').selectOption(mode);
    await page.locator('#load').click();
    await page.waitForFunction(() => window.handLab?.ready || window.handLab?.error);
    const error = await page.evaluate(() => handLab.error);
    if (error) throw Error(error);
    await page.locator('#witness').uncheck();
    if (opposition) {
      const preview = page.getByRole('link', { name: '320-pixel Quick Peek', includeHidden: true });
      assert.equal(await preview.isVisible(), mode === 'cycle');
      if (mode === 'cycle') {
        assert.equal(await preview.getAttribute('href'), `../${input}/capture-complete/preview.html`);
        assert.match(await page.locator('#status').textContent(), /Six-second bare-hand comparison/);
      }
      const left = manifest.cases.find(row => row.id === `${mode}-original`);
      const right = manifest.cases.find(row => row.id === `${mode}-native`);
      if (JSON.stringify(left?.oppositionViews) !== JSON.stringify(right?.oppositionViews)) throw Error('Comparison cameras differ');
    }

    for (const [side, identity] of sides) {
      const row = manifest.cases.find(row => row.id === `${mode}-${side ? 'native' : 'original'}`);
      if (!row || sha(await readFile(`${input}/${row.glb}`)) !== row.sha256) throw Error('Unexpected comparison asset');
      await page.evaluate(side => handLab.capture(side, 640), side);
      for (const [phase, time] of mode === 'cycle' ? phaseTimes : [['opposed', 3]]) {
        const views = phase === 'closed' || phase === 'opposed'
          ? [...standardViews, 'forearm', ...(row.oppositionViews?.front ? ['front'] : []),
             ...(opposition ? ['thumb', 'thumb-web', 'pads'] : [])]
          : standardViews;
        for (const view of views) {
          await page.evaluate(({ time, view }) => { handLab.seek(time); handLab.view(view); }, { time, view });
          const file = `${identity}-${phase}-${view}.png`;
          const screenshot = await page.locator('article.chosen canvas').screenshot({ path: `${out}/${file}` });
          report.images.push({ file, phase, view, time, identity, sha256: sha(screenshot), glb_sha256: row.sha256 });
        }
      }
    }
  }
  if (errors.length) throw Error(errors.join('\n'));
  await writeFile(`${out}/review.html`, gallery(report.images), { flag: 'wx' });
  report.status = 'PASS';
} catch (error) {
  report.error = String(error);
  throw error;
} finally {
  await browser.close();
  await writeFile(`${out}/report.json`, JSON.stringify(report, null, 2), { flag: 'wx' });
}
