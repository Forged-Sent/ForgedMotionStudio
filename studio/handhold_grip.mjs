// Offline gate for the unchanged Handhold source. No assets are loaded from it.
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const upstream = resolve(root, 'work/hand-research/handhold');
const revision = '270b74ee4d5c64f8e7d7ac19aea760115d3aba59';
const licenseSha256 = 'f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563';
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const git = (...args) => execFileSync('git', ['-C', upstream, ...args], {encoding:'utf8', windowsHide:true}).trim();
if (git('rev-parse', 'HEAD') !== revision) throw Error('Unreviewed Handhold revision');
const files = ['src', 'package.json', 'package-lock.json', 'LICENSE'];
git('diff', '--exit-code', 'HEAD', '--', ...files);
if (git('ls-files', '--others', '--', 'src')) throw Error('Unexpected files under Handhold src');
const notice = readFileSync(resolve(upstream, 'LICENSE'));
if (sha256(notice) !== licenseSha256 || !notice.equals(readFileSync(resolve(root, 'docs/research/HANDHOLD-MIT.txt')))) {
  throw Error('Handhold MIT notice differs from the pinned source');
}

const run = process.argv[2];
if (!/^named-grip-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(run ?? '')) throw Error('Expected a named-grip-* run');
const folder = resolve(root, 'outputs/hand-capabilities', run);
if (realpathSync(folder).toLowerCase() !== folder.toLowerCase()) throw Error('Output directory is redirected');
const source = resolve(folder, 'solver-input.json');
const bytes = readFileSync(source);
const vite = pathToFileURL(resolve(upstream, 'node_modules/vite/dist/node/index.js')).href;
const { runnerImport } = await import(vite);
const { module } = await runnerImport(resolve(root, 'studio/handhold_grip.ts'), {
  root:upstream, configFile:false, logLevel:'error',
});
const cases = await module.solve(JSON.parse(bytes.toString('utf8')));
if (!bytes.equals(readFileSync(source))) throw Error('Solver input changed during solve');
writeFileSync(resolve(folder, 'solver-output.json'), JSON.stringify({
  schema:'fms-handhold-candidates/1', revision, license_sha256:licenseSha256,
  input_sha256:sha256(bytes), cases,
}, null, 2) + '\n', {flag:'wx'});
