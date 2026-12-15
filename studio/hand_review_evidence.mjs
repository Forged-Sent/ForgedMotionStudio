// Read each file once per selection so rendering and evidence share the same bytes.
const digestPattern = /^[a-f0-9]{64}$/;
const evidencePath = /^(?:[a-z0-9_-]+\/)*[a-z0-9_-]+(?:\.[a-z0-9_-]+)*\.(?:json|glb|f32|md|txt)$/i;
const heldReceipts = {'held-readback.json': 'geometry.json', 'collar-readback.json': 'collar.json'};
const parityReports = {'blender-parity.json': 'equipment_center_m', 'capture/browser.json': 'equipment_matrix_error'};
const parityLimit = 1e-5;
const gripProfile = 'fms-named-grip-study/1';
const gripFiles = ['solver-input.json', 'solver-output.json', 'rig-calibration.json', 'poses.json', 'ATTRIBUTION.md',
  ...['HANDHOLD-MIT.txt', 'PROJECT-MIT.txt', 'MPFB-LICENSE.md', 'MPFB-ASSETS-CC0.md', 'MPFB-CODE-GPL3.md',
    'OPENGYM-MIT.txt', 'THREE-LICENSE.txt'].map(file => `licenses/${file}`)];
const gripSources = ['outputs/realistic-athlete/wrist-cycle001/open-neutral.glb', 'outputs/equipment-library/dumbbell.glb'];
const record = value => !!value && typeof value === 'object' && !Array.isArray(value);
const digest = async bytes => [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))]
  .map(byte => byte.toString(16).padStart(2, '0')).join('');

export function evidenceReader(base) {
  const files = new Map();
  async function fetchFile(file) {
    const response = await fetch(base + file, {cache: 'no-store'}).catch(() => null);
    if (!response?.ok) throw Error(`${response?.status === 404 ? 'missing' : 'unavailable'} ${file}`);
    const bytes = await response.arrayBuffer();
    return {bytes, hash: await digest(bytes)};
  }
  async function read(file, expected) {
    if (typeof file !== 'string' || !evidencePath.test(file)) throw Error('invalid evidence path');
    if (!files.has(file)) files.set(file, fetchFile(file));
    const result = await files.get(file);
    if (expected !== undefined && result.hash !== expected) throw Error(`changed ${file}`);
    return result;
  }
  async function json(file, expected) {
    const {bytes, hash} = await read(file, expected);
    let value;
    try { value = JSON.parse(new TextDecoder().decode(bytes)); }
    catch { throw Error(`invalid ${file}`); }
    if (!record(value)) throw Error(`invalid ${file}`);
    return {hash, value};
  }
  return {read, json};
}

async function reportList(reader, hashes) {
  if (!record(hashes) || !Object.keys(hashes).length) throw Error('invalid evidence list');
  const reports = await Promise.all(Object.entries(hashes).map(async ([file, hash]) => {
    if (!file.endsWith('.json') || typeof hash !== 'string' || !digestPattern.test(hash)) {
      throw Error(`invalid evidence entry ${file}`);
    }
    return [file, (await reader.json(file, hash)).value];
  }));
  return Object.fromEntries(reports);
}

function caseMatches(rows, cases, matches) {
  return Array.isArray(rows) && rows.length === cases.length && cases.every(item => {
    const matching = rows.filter(row => row?.id === item.id);
    return matching.length === 1 && matching[0].glb_sha256 === item.sha256 && matches(matching[0], item);
  });
}

async function verifyParity(reader, reports, cases, manifestHash) {
  const samplesFile = 'parity-samples.json';
  const expectedHash = reports['blender-parity.json']?.samples_sha256;
  if (typeof expectedHash !== 'string' || !digestPattern.test(expectedHash)) throw Error('mismatched blender-parity.json');
  for (const file of Object.keys(parityReports)) {
    const report = reports[file];
    if (report?.status !== 'PASS' || report.tolerance_m !== parityLimit || report.manifest_sha256 !== manifestHash ||
        report.samples_sha256 !== expectedHash || !caseMatches(report.cases, cases, row => row.passed === true)) {
      throw Error(`missing, mismatched or failing ${file}`);
    }
  }
  const {value} = await reader.json(samplesFile, expectedHash);
  if (value.manifest_sha256 !== manifestHash || !caseMatches(value.cases, cases, (row, item) =>
    row.glb === item.glb && Array.isArray(row.samples) && row.samples.length > 0)) {
    throw Error(`mismatched ${samplesFile}`);
  }
  const times = new Map(value.cases.map(row => [row.id, row.samples.map(sample => sample?.time)]));
  for (const [file, metric] of Object.entries(parityReports)) {
    const errors = ['surface_m', 'joint_m', 'equipment_m', metric];
    const valid = reports[file].cases.every(row => {
      const expected = times.get(row.id);
      return Array.isArray(row.samples) && row.samples.length === expected.length &&
        row.samples.every((sample, i) => sample?.passed === true && Number.isFinite(sample.time) &&
          sample.time === expected[i] && errors.every(key =>
            Number.isFinite(sample[key]) && sample[key] >= 0 && sample[key] < parityLimit));
    });
    if (!valid) throw Error(`failing samples in ${file}`);
  }
  await Promise.all(value.cases.flatMap(row => row.samples.flatMap(sample =>
    [[sample?.surface, sample?.sha256], [sample?.equipment_surface, sample?.equipment_sha256]]
      .map(([file, hash]) => {
        if (typeof hash !== 'string' || !digestPattern.test(hash)) throw Error(`invalid ${samplesFile}`);
        return reader.read(file, hash);
      }))));
}

async function verifyAssetReports(reader, reports, assets) {
  await Promise.all(Object.entries(assets).map(([file, hash]) => {
    const name = `${file}.gltf.json`;
    const report = reports[name];
    if (typeof hash !== 'string' || !digestPattern.test(hash) || report?.glb_sha256 !== hash ||
        report.issues?.numErrors !== 0) throw Error(`mismatched ${name}`);
    return reader.read(file, hash);
  }));
}

async function verifyReports(reader, validation, cases, manifestHash) {
  const hashes = validation.evidence;
  const held = cases.find(item => item.id === 'control' && item.glb === 'held.glb');
  // Historical hand studies embed the measurements in validation.json. The later
  // held/bind and held/moving studies require separately stored parity evidence.
  if (hashes === undefined && !held) return;
  if (hashes === undefined) throw Error('missing held evidence list in validation.json');
  const reports = await reportList(reader, hashes);
  const assets = Object.fromEntries(cases.map(item => [item.glb, item.sha256]));
  const summaryFiles = Object.keys(heldReceipts).filter(file => Object.hasOwn(reports, file));
  if (summaryFiles.length || (held && Object.hasOwn(assets, 'bind.glb'))) {
    if (!held || summaryFiles.length !== 1) throw Error('missing or ambiguous held readback receipt');
    const [file] = summaryFiles;
    const summary = reports[file];
    const geometry = heldReceipts[file];
    const matchingHold = file === 'held-readback.json' ? summary.held_sha256 === held.sha256 :
      record(summary.assets) && Object.entries(assets).every(([name, hash]) => summary.assets[name] === hash);
    const heldPass = validation.cases.find(row => row.id === held.id)?.technical_pass;
    if (!matchingHold || !['PASS', 'PARTIAL'].includes(summary.status) || heldPass !== (summary.status === 'PASS') ||
        typeof summary.geometry_sha256 !== 'string' || !digestPattern.test(summary.geometry_sha256)) {
      throw Error(`mismatched ${file}`);
    }
    const [geometryReport, consumers] = await Promise.all([
      reader.json(geometry, summary.geometry_sha256), reportList(reader, summary.consumers),
    ]);
    const measured = geometryReport.value;
    if (!record(measured.assets) || Object.entries(assets).some(([name, hash]) => measured.assets[name] !== hash)) {
      throw Error(`mismatched ${geometry}`);
    }
    const geometryPassed = measured.geometry_pass === true;
    if (file === 'held-readback.json') {
      const bindPassed = ['bind_error_m', 'bind_vs_original_m', 'bind_vs_position_m'].every(key =>
        Number.isFinite(measured[key]) && measured[key] >= 0 && measured[key] < parityLimit);
      const bindDecision = validation.cases.find(row => row.id === 'bind')?.technical_pass;
      if (bindDecision !== bindPassed || heldPass !== (geometryPassed && bindPassed && summary.shell?.passed === true)) {
        throw Error(`mismatched measured verdict in ${geometry}`);
      }
    } else if (!geometryPassed || summary.status !== 'PASS' ||
        validation.cases.find(row => row.id === 'bind')?.technical_pass !== true) {
      throw Error(`failing ${geometry}`);
    }
    // The geometry report binds the held, neutral and original bind assets.
    assets['source-bind.glb'] = measured.assets['source-bind.glb'] ??
      consumers['source-bind.glb.gltf.json']?.glb_sha256;
    await Promise.all([verifyParity(reader, consumers, cases, manifestHash),
      verifyAssetReports(reader, consumers, assets)]);
  } else if (held || Object.keys(parityReports).some(file => Object.hasOwn(reports, file))) {
    await Promise.all([verifyParity(reader, reports, cases, manifestHash), verifyAssetReports(reader, reports, assets)]);
  }
}

async function verifyGripReceipt(reader, manifest, manifestHash, validationHash) {
  const {value:receipt} = await reader.json('grip-review-receipt.json');
  if (receipt.schema !== gripProfile || receipt.manifest_sha256 !== manifestHash ||
      receipt.validation_sha256 !== validationHash || !record(manifest.grip_evidence) ||
      !Array.isArray(manifest.inputs)) {
    throw Error('stale named grip receipt');
  }
  const inputs = gripSources.map(file => {
    const rows = manifest.inputs.filter(row => row?.path === file);
    if (rows.length !== 1 || typeof rows[0].sha256 !== 'string' || !digestPattern.test(rows[0].sha256)) {
      throw Error(`missing source identity ${file}`);
    }
    return [file, rows[0].sha256];
  });
  const evidence = gripFiles.map(file => {
    const hash = manifest.grip_evidence[file];
    if (typeof hash !== 'string' || !digestPattern.test(hash)) throw Error(`missing grip identity ${file}`);
    return [file, hash];
  });
  const repo = evidenceReader('../');
  await Promise.all([...inputs.map(([file, hash]) => repo.read(file, hash)),
    ...evidence.map(([file, hash]) => reader.read(file, hash))]);
}

export async function loadHandReviews(reader, manifestHash, cases) {
  const [manifest, technical, visual] = await Promise.allSettled([
    reader.json('manifest.json', manifestHash), reader.json('validation.json'), reader.json('visual-review.json'),
  ]);
  const evidence = {manifest_sha256: manifestHash, validation_sha256: technical.value?.hash ?? null,
    visual_sha256: visual.value?.hash ?? null};
  let validation, visualReview;
  try {
    if (manifest.status === 'rejected') throw manifest.reason;
    if (technical.status === 'rejected') throw technical.reason;
    const {value} = technical.value;
    if (value.schema !== 'hand-capabilities-validation/1' || !Array.isArray(value.cases) ||
        !value.cases.every(row => record(row) && typeof row.id === 'string') ||
        new Set(value.cases.map(row => row.id)).size !== value.cases.length) throw Error('invalid validation.json');
    if (value.manifest_sha256 !== manifestHash) throw Error('stale validation.json');
    if (manifest.value.value.review_profile === gripProfile) {
      await verifyGripReceipt(reader, manifest.value.value, manifestHash, technical.value.hash);
    }
    await verifyReports(reader, value, cases, manifestHash);
    validation = value;
    evidence.validation = 'current';
  } catch (error) { evidence.validation = error.message; }
  if (visual.status === 'rejected') evidence.visual = visual.reason.message;
  else {
    const {value} = visual.value;
    if (value.schema !== 'hand-capabilities-visual-review/1' || !record(value.cases)) {
      evidence.visual = 'invalid visual-review.json';
    } else if (!validation) evidence.visual = evidence.validation;
    else if (value.manifest_sha256 !== manifestHash || value.validation_sha256 !== technical.value.hash) {
      evidence.visual = 'stale visual-review.json';
    } else {
      visualReview = value;
      evidence.visual = 'current';
    }
  }
  return {validation, visualReview, evidence};
}
