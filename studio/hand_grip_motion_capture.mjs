// Validate and capture the isolated grip in the existing hand viewer.
import { chromium } from 'playwright';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { spawn, execFileSync } from 'node:child_process';
import { performance } from 'node:perf_hooks';

const run = process.argv[2] ?? 'grip-motion-reviewed';
if (!/^[a-z0-9][a-z0-9_-]{0,70}$/.test(run)) throw Error('Invalid run');
const folder = `outputs/hand-capabilities/${run}`;
const capture = `${folder}/capture`;
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const fileHash = async path => digest(await readFile(path));
const manifestBytes = await readFile(`${folder}/manifest.json`);
const expectationBytes = await readFile(`${folder}/parity-samples.json`);
const manifest = JSON.parse(manifestBytes);
const expected = JSON.parse(expectationBytes);
const manifestHash = digest(manifestBytes);
if (expected.manifest_sha256 !== manifestHash) throw Error('Stale parity expectations');
await mkdir(capture);

const server = spawn('python', ['-m', 'http.server', '0', '--bind', '127.0.0.1'], {
  env: { ...process.env, PYTHONUNBUFFERED: '1' }, stdio: ['ignore', 'pipe', 'ignore'], windowsHide: true,
});
const command = (name, args) => execFileSync(name, args, { encoding: 'utf8', windowsHide: true });
const report = { status: 'FAIL', manifest_sha256: manifestHash, samples_sha256: digest(expectationBytes),
  tolerance_m: .00001, cases: [], screenshots: [], errors: [] };
let browser;
const started = performance.now();

try {
  const port = await new Promise((resolve, reject) => {
    server.stdout.on('data', value => {
      const match = String(value).match(/port (\d+)/);
      if (match) resolve(match[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error(`Local server closed ${code}`)));
  });
  browser = await chromium.launch({ channel: 'chromium', args: ['--use-angle=d3d11'] });
  report.browser = browser.version();
  const page = await browser.newPage({ viewport: { width: 1360, height: 1160 } });
  page.on('pageerror', error => report.errors.push(error.message));
  const url = `http://127.0.0.1:${port}/studio/hand-capabilities.html?run=${run}`;
  const state = () => page.evaluate(() => window.handCapabilities.state());
  const ready = async id => {
    await page.waitForFunction(id => {
      const viewer = window.handCapabilities;
      return viewer?.error || (viewer?.ready && viewer.selectedId === id);
    }, id);
    const error = await page.evaluate(() => window.handCapabilities.error);
    if (error) throw Error(error);
  };
  const select = async id => {
    await page.evaluate(id => window.handCapabilities.select(id), id);
    await ready(id);
  };
  const motion = manifest.cases.find(item => item.animation);
  await page.goto(url);
  await ready('control');
  if (await page.locator('#animation-controls').count()) throw Error('The static baseline has playback controls');
  if (motion) {
    await page.locator('#case').selectOption(motion.id);
    await ready(motion.id);
    if (motion.animation.reviewView && (await state()).view !== motion.animation.reviewView) throw Error('Wrong initial motion view');
    if (motion.animation.geometryPassed === false && !(await page.locator('#watermark').innerText()).includes('REJECTED ARM GEOMETRY')) {
      throw Error('Rejected arc lacks its diagnostic label');
    }
    await page.locator('#play').click();
    await page.waitForFunction(() => window.handCapabilities.state().time > .12);
    await page.locator('#play').click();
    const paused = await state();
    await page.waitForTimeout(80);
    if ((await state()).time !== paused.time || paused.playing) throw Error('Pause failed');
    await page.locator('input[type=range]').evaluate(input => {
      input.value = '1';
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    if ((await state()).time !== 1) throw Error('Scrub failed');
    const before = (await state()).camera;
    const canvas = await page.locator('canvas').boundingBox();
    await page.mouse.move(canvas.x + canvas.width / 2, canvas.y + canvas.height / 2);
    await page.mouse.down();
    await page.mouse.move(canvas.x + canvas.width / 2 + 80, canvas.y + canvas.height / 2 + 30, { steps: 5 });
    await page.mouse.up();
    if (JSON.stringify(before) === JSON.stringify((await state()).camera)) throw Error('Orbit failed');
    await page.evaluate(() => {
      window.handCapabilities.seek(1.9);
      window.handCapabilities.play(true);
    });
    await page.waitForFunction(() => window.handCapabilities.state().time < .5);
    await page.evaluate(() => window.handCapabilities.play(false));
    const loopResources = await page.evaluate(() => window.handCapabilities.resources());
    if (loopResources.activeMixers !== 1 || loopResources.assetCount !== 1 || loopResources.animationFrame) {
      throw Error('Unexpected resources after pausing a wrapped loop');
    }
    await page.locator('#case').selectOption('control');
    await ready('control');
    const staticResources = await page.evaluate(() => window.handCapabilities.resources());
    if (staticResources.activeMixers || staticResources.assetCount !== 1 || await page.locator('#play').count()) {
      throw Error('Motion state survived switching to the static grip');
    }
    report.controls = { play: true, pause: true, scrub: true, orbit: true, loop_wrap: true, loopResources, staticResources };
  }
  await page.goto(`${url}&capture`);
  await ready('control');
  const take = async (item, t, view, pixels) => {
    await page.evaluate(({ t, view, pixels }) => {
      const wrap = document.querySelector('#canvas-wrap');
      wrap.style.width = `${pixels}px`;
      wrap.style.height = `${pixels}px`;
      window.dispatchEvent(new Event('resize'));
      window.handCapabilities.seek(t);
      window.handCapabilities.view(view);
    }, { t, view, pixels });
    const geometry = await page.evaluate(() => window.handCapabilities.renderCheck());
    if (geometry.width !== pixels || geometry.height !== pixels || geometry.foregroundFraction < .005 || !geometry.triangles) {
      throw Error(`Empty ${item.id} ${view} screenshot`);
    }
    const name = `${item.id}-${Math.round(t * 1000)}ms-${view}-${pixels}.png`;
    const png = await page.locator('#canvas-wrap').screenshot({ path: `${capture}/${name}` });
    report.screenshots.push({ id: item.id, time: t, view, pixels, file: name, sha256: digest(png), geometry, state: await state() });
  };

  for (const item of manifest.cases) {
    const expectedCase = expected.cases.find(row => row.id === item.id);
    if (expectedCase?.glb_sha256 !== item.sha256 || await fileHash(`${folder}/${item.glb}`) !== item.sha256) {
      throw Error(`Unexpected asset revision for ${item.id}`);
    }
    await select(item.id);
    // Evaluate the same checked GLB in the browser's Three.js skinning path.
    // The existing viewer's public surface check is limited to static cases.
    const samples = await page.evaluate(async ({ folder, item, expectedCase }) => {
      const THREE = await import('three');
      const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
      const base = new URL(`/${folder}/`, location.href);
      async function bytes(name, expectedHash) {
        const response = await fetch(new URL(name, base), { cache: 'no-store' });
        if (!response.ok) throw Error(`Missing ${name}`);
        const data = await response.arrayBuffer();
        const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', data)), v => v.toString(16).padStart(2, '0')).join('');
        if (hash !== expectedHash) throw Error(`Served bytes changed for ${name}`);
        return data;
      }
      const asset = await new GLTFLoader().parseAsync(await bytes(item.glb, item.sha256), base.href);
      let skin;
      const meshes = [], nodes = new Map();
      asset.scene.traverse(node => {
        nodes.set(node.userData.name || node.name, node);
        if (node.isMesh) meshes.push(node);
        if (node.isSkinnedMesh) skin = node;
      });
      const mixer = new THREE.AnimationMixer(asset.scene);
      const action = asset.animations.length ? mixer.clipAction(asset.animations[0]).setLoop(THREE.LoopOnce, 1) : null;
      if (action) action.clampWhenFinished = true;
      const p = new THREE.Vector3();
      const maxError = (a, b) => Math.max(...a.map((v, i) => Math.abs(v - b[i])));
      const results = [];
      try {
        for (const sample of expectedCase.samples) {
          if (action) {
            action.reset().play();
            mixer.setTime(sample.time);
          }
          asset.scene.updateMatrixWorld(true);
          skin.skeleton.update();
          const reference = new Float32Array(await bytes(sample.surface, sample.sha256));
          const eqRef = new Float32Array(await bytes(sample.equipment_surface, sample.equipment_sha256));
          if (skin.geometry.attributes.position.count !== sample.vertices || reference.length !== sample.vertices * 3) {
            throw Error('Skin vertex count disagreement');
          }
          let surface = 0, joint = 0;
          for (let i = 0; i < sample.vertices; i++) {
            skin.getVertexPosition(i, p).applyMatrix4(skin.matrixWorld);
            surface = Math.max(surface, Math.hypot(p.x - reference[3 * i], p.y - reference[3 * i + 1], p.z - reference[3 * i + 2]));
          }
          window.handCapabilities.seek(sample.time);
          const viewerNodes = new Map(window.handCapabilities.nodeSnapshot().map(node => [node.name, node]));
          for (const [name, position] of Object.entries(sample.joints)) {
            joint = Math.max(joint, maxError(nodes.get(name).getWorldPosition(p).toArray(), position),
              maxError(viewerNodes.get(name).position, position));
          }
          const eq = nodes.get('Dumbbell');
          const eqMatrix = [0, 1, 2, 3].flatMap(column => sample.equipment.map(row => row[column]));
          const transform = Math.max(maxError(eq.matrixWorld.elements, eqMatrix),
            maxError(viewerNodes.get('Dumbbell').matrixWorld, eqMatrix));
          const eqActual = [];
          eq.traverse(mesh => {
            if (!mesh.isMesh) return;
            const vertices = mesh.geometry.attributes.position;
            for (let i = 0; i < vertices.count; i++) eqActual.push(p.fromBufferAttribute(vertices, i).applyMatrix4(mesh.matrixWorld).toArray());
          });
          const eqExpected = Array.from({ length: eqRef.length / 3 }, (_, i) => eqRef.subarray(3 * i, 3 * i + 3));
          if (!eqActual.length || !eqExpected.length) throw Error('Empty equipment parity input');
          function nearest(a, b) {
            let maximum = 0;
            for (const d of a) {
              let minimum = Infinity;
              for (const e of b) minimum = Math.min(minimum, (d[0] - e[0]) ** 2 + (d[1] - e[1]) ** 2 + (d[2] - e[2]) ** 2);
              maximum = Math.max(maximum, minimum);
            }
            return Math.sqrt(maximum);
          }
          const equipment = Math.max(nearest(eqActual, eqExpected), nearest(eqExpected, eqActual));
          const passed = [surface, joint, transform, equipment].every(error => Number.isFinite(error) && error < .00001);
          results.push({ time: sample.time, vertices: sample.vertices, surface_m: surface, joint_m: joint,
            equipment_matrix_error: transform, equipment_m: equipment, passed });
        }
      } finally {
        mixer.stopAllAction();
        mixer.uncacheRoot(asset.scene);
        skin.skeleton.dispose();
        for (const mesh of meshes) {
          mesh.geometry.dispose();
          for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) material.dispose();
        }
      }
      return results;
    }, { folder, item, expectedCase });
    const passed = samples.every(sample => sample.passed);
    report.cases.push({ id: item.id, glb_sha256: item.sha256, passed, samples });
    console.log(item.id, passed ? 'PASS' : 'FAIL', Math.max(...samples.map(s => s.surface_m)));
    if (!passed) throw Error(`Chromium correspondence failed for ${item.id}`);

    const reviewView = item.animation?.reviewView ?? 'fingers';
    const shots = item.id === 'control' ? [[0, ['palm', 'dorsal', 'side', 'three', 'fingers', 'wrist', 'context']]]
      : item.animation && reviewView === 'context' ? [0, .5, 1, 1.5, 2].map(t => [t, ['context', 'front']])
      : item.animation ? [[0, ['three', 'fingers']], [.5, ['fingers']], [1, ['palm', 'three', 'fingers', 'wrist']],
        [1.5, ['fingers']], [2, ['three', 'fingers']]]
      : [[0, ['three', 'fingers', item.id.startsWith('radial') ? 'palm' : 'side']]];
    for (const [t, views] of shots) for (const pixels of [960, 320]) for (const view of views) await take(item, t, view, pixels);
    if (!item.animation) continue;
    for (const { view, pixels } of report.screenshots.filter(s => s.id === item.id && s.time === 0)) {
      const shot0 = report.screenshots.find(s => s.id === item.id && s.time === 0 && s.view === view && s.pixels === pixels);
      const shotEnd = report.screenshots.find(s => s.id === item.id && s.time === 2 && s.view === view && s.pixels === pixels);
      if (shot0.sha256 !== shotEnd?.sha256) throw Error('Loop endpoint screenshots differ');
    }
    if (item.animation.geometryPassed === false) continue;
    await mkdir(`${capture}/frames`);
    await page.evaluate(view => window.handCapabilities.view(view), reviewView);
    const { duration, fps } = item.animation;
    const frameHashes = [];
    for (let i = 0; i < duration * fps; i++) {
      await page.evaluate(t => window.handCapabilities.seek(t), i / fps);
      const name = `${capture}/frames/${String(i).padStart(4, '0')}.png`;
      frameHashes.push(digest(await page.locator('#canvas-wrap').screenshot({ path: name })));
    }
    if (frameHashes[0] !== frameHashes.at(-1) || new Set(frameHashes).size < 4) {
      throw Error('Encoded capture source lacks motion or identical looping hold frames');
    }
    const video = `${folder}/quick-peek.mp4`;
    // Use the same fixed-quality intra encode at each held loop boundary.
    // This preserves first/last decoded equality under ordinary H.264 playback.
    command('ffmpeg', ['-n', '-v', 'error', '-framerate', String(fps), '-i', `${capture}/frames/%04d.png`,
      '-an', '-c:v', 'libx264', '-qp', '18', '-pix_fmt', 'yuv420p', '-g', String(frameHashes.length), '-sc_threshold', '0',
      '-force_key_frames', `expr:eq(n,0)+eq(n,${frameHashes.length - 1})`, '-movflags', '+faststart', video]);
    const probe = JSON.parse(command('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', video]));
    const stream = probe.streams.find(s => s.codec_type === 'video');
    if (stream.width !== 320 || stream.height !== 320 || Number(stream.nb_frames) !== duration * fps || Number(probe.format.duration) !== duration) {
      throw Error('Wrong encoded quick-peek timing or size');
    }
    const decoded = command('ffmpeg', ['-v', 'error', '-i', video, '-f', 'framemd5', '-']).split(/\r?\n/)
      .filter(line => line.startsWith('0,')).map(line => line.split(',').at(-1).trim());
    if (decoded.length !== frameHashes.length || decoded[0] !== decoded.at(-1) || new Set(decoded).size < 4) {
      throw Error('Encoded preview dropped motion or changed the loop boundary');
    }
    report.video = { file: 'quick-peek.mp4', sha256: await fileHash(video), bytes: Number(probe.format.size),
      pixels: 320, duration, fps, frames: frameHashes.length, frames_sha256: frameHashes, endpoint_images_equal: true,
      decoded_endpoints_equal: true, distinct_decoded_frames: new Set(decoded).size };
  }
  await page.evaluate(() => window.handCapabilities.dispose());
  report.disposed = await page.evaluate(() => window.handCapabilities.resources());
  for (const key of ['assetCount', 'activeMixers', 'animationFrame', 'overlayObjects', 'geometries', 'textures', 'programs']) {
    if (report.disposed[key]) throw Error(`Resource survived disposal: ${key}`);
  }
  if (report.errors.length) throw Error('Browser reported page errors');
  report.status = 'PASS';
} finally {
  await browser?.close();
  server.kill();
  report.seconds = (performance.now() - started) / 1000;
  await writeFile(`${capture}/browser.json`, JSON.stringify(report, null, 2), { flag: 'wx' });
}
