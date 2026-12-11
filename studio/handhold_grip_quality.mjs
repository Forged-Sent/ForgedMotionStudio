// Offline wrench diagnostic on finite exported shaft witnesses.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFile, realpath, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const upstream = resolve(root, 'work/hand-research/handhold');
const revision = '270b74ee4d5c64f8e7d7ac19aea760115d3aba59';
const licenseSha256 = 'f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const git = (...args) => execFileSync('git', ['-C', upstream, ...args], { encoding: 'utf8', windowsHide: true }).trim();
const pinned = {
  'src/core/grasp/quality.ts': '7a2fd7bc39e12a667a38d13fe49534710656db8690e3261dc439b92cc560e116',
  'src/core/grasp/lp.ts': '98cdcb09f2fe2d5ebbf40a55d40344f985bf994534014eb31dcaede18b7a5ce8',
  'package-lock.json': 'ce176e92c8ec4af904d59a192c7b42e432c31e741659bfc4f9904c2d4ef7ce5a',
};
assert.equal(git('rev-parse', 'HEAD'), revision);
git('diff', '--exit-code', 'HEAD', '--', 'src', 'package.json', 'package-lock.json', 'LICENSE');
assert.equal(git('ls-files', '--others', '--', 'src'), '');
for (const [file, digest] of Object.entries(pinned)) assert.equal(sha(await readFile(resolve(upstream, file))), digest);
const run = process.argv[2];
assert.match(run ?? '', /^grip-adapter-[a-z0-9]+(?:-[a-z0-9]+)*$/);
const folder = resolve(root, 'outputs/hand-capabilities', run);
assert.equal((await realpath(folder)).toLowerCase(), folder.toLowerCase());
const notice = await readFile(resolve(upstream, 'LICENSE'));
assert.equal(sha(notice), licenseSha256);
for (const file of [resolve(root, 'docs/research/HANDHOLD-MIT.txt'), resolve(folder, 'licenses/HANDHOLD-MIT.txt')]) {
  assert(notice.equals(await readFile(file)));
}

const manifest = JSON.parse(await readFile(resolve(folder, 'manifest.json')));
const input = await readFile(resolve(folder, 'geometry.json'));
assert.equal(sha(input), manifest.measure_sha256);
const geometry = JSON.parse(input);
assert.equal(geometry.schema, 'fms-mpfb-grip-adapter/1');
assert.equal(geometry.handhold_revision, revision);
assert.equal(geometry.public_ready, false);

const dep = name => pathToFileURL(resolve(upstream, name)).href;
const { runnerImport } = await import(dep('node_modules/vite/dist/node/index.js'));
const { Vector3 } = await import(dep('node_modules/three/build/three.module.js'));
const { module } = await runnerImport(resolve(upstream, 'src/core/grasp/quality.ts'), {
  root: upstream, configFile: false, logLevel: 'error', cacheDir: resolve(folder, 'handhold-cache'),
});

const digits = ['palm', 'thumb', 'index', 'middle', 'ring', 'little'];
const vector = values => {
  assert.equal(values.length, 3);
  assert(values.every(Number.isFinite));
  return new Vector3(...values);
};
const cases = {};
for (const [id, row] of Object.entries(geometry.cases)) {
  if (!row.seated) continue;
  const entry = manifest.cases.find(item => item.id === id);
  assert.match(entry.glb, /^[a-z0-9-]+\.glb$/);
  assert.equal(row.glb_sha256, entry.sha256);
  assert.equal(sha(await readFile(resolve(folder, entry.glb))), entry.sha256);
  const gravity = vector(row.world_from_equipment[1].slice(0, 3)).negate().normalize();
  const scores = [];
  for (const closure of [0, .00025, .001, .005]) {
    const contacts = [];
    for (const [i, pad] of digits.entries()) {
      const patch = row.pads[pad];
      const witness = patch.nearest_sample;
      if (!patch.passed || witness.gap_m > closure) continue;
      assert(patch.patch_faces.includes(witness.hand_face_index));
      const point = vector(witness.equipment_point);
      const normal = vector(witness.equipment_normal);
      assert(Math.abs(normal.length() - 1) < 1e-6);
      assert(Math.abs(normal.dot(vector(witness.hand_normal)) - witness.normal_dot) < 1e-6);
      assert(witness.normal_dot <= -.5);
      contacts.push({ pad, point, normal, finger: i - 1, link: pad === 'palm' ? 0 : 2 });
    }
    for (const friction of [0, .3, .6]) {
      const result = module.graspQuality(contacts, { friction, gravity, com: new Vector3(), lever: .07, mode: 'fixed' });
      scores.push({ closure_assumption_m: closure, friction, pads: contacts.map(contact => contact.pad),
        supports_unit_gravity: result.stable, grip_force_in_weights: Number.isFinite(result.effort) ? result.effort : null,
        directional_robustness: result.robustness });
    }
  }
  cases[id] = { glb_sha256: row.glb_sha256, gravity_in_equipment: gravity.toArray(), scores };
  const atOneMillimetre = scores.find(score => score.closure_assumption_m === .001 && score.friction === .6);
  console.log(id, atOneMillimetre.supports_unit_gravity, atOneMillimetre.pads);
}
assert.equal(sha(await readFile(resolve(folder, 'geometry.json'))), manifest.measure_sha256);
await writeFile(resolve(folder, 'handhold-quality.json'), JSON.stringify({
  schema: 'fms-handhold-shaft-wrench/1', revision, license_sha256: licenseSha256, upstream: pinned,
  geometry_sha256: manifest.measure_sha256, real_contact_forces: 'NOT VERIFIED', cases,
}, null, 2) + '\n', { flag: 'wx' });
