import {sha256} from './review/packet.js';

// Only these local instructions can appear in the form. A source response
// never supplies a path to open, a command to run, or a new action.
const shared = {
  builder:['Studio build files', 'Check the Python dependencies and exact reviewed Studio source revision. If source fingerprints changed, use an isolated matching checkout or requalify the build; do not overwrite newer code or reissue historical hashes. A verified review ZIP remains independent.'],
  notices:['Source notices', 'Restore the project and component licenses from the same checkout. For a carry, include the Walk and Handhold notices.']
};
const squat = {
  'squat-motion':['Synthetic squat motion', 'Restore motions/synthetic/squat.json from the matching checkout. A recording or an exported model cannot replace the motion file.'],
  setup:['Squat export tools', 'The first build needs Blender and the MPFB add-on. Follow the Windows setup steps in studio/README.md on the computer running Studio.'],
  original:['Original squat model', 'Restore the complete original bodyweight proof from a verified backup. Studio preserves an incomplete existing folder.'],
  contact:['Planted squat study', 'Restore the complete bodyweight-contact study with its model, reports and notices. Both arm paths depend on it.'],
  counterbalance:['Counterbalance study', 'Restore the bodyweight-counterbalance study including the arm path and crossing reports.']
};
const carry = {
  walk:['Mesh2Motion Walk clip', 'Restore the original human-base-animations.glb and its CC0 notice from the matching checkout.'],
  athlete:['Carry athlete', 'Restore the prepared wrist-elbow-cycle002 athlete and its evidence from the reviewed installation.'],
  dumbbell:['Dumbbell model', 'Restore the reviewed equipment-library dumbbell and notices. An inspection preview cannot replace this input.'],
  grip:['Neutral grip studies', 'Restore both named-grip-cycle002-final and named-grip-thumb-cycle007-review with their receipts, inputs and left and right models.'],
  stride:['Planted stride', 'Restore the complete carry-cycle005-review folder with its recipe, recordings, model and support checks.']
};

export function recoveryFor(check) {
  const name = check?.problem;
  if (check?.state !== 'unavailable' || typeof name !== 'string') return null;
  if (Object.hasOwn(shared,name)) return shared[name];
  const groups = check.arm_path === null ? carry : squat;
  if (name === 'counterbalance' && check.arm_path !== name) return null;
  return Object.hasOwn(groups,name) ? groups[name] : null;
}

export function toolRecovery(result) {
  const names = {blender:'Blender',node:'Node.js',three:'Three.js',ffmpeg:'FFmpeg',ffprobe:'ffprobe'};
  // Earlier sources/1 servers only checked files. No client-side lookup
  // grants generation or certifies the executables on those installations.
  if (!Object.hasOwn(result,'missing_tools')) return null;
  const missing = result.missing_tools;
  if (!Array.isArray(missing) || new Set(missing).size !== missing.length ||
      !missing.every(name => typeof name === 'string' && Object.hasOwn(names,name)))
    throw Error('Unsupported build tool check');
  if (!missing.length) return null;
  const steps = [];
  if (missing.some(name => ['node','blender','three'].includes(name)))
    steps.push('Follow the Windows setup steps in studio/README.md for the missing tools.');
  if (missing.some(name => ['ffmpeg','ffprobe'].includes(name)))
    steps.push('Make FFmpeg and ffprobe available on the Studio server’s PATH.');
  steps.push('Restart Studio if you changed PATH. A verified ZIP can still play here.');
  return ['Missing build tools · ' + missing.map(name => names[name]).join(', '),steps.join(' ')];
}

// Only the normalized, bounded input records participate in this comparison.
// Never resolve paths supplied by the ZIP or let it select a builder.
export function sourceChecksFor(result, row) {
  const paths = row.parameters.arm_path?.choices ?? [null];
  if (row.action !== 'generate' || result.schema !== 'fms-exercise-sources/1' ||
      result.variation_id !== row.variation_id || result.capability_sha256 !== row.capability_sha256 ||
      !Array.isArray(result.checks) || result.checks.length !== paths.length || !paths.every(path => {
        const check = result.checks.find(item => item.arm_path === path);
        if (!check || Object.keys(check).length !== (Object.hasOwn(check,'problem') ? 5 : 4)) return false;
        if (Object.hasOwn(check,'problem') && !recoveryFor(check)) return false;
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
