// A tab remembers run references, never URLs, files or approval. Opening one
// still requires the live worker response and both camera fingerprints.
export function supportedSettings(values, row) {
  return values && typeof values === 'object' && !Array.isArray(values) &&
    Object.keys(values).length === Object.keys(row.parameters).length &&
    Object.entries(row.parameters).every(([name, spec]) =>
      Object.hasOwn(values,name) && spec.choices.includes(values[name]));
}

const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

export function sameSettings(actual, wanted) {
  return actual && typeof actual === 'object' && !Array.isArray(actual) &&
    Object.keys(actual).length === Object.keys(wanted).length &&
    Object.entries(wanted).every(([key,value]) => Object.hasOwn(actual,key) && actual[key] === value);
}

export function sameRequest(actual, expected) {
  return actual?.schema === expected.schema && Object.keys(actual).length === Object.keys(expected).length &&
    actual.variation_id === expected.variation_id && actual.capability_sha256 === expected.capability_sha256 &&
    sameSettings(actual.parameters, expected.parameters) && sameSettings(actual.equipment, expected.equipment);
}

// Called only after checking the actual ZIP, member and loose poster bytes.
// Keep small fingerprints across a rebuild, never blobs or a previous player.
export function buildSnapshot(request, {review, inputs, views}) {
  const files = {glb:review.members.glb.sha256};
  const archives = {};
  for (const view of views) {
    files[view.camera] = view.video.sha256;
    archives[view.camera] = view.archive_sha256;
  }
  const poster = review.poster ?? review.members.poster;
  if (poster) files.poster = poster.sha256;
  if (review.variation_id !== request.variation_id || review.capability_sha256 !== request.capability_sha256 ||
      !sameSettings(review.parameters, request.parameters) || review.public_ready !== false ||
      !digest(inputs?.inputs_sha256) || !Number.isSafeInteger(inputs.input_count) || inputs.input_count < 1 ||
      !views.length || Object.keys(archives).length !== views.length ||
      !views.every(v => ['side','front'].includes(v.camera)) ||
      ![...Object.values(files),...Object.values(archives)].every(digest))
    throw Error('Cannot identify the files for comparison.');
  return {request, run:review.run ?? null, status:review.status, inputs_sha256:inputs.inputs_sha256,
    input_count:inputs.input_count, archives, files};
}

export function compareBuilds(original, rebuilt) {
  if (!sameRequest(rebuilt.request,original.request) || rebuilt.inputs_sha256 !== original.inputs_sha256 ||
      rebuilt.input_count !== original.input_count || rebuilt.status !== original.status ||
      !/^[0-9a-f]{32}$/.test(rebuilt.run) || rebuilt.run === original.run ||
      !['glb','side','front','poster'].every(name => digest(rebuilt.files[name])))
    throw Error('The rebuild differs from the original request or build inputs.');
  // A standalone squat ZIP has only its selected recording and no poster.
  // Its absent files cannot count as matches. ZIPs include run-specific evidence.
  const compared = Object.keys(original.files);
  const different = compared.filter(name => original.files[name] !== rebuilt.files[name]);
  return {schema:'fms-exercise-comparison/1', original, rebuilt, compared, different, public_ready:false};
}

export function tabRuns(state, variations) {
  // Older tabs stored the last job under the variation ID.
  const entries = Array.isArray(state?.jobs) ? state.jobs :
    variations.map(row => state?.runs?.[row.variation_id]);
  const result = [];
  const seen = new Set(), slots = new Set();
  for (const entry of entries) {
    if (!entry || typeof entry.run !== 'string' || !/^[a-f0-9]{32}$/.test(entry.run) ||
        seen.has(entry.run) || Object.keys(entry).length !== 5) continue;
    const {run,parameters,capability,archive,alternate} = entry;
    const row = variations.find(v => v.capability_sha256 === capability);
    if (row?.action !== 'generate' || !supportedSettings(parameters,row)) continue;
    if (archive === null ? alternate !== null :
        !digest(archive) || !digest(alternate) || (row.camera_archives === 'shared') !== (archive === alternate))
      continue;
    // Keep a pending job separate from the previous delivery even for
    // identical settings. A failed retry cannot displace that delivery.
    const values = Object.keys(row.parameters).map(name => parameters[name]);
    const slot = JSON.stringify([capability,archive === null ? null : values]);
    if (slots.has(slot)) continue;
    slots.add(slot);
    seen.add(run);
    result.push({row, saved:{run,parameters,capability,archive,alternate}});
  }
  return result;
}
