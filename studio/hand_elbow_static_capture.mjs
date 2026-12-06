// Complete the held-arm views after the pinned grip consumer has verified all surfaces.
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { readFile, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const run = process.argv[2];
if (!/^[a-z0-9][a-z0-9_-]{0,70}$/.test(run ?? '')) throw Error('Expected a run name');
const folder = `outputs/hand-capabilities/${run}`;
const capture = `${folder}/capture`;
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const source = await readFile(`${capture}/browser.json`);
const report = JSON.parse(source);
const bytes = await readFile(`${folder}/manifest.json`);
const manifest = JSON.parse(bytes);
if (hash(bytes) !== report.manifest_sha256 || report.status !== 'PASS' || manifest.cases.some(c => c.animation)) {
  throw Error('Expected a verified static comparison');
}
const missing = [];
for (const item of manifest.cases) {
  const verified = report.cases.find(row => row.id === item.id);
  if (!verified?.passed || verified.glb_sha256 !== item.sha256) throw Error('Stale parity case');
  for (const pixels of [960, 320]) for (const view of ['palm', 'dorsal', 'side', 'three', 'fingers', 'wrist', 'context']) {
    if (!report.screenshots.some(s => s.id === item.id && s.pixels === pixels && s.view === view && s.time === 0)) {
      missing.push({ id: item.id, pixels, view });
    }
  }
}
if (missing.length) {
  const server = spawn('python', ['-m', 'http.server', '0', '--bind', '127.0.0.1'], {
    env: { ...process.env, PYTHONUNBUFFERED: '1' }, stdio: ['ignore', 'pipe', 'ignore'], windowsHide: true,
  });
  let browser;
  try {
    const port = await new Promise((resolve, reject) => {
      server.stdout.on('data', data => {
        const match = String(data).match(/port (\d+)/);
        if (match) resolve(match[1]);
      });
      server.on('error', reject);
      server.on('exit', code => reject(Error(`Server exited with ${code}`)));
    });
    browser = await chromium.launch({ channel: 'chromium', args: ['--use-angle=d3d11'] });
    const page = await browser.newPage({ viewport: { width: 1360, height: 1160 } });
    page.on('pageerror', error => report.errors.push(error.message));
    await page.goto(`http://127.0.0.1:${port}/studio/hand-capabilities.html?run=${run}&capture`);
    await page.waitForFunction(() => window.handCapabilities?.ready || window.handCapabilities?.error);
    for (const { id, view, pixels } of missing) {
      const { state, geometry } = await page.evaluate(async ({ id, view, pixels }) => {
        const api = window.handCapabilities;
        if (api.selectedId !== id) await api.select(id);
        if (api.selectedId !== id || api.error) throw Error('Viewer could not select held case');
        const wrap = document.querySelector('#canvas-wrap');
        wrap.style.width = wrap.style.height = pixels + 'px';
        window.dispatchEvent(new Event('resize'));
        api.seek(0);
        api.view(view);
        return { state: api.state(), geometry: api.renderCheck() };
      }, { id, view, pixels });
      if (geometry.width !== pixels || geometry.height !== pixels || !geometry.triangles || geometry.foregroundFraction < .005) {
        throw Error('Missing or incorrectly sized arm view');
      }
      const file = `${id}-0ms-${view}-${pixels}.png`;
      const png = await page.locator('#canvas-wrap').screenshot();
      await writeFile(`${capture}/${file}`, png, { flag: 'wx' });
      report.screenshots.push({ id, time: 0, view, pixels, file, sha256: hash(png), state, geometry });
    }
    await page.evaluate(() => window.handCapabilities.dispose());
  } finally {
    await browser?.close();
    server.kill();
  }
}
if (report.errors.length) throw Error(report.errors.join('\n'));
report.source_browser_sha256 = hash(source);
await writeFile(`${capture}/arm-views.json`, JSON.stringify(report, null, 2), { flag: 'wx' });
console.log(`${report.screenshots.length} matched views, ${missing.length} additional captures`);
