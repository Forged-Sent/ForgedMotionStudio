import {examples} from './catalog.js';
import {fingerprint, makePacket, sha256} from './packet.js';

const body = 'outputs/bodyweight/';
const goblet = 'outputs/equipment-library/';
const setups = {
  'squat-technical': {
    base: body, recipe: 'studio/squat.json',
    previews: {front: body + 'front.mp4', side: body + 'side.mp4'},
    records: [body + 'bundle.json', body + 'provenance.json', body + 'preview.json'],
    reference: {kind: 'related variation', id: 'air-squat',
      scope: 'Unloaded squat comparison. Arm positions differ across the research sources.'},
  },
  'goblet-squat-experimental': {
    base: goblet, recipe: goblet + 'variation.json',
    previews: {front: goblet + 'quick-front.mp4', side: goblet + 'quick-side.mp4'},
    records: [goblet + 'build-status.json', goblet + 'integration.json', goblet + 'quick-peek-check.json'],
    reference: {kind: 'grip only', id: 'vertical-dumbbell-shaft',
      scope: 'Shaft-hold research only. No corresponding catalogued research variation or matched grip photographs.'},
  },
};

export const reviewable = examples.filter(item => Object.hasOwn(setups, item.id));

export function setupRoute(id, camera, playbackRate) {
  return 'studio/review/setup.html?' + new URLSearchParams({item:id, camera, speed:String(playbackRate)});
}

function componentLicenses(setup) {
  const notice = file => setup.base + 'licenses/' + file;
  const rows = [
    ['Synthetic motion and OpenGym3D code', 'MIT', 'OPENGYM-MIT.txt'],
    ['MakeHuman / MPFB 2.0.16 core character', 'CC0-1.0', 'MPFB-ASSETS-CC0.md'],
    ['MPFB build add-on', 'GPL-3.0-or-later', 'MPFB-CODE-GPL3.md'],
    ['Three.js viewer', 'MIT', 'THREE-LICENSE.txt'],
  ];
  if (setup.base === goblet) rows.push(['Procedural dumbbell', 'MIT', 'PROJECT-MIT.txt']);
  return rows.map(([component, license, file]) => ({component, license, notice:notice(file)}));
}

// A pinned file can still be the wrong kind of record. Check the joins that
// establish which variation, source, model and camera this setup describes.
function checkIdentity(item, setup, camera, pins, records) {
  const recipe = records.get(setup.recipe);
  const clip = setup.previews[camera];
  const modelHash = pins[item.model];
  const verdict = records.get(item.report);
  const requireRecord = (valid, path) => {
    if (!valid) throw Error('Record does not confirm this proof · ' + path);
  };
  requireRecord(recipe.id === item.id, setup.recipe);
  if (setup.base === body) {
    requireRecord(verdict.movement_approved === false && verdict.appearance_approved === false, item.report);
    requireRecord(recipe.technical_preview === true && recipe.equipment === 'None'
      && 'motions/' + recipe.mocap === item.source, setup.recipe);
    const provenance = records.get(body + 'provenance.json');
    requireRecord(provenance.glb_sha256 === modelHash && provenance.input_sha256[item.source] === pins[item.source]
      && provenance.input_sha256[setup.recipe] === pins[setup.recipe] && provenance.public_ready === false,
    body + 'provenance.json');
    const capture = records.get(body + 'preview.json');
    requireRecord(capture.status === 'PASS' && capture.glb_sha256 === modelHash && capture.views.includes(camera), body + 'preview.json');
    const bundle = records.get(body + 'bundle.json');
    requireRecord(bundle.local_only === true && [clip,item.model].every(path =>
      bundle.files[path.slice(body.length)]?.sha256 === pins[path]), body + 'bundle.json');
  } else {
    requireRecord(verdict.human_approval === 'unapproved' && verdict.movement === 'unapproved synthetic fixture'
      && verdict.equipment_sha256 === pins[goblet + 'dumbbell.glb'], item.report);
    requireRecord(recipe.movementSource === item.source && recipe.equipment === item.equipment
      && goblet + recipe.demonstration === item.model && recipe.humanApproval === 'unapproved', setup.recipe);
    const catalog = records.get(goblet + 'catalog.json');
    const equipment = catalog.items.find(entry => entry.id === item.equipment);
    requireRecord(catalog.schema === 'equipment-catalog/1' && equipment?.compatibleVariations.includes(item.id)
      && equipment.license === 'MIT' && equipment.sha256 === pins[goblet + 'dumbbell.glb'], goblet + 'catalog.json');
    const build = records.get(goblet + 'build-status.json');
    requireRecord(build.motion_sha256 === pins[item.source] && build.glb_sha256 === modelHash
      && build.equipment_sha256 === equipment.sha256, goblet + 'build-status.json');
    const integration = records.get(goblet + 'integration.json');
    requireRecord(integration.status === 'PASS' && integration.glb_sha256 === modelHash
      && integration.human_approved === false && integration.movement_approved === false, goblet + 'integration.json');
    const peek = records.get(goblet + 'quick-peek-check.json');
    requireRecord(peek.status === 'PASS' && peek.file_sha256[clip] === pins[clip], goblet + 'quick-peek-check.json');
  }
}

export async function verifySetup(id, camera, playbackRate, pins, read) {
  const item = reviewable.find(example => example.id === id);
  if (!item) throw Error('Choose one of the two stored squat proofs.');
  const setup = setups[id];
  if (!Object.hasOwn(setup.previews, camera) || ![0.5, 1].includes(playbackRate)) {
    throw Error('Choose Front or Side and a listed playback speed.');
  }
  const clip = setup.previews[camera];
  const attribution = setup.base + 'ATTRIBUTION.md';
  const licenses = componentLicenses(setup);
  const jsonPaths = new Set([item.report, setup.recipe, ...setup.records]);
  if (item.equipment) jsonPaths.add(goblet + 'catalog.json');
  const extraPaths = new Set([clip, item.notes, item.reference, attribution, setup.base + 'licenses/MPFB-LICENSE.md',
    ...jsonPaths, ...licenses.map(row => row.notice)]);
  if (item.equipment) extraPaths.add(goblet + 'dumbbell.glb');
  const retained = new Map();
  async function readOnce(path) {
    const response = await read(path);
    if (path === clip || jsonPaths.has(path)) retained.set(path, response.clone());
    return response;
  }
  const evidence = await makePacket(item, pins, readOnce);
  for (const file of [evidence.source, ...evidence.outputs]) extraPaths.delete(file.path);
  const files = await Promise.all([...extraPaths].map(path => fingerprint(path, pins[path], readOnce)));
  const issues = [...evidence.affectedFiles, ...files.filter(file => file.state !== 'matched')];
  if (issues.length) throw Error(issues.map(file => file.path + ' · ' + file.state).join('\n'));
  const records = new Map();
  for (const path of jsonPaths) records.set(path, await retained.get(path).json());
  checkIdentity(item, setup, camera, pins, records);
  const manifest = {
    schema:'fms-review-setup/1', internalOnly:true, publicReady:false,
    identity:{family:'squat', proofId:id, recipe:setup.recipe, equipmentId:item.equipment,
      reference:{...setup.reference, path:item.reference}},
    presentation:{camera, playbackRate, previewPath:clip, previewSha256:pins[clip], loop:true},
    reopen:setupRoute(id, camera, playbackRate), licenses, attribution, evidence, files,
    additionalFingerprints:'studio/review/setup-files.json',
  };
  // Content revision covers the configuration and all evidence. Identical
  // downloads from this schema have the same revision regardless of save time.
  manifest.revision = await sha256(new TextEncoder().encode(JSON.stringify(manifest)));
  return {manifest, preview:await retained.get(clip).blob()};
}
