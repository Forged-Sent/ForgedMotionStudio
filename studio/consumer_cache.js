// Read the native files directly. The caller supplies the cache.json digest
// from trusted Python verification, never a digest found beside the files.
import {activeDay, exactFilm, slotFilms} from './consumer_lookup.js';

const gates = ['movement', 'appearance', 'anatomy', 'safety', 'artwork', 'redistribution'];
const names = new Map([
  ['preview.mp4', 'video'], ['poster.png', 'poster'], ['manifest.json', 'manifest'],
  ['ATTRIBUTION.md', 'attribution'], ['licenses/MPFB-ASSETS-CC0.md', 'license'],
  ['licenses/MPFB-CODE-GPL3.md', 'license'], ['licenses/MPFB-LICENSE.md', 'license'],
  ['licenses/OPENGYM-MIT.txt', 'license'], ['licenses/THREE-LICENSE.txt', 'license']
]);
const rowKeys = ['day','equipment','fourthDay','movementId','movements_sha256','position',
  'program','schema','workouts_sha256'];
const fingerprint = s => typeof s === 'string' && /^[0-9a-f]{64}$/.test(s);
const decode = data => JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(data));
const privateOnly = record => record.development_only === true && record.public_ready === false &&
  record.technique_review === 'pending' && gates.every(key => record.review?.[key + '_approved'] === false);

async function checkedBytes(file, size, pin, signal) {
  signal?.throwIfAborted();
  if (!fingerprint(pin) || !Number.isSafeInteger(size) || size < 1 || file?.size !== size)
    throw Error('Missing or incorrectly sized offline file.');
  const data = await file.arrayBuffer();
  signal?.throwIfAborted();
  const hash = await crypto.subtle.digest('SHA-256', data);
  signal?.throwIfAborted();
  if (data.byteLength !== size ||
      Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2,'0')).join('') !== pin)
    throw Error('Offline file differs from the trusted catalog.');
  return data;
}

function validateFilm(cache, film) {
  const {binding, review, request, presentation:view} = film;
  const profile = cache.profiles[binding.variation_id];
  const pair = cache.candidates.find(c => c.equipment === binding.equipment && c.movementId === binding.movementId);
  const [name, mode] = cache.lookup.movements[binding.movementId]?.[binding.equipment] ?? [];
  if (!privateOnly(film) || !fingerprint(film.film_id) || film.status !== 'TECHNICAL_PREVIEW' ||
      profile?.status !== film.status || profile.public_ready !== false ||
      binding.mapping !== 'candidate' || pair?.mapping !== 'candidate' ||
      binding.variation_id !== request.variation_id || pair.variation_id !== request.variation_id ||
      name !== binding.displayName || mode !== binding.weightMode || pair.displayName !== name ||
      pair.weightMode !== mode || review.technical !== 'PASS' || review.public_ready !== false ||
      review.movement !== 'unapproved' || review.anatomy !== 'unapproved' || review.redistribution !== 'unreviewed' ||
      ![25,30].includes(view.fps) || view.frames !== request.parameters.duration_s * view.fps ||
      view.duration_s !== request.parameters.duration_s || view.codec !== 'h264' || view.loop_policy !== 'play_once' ||
      !Number.isInteger(view.poster_frame) || view.poster_frame < 0 || view.poster_frame >= view.frames)
    throw Error('Unavailable offline film or review state.');
}

// The independent index pin authenticates the full source and rights bytes.
// Compare the overlapping fields as well, so no client mixes two projections.
function validateManifest(cache, film, manifest) {
  const {source} = manifest;
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  const files = film.files.filter(m => m.role !== 'manifest').map(m => ({...m, path:m.path.slice(65)}));
  if (manifest.schema !== 'fms-consumer-bundle/1' || manifest.movements_sha256 !== cache.movements_sha256 ||
      manifest.film_id !== film.film_id || manifest.status !== film.status ||
      manifest.development_only !== true || manifest.public_ready !== false ||
      !same(manifest.binding,film.binding) || !same(manifest.review,film.review) || !same(manifest.files,files) ||
      !fingerprint(film.source_sha256) || manifest.source_sha256 !== film.source_sha256 ||
      source.schema !== 'fms-consumer-source/1' || !same(source.request,film.request) ||
      !same(source.presentation,film.presentation) || source.evidence.contact !== 'PASS' ||
      source.evidence.gltf_errors !== 0 || source.rights.reference.rights_review !== 'unreviewed' ||
      source.rights.reference.included_media !== false || !source.rights.motion_license ||
      source.motion.license !== source.rights.motion_license || !fingerprint(source.files_sha256['model.glb']) ||
      !['technical','movement','anatomy','redistribution','public_ready'].every(k =>
        source.approval[k] === film.review[k]) ||
      !files.every(m => source.files_sha256[m.path] === m.sha256 &&
        (!['attribution','license'].includes(m.role) || source.rights.notices_sha256[m.path] === m.sha256)))
    throw Error('Manifest differs from the private film or its notices.');
}

function matchRow(library, pin, input, filmId) {
  const row = structuredClone(input);
  const {day, position, fourthDay, equipment, movementId} = row;
  const entry = library.lookup.days[day - 1];
  if (JSON.stringify(Object.keys(row).sort()) !== JSON.stringify(rowKeys) ||
      row.schema !== 'fms-fns-row/1' || row.program !== library.program ||
      row.movements_sha256 !== library.movements_sha256 || row.workouts_sha256 !== library.workouts_sha256 ||
      !Number.isSafeInteger(day) || day < 1 || !Number.isSafeInteger(position) || position < 0 ||
      !activeDay(entry, fourthDay) || typeof movementId !== 'string' ||
      entry.exercises[position] !== movementId || !library.setups.includes(equipment))
    throw Error('Expected an exact active workout row and original equipment.');
  const key = {day, slot:position+1, fourthDay, equipment, movementId};
  const pair = library.candidates.find(c => c.movementId === movementId && c.equipment === equipment);
  const [displayName, weightMode] = library.lookup.movements[movementId][equipment];
  const result = {schema:'fms-consumer-match/1', integrity:'PASS', cache_sha256:pin, row, displayName, weightMode,
    mapping:pair ? 'candidate' : 'unmapped', development_only:true, public_ready:false,
    review:structuredClone(library.review), technique_review:'pending'};
  if (filmId !== undefined) {
    const {film} = exactFilm(library, key, filmId);
    const selection = {schema:'fms-consumer-selection/1', program:row.program, day, slot:key.slot,
      fourth_day:fourthDay, library_sha256:library.library_sha256, binding:structuredClone(film.binding),
      film_id:filmId, development_only:true, public_ready:false};
    return {...result, decision:'TECHNICAL_PREVIEW', selection, film:structuredClone(film)};
  }
  if (!pair) return {...result, decision:'TEXT_ONLY', reason:'UNMAPPED'};
  const {status, blocker} = library.profiles[pair.variation_id];
  if (status !== 'TECHNICAL_PREVIEW') return {...result, decision:'TEXT_ONLY', reason:status, blocker};
  const choices = slotFilms(library, key).map(({film}) => ({film_id:film.film_id,
    parameters:film.request.parameters, presentation:film.presentation}));
  return choices.length ? {...result, decision:'CHOOSE_FILM', choices:structuredClone(choices)}
    : {...result, decision:'TEXT_ONLY', reason:'NO_FILM'};
}

// entries is an iterable of [POSIX path relative to cache root, Blob].
// Check every file before publishing any choice. No network, ZIP or URL access.
export async function openFilmCache(entries, pin, signal) {
  signal?.throwIfAborted();
  const files = new Map();
  for (const [path, file] of entries) {
    if (files.has(path) || files.size >= 1 + 100 * names.size || !(file instanceof Blob))
      throw Error('Invalid or duplicate cache member.');
    files.set(path, file);
  }
  const index = files.get('cache.json');
  if (!index || index.size > 2 * 1024 * 1024) throw Error('Invalid cache index size.');
  const bytes = await checkedBytes(index, index.size, pin, signal);
  const cache = decode(bytes);
  if (cache.schema !== 'fms-consumer-cache/1' || cache.program !== 'Forged' || !privateOnly(cache) ||
      !Array.isArray(cache.films) || !cache.films.length || files.size !== 1 + names.size * cache.films.length ||
      ![cache.library_sha256, cache.workouts_sha256, cache.movements_sha256].every(fingerprint))
    throw Error('Invalid private cache or file count.');
  let remaining = 32 * 1024 * 1024;
  const snapshots = new Map();
  for (const film of cache.films) {
    validateFilm(cache, film);
    if (snapshots.has(film.film_id) || film.files.length !== names.size) throw Error('Invalid film set.');
    const blobs = new Map();
    for (const member of film.files) {
      const {path, role, bytes, mime, sha256} = member;
      const name = path.slice(65);
      if (!path.startsWith(film.film_id + '/') || !names.has(name) || names.get(name) !== role ||
          blobs.has(name) || (role === 'manifest' && film.manifest_sha256 !== sha256) ||
          (role === 'video' && mime !== 'video/mp4') || (role === 'poster' && mime !== 'image/png') ||
          !Number.isSafeInteger(bytes) || bytes <= 0 || bytes > remaining)
        throw Error('Unexpected cache member or size.');
      remaining -= bytes;
      const data = await checkedBytes(files.get(path), bytes, sha256, signal);
      if (role === 'manifest') validateManifest(cache, film, decode(data));
      blobs.set(name, new Blob([data], {type:mime}));
    }
    snapshots.set(film.film_id, blobs);
  }
  signal?.throwIfAborted();
  const library = {...cache, plans:cache.films.map(film => ({film}))};
  const resolve = (row, filmId) => {
    signal?.throwIfAborted();
    return matchRow(library, pin, row, filmId);
  };
  return {resolve, openFilm(row, filmId) {
    if (!fingerprint(filmId)) throw Error('Select a complete film ID.');
    const match = resolve(row, filmId);
    return {match, files:new Map(snapshots.get(filmId))};
  }};
}
