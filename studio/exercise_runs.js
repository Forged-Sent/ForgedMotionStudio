// A tab remembers run references, never URLs, files or approval. Opening one
// still requires the live worker response and both camera fingerprints.
export function supportedSettings(values, row) {
  return values && typeof values === 'object' && !Array.isArray(values) &&
    Object.keys(values).length === Object.keys(row.parameters).length &&
    Object.entries(row.parameters).every(([name, spec]) =>
      Object.hasOwn(values,name) && spec.choices.includes(values[name]));
}

const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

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
