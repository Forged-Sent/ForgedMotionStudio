import {sha256} from './review/packet.js';

// Only the normalized, bounded input records participate in this comparison.
// Never resolve paths supplied by the ZIP or let it select a builder.
export function sourceChecksFor(result, row) {
  const paths = row.parameters.arm_path?.choices ?? [null];
  if (row.action !== 'generate' || result.schema !== 'fms-exercise-sources/1' ||
      result.variation_id !== row.variation_id || result.capability_sha256 !== row.capability_sha256 ||
      !Array.isArray(result.checks) || result.checks.length !== paths.length || !paths.every(path => {
        const check = result.checks.find(item => item.arm_path === path);
        if (!check || Object.keys(check).length !== 4) return false;
        if (check.state === 'checked')
          return Number.isSafeInteger(check.input_count) && check.input_count > 0 &&
            typeof check.inputs_sha256 === 'string' && /^[a-f0-9]{64}$/.test(check.inputs_sha256);
        return (check.state === 'unavailable' || (path && check.state === 'prepare')) &&
          check.input_count === 0 && check.inputs_sha256 === null;
      })) throw Error('Unsupported source check');
  return result.checks;
}

// Read the SHA-checked provenance member. A timed squat adds two derived
// files to the builder's input map. Carry stores its ordered inputs verbatim.
export async function recordedInputs(review, source) {
  let records;
  const path = review.parameters.arm_path ?? null;
  if (review.variation_id === 'air-squat' && ['low-arm','counterbalance'].includes(path)) {
    if (!source.input_sha256 || Array.isArray(source.input_sha256)) return null;
    records = {...source.input_sha256};
    const motion = path === 'low-arm' ? 'squat-contact.json' : 'squat-counterbalance.json';
    if (records['recipe.json'] !== review.members.recipe.sha256 || !Object.hasOwn(records,motion)) return null;
    delete records['recipe.json'];
    delete records[motion];
  } else if (review.variation_id === 'farmers-carry-two-dumbbells' && Array.isArray(source.inputs)) {
    records = source.inputs;
  } else return null;
  const count = Object.keys(records).length;
  if (!count) return null;
  // Same sorted, compact JSON as the read-only endpoint. These fingerprints
  // contain only ASCII paths and digests. Preserve the carry array order.
  const json = JSON.stringify(records, (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]])) : value);
  return {arm_path:path, input_count:count, inputs_sha256:await sha256(new TextEncoder().encode(json))};
}

export function inputsMatch(local, recorded) {
  return local?.state === 'checked' && !!recorded && local.arm_path === recorded.arm_path &&
    local.input_count === recorded.input_count && local.inputs_sha256 === recorded.inputs_sha256;
}
