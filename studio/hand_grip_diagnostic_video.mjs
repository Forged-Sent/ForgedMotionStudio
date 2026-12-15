// Record the rejected geometry with the viewer's diagnostic watermark.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync, spawn } from 'node:child_process';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const run = process.argv[2];
if (!/^curl-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(run ?? '')) throw Error('Choose a curl diagnostic run');
const folder = 'outputs/hand-capabilities/' + run;
const capture = folder + '/capture';
const browserFile = capture + '/browser.json';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const contents = async file => {
  const bytes = await readFile(file);
  return { value: JSON.parse(bytes), sha256: digest(bytes) };
};
const [manifest, geometry, evidence] = await Promise.all([
  contents(folder + '/manifest.json'),
  contents(folder + '/geometry.json'),
  contents(browserFile),
]);
const moving = manifest.value.cases.find(item => item.id === 'wrist-mounted');
const expected = evidence.value.cases.find(item => item.id === moving.id);
const { duration, fps, reviewView } = moving.animation;
if (moving.animation.geometryPassed !== false || geometry.value.deformation_pass !== false ||
    geometry.value.status !== 'BLOCKED' || geometry.sha256 !== manifest.value.geometry_sha256 ||
    geometry.value.glb_sha256 !== moving.sha256 || expected?.glb_sha256 !== moving.sha256 ||
    !expected.passed || evidence.value.status !== 'PASS' || evidence.value.manifest_sha256 !== manifest.sha256 ||
    evidence.value.video !== undefined || duration !== 2 || fps !== 24) {
  throw Error('Expected the verified readback of a blocked curl diagnostic');
}
if (digest(await readFile(folder + '/' + moving.glb)) !== moving.sha256) {
  throw Error('The diagnostic GLB differs from the consumer receipt');
}

const frames = capture + '/diagnostic-frames';
await mkdir(frames);
const server = spawn('python', ['-m', 'http.server', '0', '--bind', '127.0.0.1'], {
  env: { ...process.env, PYTHONUNBUFFERED: '1' }, stdio: ['ignore', 'pipe', 'ignore'], windowsHide: true,
});
const command = (name, args) => execFileSync(name, args, {encoding:'utf8', windowsHide:true});
let browser;

try {
  const port = await new Promise((resolve, reject) => {
    server.stdout.on('data', chunk => {
      const match = String(chunk).match(/port (\d+)/);
      if (match) resolve(match[1]);
    });
    server.on('error', reject);
    server.on('exit', code => reject(Error('Diagnostic server exited ' + code)));
  });
  browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
  const page = await browser.newPage({viewport:{width:320,height:320}, deviceScaleFactor:1});
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('http://127.0.0.1:' + port + '/studio/hand-capabilities.html?run=' + run +
    '&case=' + moving.id + '&capture');
  await page.waitForFunction(() => window.handCapabilities?.ready || window.handCapabilities?.error);
  const selected = await page.evaluate(({id, reviewView}) => {
    const viewer = window.handCapabilities;
    if (viewer.error || viewer.selectedId !== id) throw Error(viewer.error || 'Wrong animated diagnostic');
    const item = viewer.manifest.cases.find(value => value.id === id);
    const wrap = document.querySelector('#canvas-wrap');
    wrap.style.width = wrap.style.height = '320px';
    window.dispatchEvent(new Event('resize'));
    viewer.play(false);
    viewer.view(reviewView);
    return {sha256:item.sha256, watermark:document.querySelector('#watermark').textContent};
  }, {id:moving.id, reviewView});
  assert.equal(selected.sha256, moving.sha256);
  assert.match(selected.watermark, /REJECTED ARM GEOMETRY/);
  const frameHashes = [];
  for (let i = 0; i < duration * fps; i++) {
    await page.evaluate(time => window.handCapabilities.seek(time), i / fps);
    const filename = frames + '/' + String(i).padStart(4, '0') + '.png';
    frameHashes.push(digest(await page.locator('#canvas-wrap').screenshot({path:filename})));
  }
  if (frameHashes[0] !== frameHashes.at(-1) || new Set(frameHashes).size < 4 || errors.length) {
    throw Error('The diagnostic capture changed its hold boundary or failed to play');
  }
  const video = folder + '/quick-peek.mp4';
  command('ffmpeg', ['-n', '-v', 'error', '-framerate', String(fps), '-i', frames + '/%04d.png',
    '-an', '-c:v', 'libx264', '-qp', '18', '-pix_fmt', 'yuv420p', '-g', String(frameHashes.length),
    '-sc_threshold', '0', '-force_key_frames', 'expr:eq(n,0)+eq(n,' + (frameHashes.length - 1) + ')',
    '-movflags', '+faststart', video]);
  const probe = JSON.parse(command('ffprobe', ['-v','error','-show_streams','-show_format','-of','json',video]));
  const stream = probe.streams.find(row => row.codec_type === 'video');
  const decoded = command('ffmpeg', ['-v','error','-i',video,'-f','framemd5','-']).split(/\r?\n/)
    .filter(line => line.startsWith('0,')).map(line => line.split(',').at(-1).trim());
  if (stream.width !== 320 || stream.height !== 320 || Number(probe.format.duration) !== duration ||
      Number(stream.nb_frames) !== frameHashes.length || decoded.length !== frameHashes.length ||
      decoded[0] !== decoded.at(-1) || new Set(decoded).size < 4) {
    throw Error('Decoded MP4 differs from the diagnostic recording contract');
  }
  if (digest(await readFile(browserFile)) !== evidence.sha256 ||
      digest(await readFile(folder + '/manifest.json')) !== manifest.sha256 ||
      digest(await readFile(folder + '/geometry.json')) !== geometry.sha256) {
    throw Error('Review inputs changed during diagnostic capture');
  }
  evidence.value.video = {
    file:'quick-peek.mp4', sha256:digest(await readFile(video)), pixels:320, duration, fps,
    bytes:Number(probe.format.size), frames:frameHashes.length, frames_sha256:frameHashes,
    endpoint_images_equal:true, decoded_endpoints_equal:true, distinct_decoded_frames:new Set(decoded).size,
    diagnostic_only:true, watermark:selected.watermark, geometry_sha256:geometry.sha256,
    recorder_sha256:digest(await readFile(new URL(import.meta.url))),
  };
  const temporary = capture + '/browser-recorded.json';
  await writeFile(temporary, JSON.stringify(evidence.value, null, 2) + '\n', {flag:'wx'});
  await rename(temporary, browserFile);
  console.log(evidence.value.video.sha256, frameHashes.length, 'blocked diagnostic frames');
} finally {
  await browser?.close();
  server.kill();
}
