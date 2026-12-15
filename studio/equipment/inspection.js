import {sha256} from '../review/packet.js';

async function read(url) {
  const response = await fetch(url, {cache: 'no-store'});
  if (!response.ok) throw Error('Missing local equipment file: ' + url);
  return response.arrayBuffer();
}

async function verified(url, expected) {
  const bytes = await read(url);
  if (await sha256(bytes) !== expected) throw Error('Equipment fingerprint mismatch: ' + url);
  return bytes;
}

export async function openInspection(id, manifestHash) {
  if (![id, manifestHash].every(value => /^[0-9a-f]{64}$/.test(value)))
    throw Error('Open the prepared dumbbell from its evidence library entry.');
  const base = '../../outputs/equipment-inspection/dumbbell/' + id + '/';
  const decoder = new TextDecoder();
  const [manifestBytes, pinBytes] = await Promise.all([
    verified(base + 'manifest.json', manifestHash), read('../review/reviewed-files.json'),
  ]);
  const manifest = JSON.parse(decoder.decode(manifestBytes));
  const expected = JSON.parse(decoder.decode(pinBytes))['outputs/equipment-library/dumbbell.glb'];
  const item = manifest.equipment;
  const notice = 'licenses/PROJECT-MIT.txt';
  const source = 'pipeline/build_exercise.py';
  if (manifest.schema !== 'equipment-inspection/1' || manifest.id !== id || item.id !== 'dumbbell'
      || item.geometry !== 'dumbbell.glb' || item.sha256 !== expected || manifest.files[item.geometry] !== expected
      || item.license !== 'MIT' || item.provenance.licensePath !== notice || item.provenance.sourcePath !== source
      || manifest.files[notice] !== manifest.inputs.LICENSE || manifest.technical !== 'PASS'
      || manifest.public_ready !== false || manifest.human !== 'unapproved')
    throw Error('The receipt does not identify the reviewed standalone dumbbell.');
  const [model, license] = await Promise.all([
    verified(base + item.geometry, expected), verified(base + notice, manifest.inputs.LICENSE),
    verified('../../' + source, manifest.inputs[source]),
  ]);
  return {base, item, model, license, manifestBytes};
}
