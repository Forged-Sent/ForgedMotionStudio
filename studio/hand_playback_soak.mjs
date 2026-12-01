/** Repeat real local browser load/play/return paths over a bounded test window. */
import { chromium } from 'playwright';
import { appendFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { parseArgs } from 'node:util';

const { values } = parseArgs({ options: {
  run: { type: 'string' }, name: { type: 'string' }, until: { type: 'string' },
  rounds: { type: 'string', default: '1' }, interval: { type: 'string', default: '30' },
  'vary-speed': { type: 'boolean', default: false },
  'full-cycle': { type: 'boolean', default: false },
  heap: { type: 'boolean', default: false },
} });
if (!/^deform-[a-z0-9-]+$/.test(values.run ?? '') || !/^[a-z0-9][a-z0-9-]*$/.test(values.name ?? '')) {
  throw Error('Expected --run and --name using lowercase letters, digits and hyphens');
}
const rounds = Number(values.rounds);
const interval = Number(values.interval);
const started = Date.now();
const deadline = values.until === undefined ? null : Date.parse(values.until);
if (!Number.isInteger(rounds) || rounds < 1 || !Number.isFinite(interval) || interval < 0 ||
    (deadline !== null && (!Number.isFinite(deadline) || deadline <= started))) {
  throw Error('Expected positive --rounds, a nonnegative --interval, and a future --until if provided');
}

const folder = `outputs/hand-capabilities/${values.run}`;
const url = `http://127.0.0.1:8765/studio/hand-deformation.html?run=${values.run}`;
const manifest = await readFile(`${folder}/manifest.json`);
const manifestHash = createHash('sha256').update(manifest).digest('hex');
const caseIds = ['cycle-original', 'cycle-native', 'pip-original', 'pip-native'];
const cases = new Map(JSON.parse(manifest).cases.map(row => [row.id, row]));
const reference = JSON.parse(await readFile(`${folder}/web-browser.json`, 'utf8'));
const validation = JSON.parse(await readFile(`${folder}/lab-validation.json`, 'utf8'));
if (reference.manifest_sha256 !== manifestHash || validation.manifest_sha256 !== manifestHash ||
    !caseIds.every(id => cases.get(id)?.glb === `${id}.glb` &&
      validation.cases.some(row => row.id === id && row.technical_pass === true && row.sha256 === cases.get(id).sha256))) {
  throw Error('Expected a verified cyclic comparison and PIP controls');
}

const sha = async path => createHash('sha256').update(await readFile(path)).digest('hex');
const viewerPaths = ['studio/hand-deformation.html', 'studio/hand_deformation_viewer.js'];
const viewerHashes = Object.fromEntries(await Promise.all(viewerPaths.map(async path => [path, await sha(path)])));
const runHashes = Object.fromEntries([['manifest.json', manifestHash],
  ...caseIds.map(id => [`${id}.glb`, cases.get(id).sha256])]);
async function verifyInputs() {
  for (const [name, expected] of Object.entries(runHashes)) {
    if (await sha(`${folder}/${name}`) !== expected) throw Error(`Changed comparison input ${name}`);
  }
  for (const [path, expected] of Object.entries(viewerHashes)) {
    if (await sha(path) !== expected) throw Error(`Changed viewer input ${path}`);
  }
}
await verifyInputs();
const result = 'outputs/hand-reliability';
await mkdir(result, { recursive: true });
const report = `${result}/${values.name}.jsonl`;
const event = payload => appendFile(report, `${JSON.stringify({ at: new Date().toISOString(), ...payload })}\n`);
await writeFile(report, `${JSON.stringify({ event: 'started', run: values.run, manifestHash, started, deadline,
  runHashes, viewerHashes, varySpeed: values['vary-speed'], fullCycle: values['full-cycle'], measureHeap: values.heap })}\n`, { flag: 'wx' });

const browser = await chromium.launch({ headless: true, args: ['--use-angle=d3d11'] });
let browserErrors = [];
const page = await browser.newPage({ viewport: { width: 1120, height: 930 } });
page.on('pageerror', error => browserErrors.push(error.message));
page.on('crash', () => browserErrors.push('Renderer crashed'));
page.setDefaultTimeout(45_000);

async function load(mode) {
  await page.locator('#motion').selectOption(mode);
  await page.locator('#load').click();
  await page.waitForFunction(() => window.handLab?.ready || window.handLab?.error);
  const details = await page.evaluate(() => ({ ready: handLab.ready, error: handLab.error }));
  if (!details.ready || details.error) throw Error(`Could not load ${mode}: ${details.error ?? 'not ready'}`);
}

function verifyResourceCounts(current, baseline) {
  for (const [index, slot] of current.entries()) {
    if (!slot.meshes) throw Error('Comparison is missing a mesh');
    for (const key of ['geometries', 'textures', 'programs', 'morph_cpu_bytes']) {
      if (slot[key] > baseline[index][key]) throw Error(`Renderer resource growth in ${key} for slot ${index}`);
    }
  }
}

async function checkSample(round) {
  let maximum = 0;
  for (const [side, variant] of ['original', 'native'].entries()) {
    const entry = reference.cases[`cycle-${variant}`];
    const sample = entry.samples[round % entry.samples.length];
    const selection = entry.indices.map((_, i) => i).filter(i => i % 73 === 0 || [3247, 27129, 27150, 59399].includes(entry.indices[i]));
    const actual = await page.evaluate(({ side, time, ids }) => {
      handLab.seek(time);
      return handLab.points(side, ids);
    }, { side, time: sample.time, ids: selection.map(i => entry.indices[i]) });
    if (actual.length !== selection.length) throw Error('Sampled browser vertex count changed');
    for (const [j, point] of actual.entries()) {
      const error = Math.hypot(...point.map((value, axis) => value - sample.positions[selection[j]][axis]));
      if (!Number.isFinite(error)) throw Error('Nonfinite sampled browser position');
      maximum = Math.max(maximum, error);
    }
  }
  if (maximum > 1e-5) throw Error(`Sampled browser parity error ${maximum} m`);
  return maximum;
}

async function playAcrossLoop(speed) {
  await page.locator('#speed').selectOption(speed);
  const initial = values['full-cycle'] ? 3 : 4.5;
  const afterLoop = values['full-cycle'] ? 3.02 : 1.2;
  const started = await page.evaluate(initial => {
    handLab.seek(initial);
    document.getElementById('play').click();
    return performance.now();
  }, initial);
  await page.waitForFunction(() => handLab.time > 5.2);
  await page.waitForFunction(() => handLab.time < 1.0);
  await page.waitForFunction(target => handLab.time > target, afterLoop);
  const { stopped, elapsed } = await page.evaluate(started => {
    document.getElementById('play').click();
    return { stopped: handLab.time, elapsed: (performance.now() - started) / 1000 };
  }, started);
  await delay(350);
  if (await page.evaluate(() => handLab.time) !== stopped) throw Error('Playback did not pause');
  const phaseTravel = 6 - initial + stopped;
  const measured = phaseTravel / elapsed;
  if (Math.abs(measured / Number(speed) - 1) > .15) throw Error(`Playback rate ${measured} for ${speed}×`);
  return { requested: Number(speed), measured, phaseTravel, wallSeconds: elapsed };
}

async function memorySnapshot(session) {
  await session.send('HeapProfiler.collectGarbage');
  return { heap: await session.send('Runtime.getHeapUsage'), dom: await session.send('Memory.getDOMCounters') };
}

let done = 0;
try {
  const session = values.heap ? await page.context().newCDPSession(page) : null;
  await page.goto(url);
  await load('cycle');
  const baseline = await page.evaluate(() => handLab.resources());
  if (session) await event({ event: 'memory-baseline', ...await memorySnapshot(session) });
  while (deadline === null ? done < rounds : Date.now() < deadline) {
    if (done && done % 8 === 0) {
      await page.reload();
      await load('cycle');
    }
    const speed = values['vary-speed'] ? ['1', '.5', '.25'][done % 3] : '1';
    const playback = await playAcrossLoop(speed);
    await load('pip');
    await load('cycle');
    const resources = await page.evaluate(() => handLab.resources());
    verifyResourceCounts(resources, baseline);
    const maximumErrorM = await checkSample(done);
    if (browserErrors.length) throw Error(browserErrors.join('; '));
    done += 1;
    const memory = session ? await memorySnapshot(session) : undefined;
    await event({ event: 'round', round: done, maximumErrorM, resources, playback, memory });
    if ((deadline === null && done < rounds) || (deadline !== null && Date.now() < deadline)) {
      await delay(Math.min(interval * 1000, deadline === null ? Infinity : Math.max(deadline - Date.now(), 0)));
    }
  }
  await verifyInputs();
  await event({ event: 'finished', status: 'PASS', rounds: done });
} catch (error) {
  await event({ event: 'finished', status: 'FAIL', rounds: done, error: error.message, browserErrors });
  throw error;
} finally {
  await browser.close();
}
