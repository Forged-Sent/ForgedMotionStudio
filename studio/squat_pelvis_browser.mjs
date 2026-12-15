// Sample the actual GLB in Chromium and render both revisions from each control camera.
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const relativeStage = process.argv[2];
if (!/^work\/pelvis-consumer-[a-zA-Z0-9_-]+$/.test(relativeStage)) throw Error('Expected a private consumer stage');
const root = fileURLToPath(new URL('..', import.meta.url));
const stage = resolve(root, relativeStage);
const job = JSON.parse(await readFile(stage + '/job.json'));
const out = resolve(root, job.out);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const server = spawn('python', ['-m', 'http.server', '0', '--bind', '127.0.0.1'], {
  cwd: root, env: { ...process.env, PYTHONUNBUFFERED: '1' }, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true,
});
server.stderr.resume();
let browser;
try {
  const port = await new Promise((resolve, reject) => {
    server.stdout.on('data', bytes => {
      const found = String(bytes).match(/port (\d+)/);
      if (found) resolve(found[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Local file server exited with ' + code)));
  });
  const origin = 'http://127.0.0.1:' + port;
  // ANGLE on Windows can emit debug.log in the GPU process's working directory.
  process.chdir(stage);
  const gpuLog = join(stage, 'chromium-driver.log');
  browser = await chromium.launch({ env: { ...process.env, CHROME_LOG_FILE: gpuLog }, args: ['--log-file=' + gpuLog] });
  const page = await browser.newPage({ viewport: { width: 1920, height: 960 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const url = origin + '/pelvis-capture';
  const html = `<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box}
    html,body{margin:0;background:#10151c;color:white;font:14px sans-serif}
    main{display:flex;width:max-content}section{position:relative}canvas{display:block}
    strong{position:absolute;top:3%;left:3%;font-size:clamp(12px,2.5cqw,24px);background:#10151cdd;padding:3px 5px}
    section{container-type:inline-size}</style>
    <script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js",
    "three/addons/":"/node_modules/three/examples/jsm/"}}</script><main></main>`;
  await page.route(url, route => route.fulfill({ contentType: 'text/html', body: html }));
  await page.goto(url);
  const info = await page.evaluate(async job => {
    const T = await import('three');
    const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
    const hex = async buffer => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', buffer)),
      v => v.toString(16).padStart(2, '0')).join('');
    const panels = {};
    const cases = {};
    for (const [label, entry] of Object.entries(job.cases)) {
      const response = await fetch('/' + entry.model);
      if (!response.ok) throw Error('Model fetch failed with HTTP ' + response.status);
      const bytes = await response.arrayBuffer();
      const digest = await hex(bytes);
      if (digest !== entry.sha256) throw Error('Served different model bytes for ' + label);
      const gltf = await new GLTFLoader().parseAsync(bytes, '');
      const skins = [];
      gltf.scene.traverse(o => { if (o.isSkinnedMesh) skins.push(o); });
      if (skins.length !== 1 || gltf.animations.length !== 1) throw Error('Unexpected browser skin or clip count');
      const [mesh] = skins;
      const count = mesh.geometry.attributes.position.count;
      const topology = await hex(Uint32Array.from(mesh.geometry.index.array).buffer);
      if (count !== job.vertices || topology !== job.topology_sha256) throw Error('Browser vertex or face IDs changed');
      const mixer = new T.AnimationMixer(gltf.scene);
      const action = mixer.clipAction(gltf.animations[0]);
      action.setLoop(T.LoopOnce, 1);
      action.clampWhenFinished = true;
      const scene = new T.Scene();
      scene.background = new T.Color(0x10151c);
      scene.add(gltf.scene, new T.HemisphereLight(0xdfe8ff, 0x30343a, 1.6));
      const light = new T.DirectionalLight(0xffffff, 2.2);
      light.position.set(3, 5, 2);
      scene.add(light);
      const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
      renderer.setPixelRatio(1);
      const wrap = document.createElement('section');
      const caption = document.createElement('strong');
      wrap.append(renderer.domElement, caption);
      document.querySelector('main').append(wrap);
      const title = job.titles[label];
      panels[label] = { mesh, mixer, action, scene, renderer, wrap, caption, title };
      cases[label] = { sha256: digest, topology_sha256: topology, duration: action.getClip().duration, times: [] };
    }
    function pose(panel, t) {
      panel.action.reset().play();
      panel.mixer.setTime(t);
      if (Math.abs(panel.action.time - t) > 1e-7) throw Error('Failed to seek the requested phase');
      panel.scene.updateMatrixWorld(true);
      panel.mesh.skeleton.update();
    }
    window.readback = (label, t) => {
      const panel = panels[label];
      pose(panel, t);
      const xyz = new Float64Array(job.vertices * 3);
      const v = new T.Vector3();
      for (let i = 0; i < job.vertices; i++) {
        panel.mesh.getVertexPosition(i, v).applyMatrix4(panel.mesh.matrixWorld).toArray(xyz, 3 * i);
      }
      // Keep the browser's double precision across the Playwright transport.
      const bytes = new Uint8Array(xyz.buffer), chunks = [];
      for (let start = 0; start < bytes.length; start += 32768) {
        chunks.push(String.fromCharCode(...bytes.subarray(start, start + 32768)));
      }
      return btoa(chunks.join(''));
    };
    window.draw = (view, kind, size) => {
      // The full-body front (+Z) and right side (-X) views share a fixed
      // center and scale across the whole loop. Detail targets use one
      // control witness for both meshes, including when the sheets separate.
      const orthogonal = view.camera === 'front' || view.camera === 'side';
      const field = { context: orthogonal ? 2.04 : 1.82, close: .34, tracking: .78 }[kind];
      const target = kind === 'context' ? new T.Vector3(0, orthogonal ? .875 : .83, 0)
        : new T.Vector3(...view.origin);
      const direction = view.camera === 'front' ? [0, 0, 1] : view.camera === 'side' ? [-1, 0, 0] : [.32, .08, 1];
      const camera = new T.OrthographicCamera(-field / 2, field / 2, field / 2, -field / 2, .01, 8);
      camera.position.copy(target).add(new T.Vector3(...direction).normalize().multiplyScalar(3.5));
      camera.lookAt(target);
      for (const panel of Object.values(panels)) {
        pose(panel, view.seconds);
        panel.renderer.setSize(size, size);
        panel.wrap.style.width = size + 'px';
        panel.caption.textContent = panel.title + ' · ' + view.seconds.toFixed(3) + ' s';
        panel.renderer.render(panel.scene, camera);
        if (!panel.renderer.info.render.triangles) throw Error('Missing rendered body geometry');
      }
      return { camera: camera.position.toArray(), target: target.toArray(), field_width_m: field };
    };
    return { three_revision: T.REVISION, cases };
  }, job);
  for (const label of Object.keys(info.cases)) {
    for (const [index, t] of job.times.entries()) {
      const encoded = await page.evaluate(([key, time]) => window.readback(key, time), [label, t]);
      const bytes = Buffer.from(encoded, 'base64');
      if (bytes.length !== job.vertices * 24) throw Error('Incomplete surface readback');
      await writeFile(`${stage}/${label}-${index}-browser.bin`, bytes, { flag: 'wx' });
      info.cases[label].times.push(t);
    }
  }
  const captures = [];
  for (const [name, view] of Object.entries(job.views)) {
    for (const size of [320, 960]) {
      for (const kind of view.kinds ?? ['context', 'close']) {
        const camera = await page.evaluate(args => window.draw(...args), [view, kind, size]);
        const file = `${name}-${kind}-${size}.png`;
        const png = await page.locator('main').screenshot({ path: join(out, file) });
        if (png.readUInt32BE(16) !== 2 * size || png.readUInt32BE(20) !== size) throw Error('Wrong comparison size');
        captures.push({ file, sha256: hash(png), seconds: view.seconds, pixels_per_panel: size, ...camera });
      }
    }
  }
  const recordingFrames = {};
  for (const [name, cameraName] of Object.entries(job.recordings)) {
    const dir = join(stage, name);
    await mkdir(dir);
    const frames = [];
    for (const [i, frame] of job.tracking.entries()) {
      const kind = cameraName === 'tracking' ? 'tracking' : 'context';
      const camera = await page.evaluate(args => window.draw(...args), [{ ...frame, camera: cameraName }, kind, 512]);
      const file = String(i).padStart(4, '0') + '.png';
      const png = await page.locator('main').screenshot({ path: join(dir, file) });
      frames.push({ seconds: frame.seconds, sha256: hash(png), ...camera });
    }
    recordingFrames[name] = frames;
  }
  if (errors.length) throw Error(errors.join('\n'));
  await writeFile(stage + '/browser.json', JSON.stringify({ ...info, chromium: browser.version(), captures,
    recording_frames: recordingFrames }));
} finally {
  await browser?.close();
  server.kill();
}
