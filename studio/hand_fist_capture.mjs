/** Capture and verify scale-matched static hand comparisons in the regular viewer. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const run = process.argv[2];
if (!/^deform-fist-comparison-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(run ?? '')) {
  throw Error('Usage: node studio/hand_fist_capture.mjs <deform-fist-comparison-run>');
}
const root = `outputs/hand-capabilities/${run}`;
const destination = `${root}/capture`;
const sha = data => createHash('sha256').update(data).digest('hex');
const manifestBytes = await readFile(`${root}/manifest.json`);
const manifest = JSON.parse(manifestBytes);
const expected = JSON.parse(await readFile(`${root}/comparison-browser.json`));
const viewerSource = new URL('hand_deformation_viewer.js', import.meta.url);
assert.equal(expected.manifest_sha256, sha(manifestBytes));
assert.equal(manifest.diagnostic_study.independent_fist, true);
await mkdir(destination);

const views = { palm: 'Palm', dorsal: 'Dorsal', side: 'Side', three: 'Three-quarter',
  front: 'Knuckle front', thumb: 'Thumb', 'thumb-web': 'Thumb web', pads: 'Finger pads', forearm: 'Forearm' };
const labels = ['MPFB checkpoint', 'LibHand authored pose'];
const url = `http://127.0.0.1:8765/studio/hand-deformation.html?run=${run}`;
const report = { status: 'FAIL', manifest_sha256: sha(manifestBytes), viewer_sha256: sha(await readFile(viewerSource)),
  parity_limit_m: 1e-5, phases: [], images: [], synchronized_rotation: false };

function matchCameras(a, b) {
  for (const key of ['position', 'target', 'up']) {
    assert.ok(a[key].every((value, index) => Math.abs(value - b[key][index]) < 1e-9), `Camera ${key} differs`);
  }
  for (const key of ['fov', 'near', 'far']) assert.equal(a[key], b[key]);
}

function gallery() {
  const sections = manifest.diagnostic_study.pose_options.map(([phase, label]) => {
    const images = report.images.filter(image => image.phase === phase);
    const pairs = [...new Set(images.map(image => image.view))].map(view => {
      const matching = images.filter(image => image.view === view);
      const figures = matching.map(image => `<figure><a href="${image.file}">` +
        `<img src="${image.file}" width="${image.size}" height="${image.size}" loading="lazy" ` +
        `alt="${labels[image.side]}, ${label.toLowerCase()}, ${views[view] ?? view}"></a>` +
        `<figcaption>${labels[image.side]}</figcaption></figure>`).join('');
      return `<h3>${views[view] ?? 'Side at 320 pixels'}</h3><div class="pair">${figures}</div>`;
    }).join('');
    return `<section><h2>${label}</h2>${pairs}</section>`;
  }).join('');
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Matched fist comparison</title><style>body{max-width:1080px;margin:2rem auto;padding:0 1rem;background:#121b26;color:#eef2f6;font:1rem/1.5 system-ui}a{color:#ffbf80}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}figure{margin:0}img{display:block;max-width:100%;height:auto}figcaption{margin-top:.25rem}section{margin-block:2rem;border-top:1px solid #435062}</style>
<h1>MPFB and LibHand fist comparison</h1><p>Experimental static poses at matched scale and camera settings. Human review pending.</p>
<p><a href="../../../../studio/hand-deformation.html?run=${run}">Open the interactive comparison</a> ·
<a href="../comparison-validation.json">Deformation and crossing results</a> · <a href="../ATTRIBUTION.md">Model credit</a></p>${sections}</html>`;
}

const browser = await chromium.launch({ headless: true, args: ['--use-angle=d3d11'] });
report.browser = browser.version();
try {
  for (const [phase] of manifest.diagnostic_study.pose_options) {
    const page = await browser.newPage({ viewport: { width: 1360, height: 960 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    try {
      await page.goto(url);
      const load = page.getByRole('button', { name: 'Load pose' });
      await load.waitFor({ state: 'visible' });
      await page.locator('#motion').selectOption(phase);
      await load.click();
      await page.waitForFunction(() => window.handLab?.ready || window.handLab?.error);
      assert.equal(await page.evaluate(() => handLab.error), null);
      assert.match(await page.locator('#status').textContent(), /Matched static poses/);
      assert.equal(await page.getByRole('button', { name: 'Play', exact: true }).isVisible(), false);
      const phaseParity = [];
      for (const [side, target] of expected.cases[phase].entries()) {
        const result = await page.evaluate(({ side, indices }) => handLab.points(side, indices), { side, indices: target.indices });
        const error = Math.max(...result.map((point, i) => Math.hypot(...point.map((v,k) => v - target.positions[i][k]))));
        assert.ok(error < report.parity_limit_m, `Browser parity failed at ${phase} on ${labels[side]}`);
        phaseParity.push({ side, vertices: result.length, maximum_error_m: error });
      }
      report.phases.push({ phase, parity: phaseParity });

      if (phase === 'closed') {
        const starting = await page.evaluate(() => handLab.cameras());
        const bounds = await page.locator('#left canvas').boundingBox();
        const x = bounds.x + bounds.width / 2, y = bounds.y + bounds.height / 2;
        await page.mouse.move(x, y);
        await page.mouse.down();
        await page.mouse.move(x + 55, y + 24, { steps: 5 });
        await page.mouse.up();
        const rotated = await page.evaluate(() => handLab.cameras());
        matchCameras(...rotated);
        assert.notDeepEqual(rotated[0].position, starting[0].position);
        report.synchronized_rotation = true;
      }
      const poseViews = phase === 'closed' ? Object.keys(views) : ['palm', 'dorsal', 'side', 'three'];
      for (const [side, model] of ['mpfb','libhand'].entries()) {
        for (const [view, size] of [...poseViews.map(view => [view,640]), ...(phase === 'closed' ? [['side',320]] : [])]) {
          await page.evaluate(({side, view, size}) => { handLab.capture(side, size); handLab.view(view); }, {side, view, size});
          matchCameras(...await page.evaluate(() => handLab.cameras()));
          const file = `${phase}-${view}-${model}${size===320?'-320':''}.png`;
          const bytes = await page.locator('article.chosen canvas').screenshot({ path: `${destination}/${file}` });
          report.images.push({ phase, side, view: size === 320 ? 'side-320' : view, size, file, sha256: sha(bytes) });
        }
      }
      assert.deepEqual(errors, []);
    } finally {
      await page.close();
    }
  }
  assert.equal(report.viewer_sha256, sha(await readFile(viewerSource)));
  await writeFile(`${destination}/review.html`, gallery(), { flag: 'wx' });
  report.status = 'PASS';
} catch (error) {
  report.error = String(error);
  throw error;
} finally {
  await browser.close();
  await writeFile(`${destination}/report.json`, JSON.stringify(report, null, 2), { flag: 'wx' });
}
