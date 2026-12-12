// Each journey owns a new leaf. A retry must never inherit an earlier receipt.
import {link, mkdir, mkdtemp, unlink, writeFile} from 'node:fs/promises';
import {dirname, join, resolve} from 'node:path';
import {randomUUID} from 'node:crypto';
import {spawn} from 'node:child_process';

export async function beginCapture(directory) {
  const out = resolve(directory);
  await mkdir(dirname(out), {recursive:true});
  await mkdir(out);
  process.env.CHROME_LOG_FILE = join(out, 'chromium.log');
  return out;
}

export async function uniqueCapture(parent, prefix) {
  const root = resolve(process.env.FMS_EVIDENCE_ROOT || parent);
  await mkdir(root, {recursive:true});
  const out = await mkdtemp(join(root, prefix + '-'));
  process.env.CHROME_LOG_FILE = join(out, 'chromium.log');
  return out;
}

export async function publishJourney(out, report, filename = 'journey.json') {
  if (!/^[a-z][a-z0-9-]*\.json$/.test(filename)) throw Error('Invalid capture receipt filename');
  const temp = join(out, '.' + randomUUID() + '.tmp');
  await writeFile(temp, JSON.stringify(report, null, 2) + '\n', {flag:'wx', flush:true});
  try {
    // Linking a complete file is atomic and fails if another writer won.
    await link(temp, join(out, filename));
  } finally {
    await unlink(temp);
  }
}

export async function finishCapture(out, report, browser, server, filename) {
  try {
    try {
      await browser?.close();
    } finally {
      server?.kill();
    }
  } catch (error) {
    report.status = 'NOT VERIFIED';
    report.cleanup = error.message;
    throw error;
  } finally {
    await publishJourney(out, report, filename);
  }
}

// Installed in Chromium before loading the page, without retaining GL objects.
export function trackResources() {
  const live = {}, created = {}, released = {};
  for (const kind of ['Buffer', 'Texture', 'VertexArray', 'Program', 'Framebuffer', 'Renderbuffer', 'ObjectURL', 'ImageBitmap']) {
    live[kind] = created[kind] = released[kind] = 0;
    const target = kind === 'ObjectURL' ? URL : WebGL2RenderingContext.prototype;
    const owned = kind === 'ObjectURL' ? new Set() : new WeakSet();
    function add(value) {
      if (value && !owned.has(value)) {
        owned.add(value);
        live[kind]++;
        created[kind]++;
      }
      return value;
    }
    function drop(value) {
      if (owned.delete(value)) {
        live[kind]--;
        released[kind]++;
      }
    }
    if (kind === 'ImageBitmap') {
      const create = window.createImageBitmap, close = ImageBitmap.prototype.close;
      window.createImageBitmap = (...args) => create(...args).then(add);
      ImageBitmap.prototype.close = function() {
        close.call(this);
        drop(this);
      };
      continue;
    }
    for (const create of [true, false]) {
      const name = (create ? 'create' : kind === 'ObjectURL' ? 'revoke' : 'delete') + kind;
      const original = target[name];
      target[name] = function(...args) {
        const result = original.apply(this, args);
        if (create) add(result);
        else drop(args[0]);
        return result;
      };
    }
  }
  window.live = live;
  window.resourceTotals = {created, released};
}

export async function studioJourney(directory, run) {
  const out = await beginCapture(directory);
  const report = {status:'NOT VERIFIED', errors:[]};
  let browser, server;
  try {
    const {chromium} = await import('playwright');
    server = spawn('python', ['-B', '-u', 'studio/serve.py', '--port', '0'],
      {windowsHide:true, stdio:['ignore','pipe','inherit']});
    const origin = await new Promise((resolve, reject) => {
      server.stdout.on('data', chunk => {
        const match = String(chunk).match(/http:\/\/127\.0\.0\.1:\d+/);
        if (match) resolve(match[0]);
      });
      server.once('error', reject);
      server.once('exit', code => reject(Error('Studio exited ' + code)));
    });
    browser = await chromium.launch({channel:'chromium', args:['--use-angle=d3d11']});
    report.chromium = browser.version();
    await run({out, browser, origin, report});
    if (report.errors.length) throw Error(report.errors.join('\n'));
    report.status = 'PASS';
  } catch (error) {
    report.failure = error.stack || error.message;
    throw error;
  } finally {
    await finishCapture(out, report, browser, server);
  }
  console.log('PASS · ' + join(out, 'journey.json'));
}
