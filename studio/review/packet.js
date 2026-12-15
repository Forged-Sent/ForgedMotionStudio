import {outputPaths} from './catalog.js';

export const fingerprintManifest = 'studio/review/reviewed-files.json';

export async function sha256(bytes) {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('');
}

export async function fingerprint(path, expected, read) {
  const result = {path, expectedSha256: expected ?? null, sha256: null, state: 'unavailable'};
  try {
    const response = await read(path);
    if (!response.ok) return result;
    result.sha256 = await sha256(await response.arrayBuffer());
    result.state = expected == null ? 'unverified' : result.sha256 === expected ? 'matched' : 'changed';
  } catch { /* An unreadable file cannot support the recorded result. */ }
  return result;
}

export async function makePacket(item, pins, read) {
  const expected = pins ?? {};
  const paths = [item.source, ...outputPaths(item)];
  const [source, ...outputs] = await Promise.all(paths.map(path => path === item.report
    ? checkReport(item, expected, read) : fingerprint(path, expected[path], read)));
  const affectedFiles = [source, ...outputs]
    .filter(file => file.state !== 'matched')
    .map(({path, state}) => ({path, state}));
  if (!pins) affectedFiles.unshift({path: fingerprintManifest, state: 'unavailable'});
  const matched = affectedFiles.length === 0;
  return {
    schema: 'fms-local-review/1', internalOnly: true, publicReady: false,
    title: item.name, variationId: item.kind === 'Exercise' ? item.id : null,
    equipmentId: item.equipment, gripId: item.grip ?? null,
    sourceKind: item.kind === 'Exercise' ? 'Synthetic exercise motion' : 'Procedural equipment generator',
    source, outputs, reportPath: item.report, modelPath: item.model,
    reviewPage: 'studio/review/?item=' + encodeURIComponent(item.id),
    fingerprintManifest,
    rightsStatus: 'Unreviewed for public use',
    affectedFiles,
    recovery: matched ? null : 'Restore the reviewed files at the listed paths and save again. A regenerated proof with different bytes needs a new technical review.',
    statuses: {
      technical: matched ? 'PASS (recorded technical checks)' : 'NOT VERIFIED',
      visual: matched ? item.visual : 'Not verified', movement: item.movement, human: 'Unapproved',
    },
    scope: 'File comparison with the recorded internal proof. Validation was not rerun.',
    reviewGap: item.gap, technicalNotes: item.notes, referenceNotes: item.reference,
  };
}

export async function checkReport(item, pins, read) {
  let response;
  const file = await fingerprint(item.report, pins[item.report], async path => {
    response = await read(path);
    return response.clone();
  });
  if (file.state !== 'matched') return file;
  try {
    const record = await response.json();
    const modelHash = pins[item.model];
    const passed = item.kind === 'Equipment'
      ? record.status === 'PASS' && record.items.some(row => row.id === item.id && row.sha256 === modelHash)
      : record.technical_pass === true && record.glb_sha256 === modelHash && record.public_ready === false;
    if (!modelHash || !passed) file.state = 'unverified_record';
  } catch { file.state = 'unverified_record'; }
  return file;
}
