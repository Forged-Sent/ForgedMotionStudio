// Manual cross-language proof for a private installation. The Python side
// independently checks the read-only app records and the trusted cache pin.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile, readdir} from 'node:fs/promises';
import {join, relative, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {openFilmCache} from '../studio/consumer_cache.js';

const args = process.argv.slice(2);
if (args.length !== 3) throw Error('Supply cache folder, trusted SHA-256 and read-only app content directory.');
const [folder, pin] = args;
const script = fileURLToPath(new URL('consumer_cache_plan.py', import.meta.url));
const expected = JSON.parse(execFileSync('python', ['-S', script, ...args], {timeout:120000}));
assert.equal(expected.status, 'PASS');
assert.equal(expected.cache_sha256, pin);
const hash = data => createHash('sha256').update(data).digest('hex');
const entries = new Map();
for (const item of await readdir(folder, {recursive:true, withFileTypes:true})) {
  if (item.isDirectory()) continue;
  assert.ok(item.isFile());
  const path = join(item.parentPath, item.name);
  entries.set(relative(folder, path).split(sep).join('/'), new Blob([await readFile(path)]));
}
const reader = await openFilmCache(entries, pin);
const {lookup, films} = JSON.parse(await entries.get('cache.json').text());
const stream = createHash('sha256');
const sortedKeys = (_, value) => value && typeof value === 'object' && !Array.isArray(value)
  ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]])) : value;
const observe = record => stream.update(JSON.stringify(record, sortedKeys) + '\n');
let contexts = 0, rejected = 0, opened = 0, payloads = 0;
const setups = ['Full Gym', 'Home Gym (Barbell + Dumbbells)', 'Dumbbells Only', 'Bodyweight Only'];
for (const [index, day] of lookup.days.entries()) {
  for (const [position, movementId] of day.exercises.entries()) {
    for (const fourthDay of [false, true]) for (const equipment of setups) {
      contexts++;
      const row = {schema:'fms-fns-row/1', program:'Forged', day:index+1, position, fourthDay,
        movementId, equipment, movements_sha256:expected.movements_sha256, workouts_sha256:expected.workouts_sha256};
      const inactive = day.sessionType === 'Rest' || (day.templateDay === 6 && !fourthDay);
      if (inactive) assert.throws(() => reader.resolve(row));
      const result = inactive ? {decision:'INACTIVE', row} : reader.resolve(row);
      observe(result);
      if (result.decision !== 'CHOOSE_FILM') {
        assert.throws(() => reader.openFilm(row, films[0].film_id));
        rejected++;
        continue;
      }
      for (const {film_id} of films) {
        const {match, files} = reader.openFilm(row, film_id);
        observe(match);
        opened++;
        for (const name of [...files.keys()].sort()) {
          observe([name, hash(Buffer.from(await files.get(name).arrayBuffer()))]);
          payloads++;
        }
      }
    }
  }
}
const responses = stream.digest('hex');
assert.equal(responses, expected.responses_sha256);
assert.equal(contexts, expected.counts.positions * setups.length * 2);
assert.equal(rejected, expected.rejected.inactive + expected.rejected.DIAGNOSTIC + expected.rejected.UNMAPPED);
assert.equal(opened, expected.counts.opened);
assert.equal(payloads, expected.counts.payloads);
console.log(JSON.stringify({...expected, javascript:{contexts, rejected, opened, payloads, responses_sha256:responses}}));
