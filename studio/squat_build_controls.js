const buildId = /^[0-9a-f]{64}$/;
const durations = [3, 4];
// The original 91-key Low Arm contact study retains its one-frame lead-in.
export const contactStudy = Object.freeze({
  glb_sha256: 'f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97',
  duration_s: Math.fround(91 / 30),
});
const paths = new Map([
  ['low-arm', contactStudy.glb_sha256],
  ['counterbalance', 'c7db900a67c026ce1574c9a6824d7282da7da3e77f3e9f616f8e1860cde4974c'],
]);
// Stable build_id(recipe_for(...)) values, including existing version-1 links.
const timedRecipes = new Map([
  ['27a8ee6df9a2bde451fdce2074e1bcefdc21368b553124d5de51c0509037b9c0', {duration_s: 3, arm_path: 'low-arm'}],
  ['10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961', {duration_s: 4, arm_path: 'low-arm'}],
  ['3d1fdf4389b96e063e293627a2dde1c9c910784c060e7d08ed165d24787bf6ee', {duration_s: 3, arm_path: 'counterbalance'}],
  ['c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675', {duration_s: 4, arm_path: 'counterbalance'}],
]);

export function timedRecipe(id) {
  const recipe = timedRecipes.get(id);
  if (!recipe) throw Error('Unknown timed build ID.');
  return recipe;
}
const states = ['queued', 'building', 'ready', 'failed'];
const buildingStages = ['parent', 'timing', 'geometry', 'native', 'render', 'encode', 'package'];
const api = '/api/squat-builds';
const startServer = 'From the repository root, run python studio/serve.py and open the local address it prints.';

export function timedDirectory(id, capture, exerciseRun = false) {
  if (typeof id !== 'string' || !(capture ? /^[0-9a-f]{32}$/ : buildId).test(id)) {
    throw Error('Invalid timed build ID.');
  }
  if (capture && exerciseRun) return '../outputs/squat-builds/runs/' + id + '/';
  return (capture ? '../work/' : '../outputs/') + 'squat-builds/' + id + '/';
}

export async function readBuild(id, requestedDuration, requestedPath) {
  const response = await fetch(timedDirectory(id, false) + 'build.json', {cache: 'no-store'});
  if (!response.ok) throw Error(`Build record unavailable (HTTP ${response.status}).`);
  const build = await response.json();
  const legacy = build?.schema === 'fms-squat-build/1';
  if (legacy && build.arm_path === undefined) build.arm_path = 'low-arm';
  if ((!legacy && (build?.schema !== 'fms-squat-build/2' || build.parent_glb_sha256 !== paths.get(build.arm_path))) ||
      (legacy && build.arm_path !== 'low-arm') || !paths.has(build.arm_path) || build.variation !== 'air-squat' ||
      build.public_ready !== false || build.build_id !== id || !durations.includes(build.duration_s) ||
      (requestedDuration !== undefined && build.duration_s !== requestedDuration) ||
      (requestedPath !== undefined && build.arm_path !== requestedPath) ||
      typeof build.glb_sha256 !== 'string' || !buildId.test(build.glb_sha256)) {
    throw Error('The build record does not match the selected arm path and duration.');
  }
  return build;
}

async function requestJob(path, options) {
  let response;
  try {
    response = await fetch(path, {cache: 'no-store', ...options});
  } catch {
    throw Error('Local builder unavailable. ' + startServer);
  }
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw Error('Local build service unavailable. ' + startServer);
  }
  const job = await response.json();
  if (!response.ok) {
    throw Object.assign(Error(job.error || `Build request failed (HTTP ${response.status}).`), {status: response.status});
  }
  return job;
}

export function enableBuildControls(activeBuild, suspendArchive) {
  const section = document.querySelector('#rep-builder');
  const selector = document.querySelector('#build-duration');
  const armPath = document.querySelector('#build-arm-path');
  const start = document.querySelector('#build-start');
  const status = document.querySelector('#build-status');
  if (activeBuild) {
    selector.value = String(activeBuild.duration_s);
    armPath.value = activeBuild.arm_path;
  }
  section.hidden = false;
  const assetAddress = new URL(location.href);
  const pending = assetAddress.searchParams.get('pending');
  assetAddress.searchParams.delete('pending');
  document.querySelector('#restore-review a').href = assetAddress.href;

  function suspendReview() {
    suspendArchive?.();
    document.querySelector('#asset-files').hidden = true;
    document.querySelector('#restore-review').hidden = !suspendArchive;
  }

  armPath.onchange = selector.onchange = () => {
    suspendReview();
    status.dataset.state = 'selected';
    status.textContent = `Build to preview the ${selector.value}-second ${armPath.value} rep.`;
  };
  async function follow(existingId) {
    let seconds = Number(selector.value);
    let variant = armPath.value;
    let id = existingId;
    suspendReview();
    selector.disabled = armPath.disabled = start.disabled = true;
    status.dataset.state = 'requesting';
    status.textContent = existingId === null ? `Requesting the ${seconds}-second rep…` : 'Reconnecting to the local build…';
    try {
      let job;
      if (existingId === null) {
        job = await requestJob(api, {method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({variation: 'air-squat', duration_s: seconds, arm_path: variant})});
      } else {
        if (!buildId.test(existingId)) throw Error('Invalid pending build ID. Choose a duration and build again.');
        // The recipe survives a local service restart even when the job no longer exists.
        const saved = timedRecipes.get(existingId);
        if (saved) {
          seconds = saved.duration_s;
          variant = saved.arm_path;
          selector.value = String(seconds);
          armPath.value = variant;
        }
        job = await requestJob(api + '/' + existingId);
        if (!saved) throw Error('Unrecognized pending build recipe.');
      }
      id = existingId ?? job.id;
      if (typeof id !== 'string' || !buildId.test(id)) throw Error('Invalid local build ID.');
      const address = new URL(assetAddress);
      address.searchParams.set('pending', id);
      history.replaceState(null, '', address);
      for (;;) {
        if (job.id !== id || job.duration_s !== seconds || job.arm_path !== variant || !states.includes(job.state) ||
            !(job.state === 'building' ? buildingStages.includes(job.stage_code) : job.stage_code === job.state)) {
          throw Error('The local builder returned an unrecognized build or progress stage.');
        }
        if (job.state === 'failed') throw Error(job.error || job.stage || 'The local build failed.');
        status.dataset.state = job.state;
        status.dataset.stage = job.stage_code;
        if (job.state === 'ready') break;
        status.textContent = `${seconds}-second ${variant} rep · ${job.stage || job.state}`;
        await new Promise(resolve => setTimeout(resolve, 1000));
        job = await requestJob(api + '/' + id);
      }
      status.textContent = 'Opening the verified build…';
      const ready = await readBuild(id, seconds, variant);
      if (job.glb_sha256 !== ready.glb_sha256) throw Error('The completed job identifies a different GLB.');
      history.replaceState(null, '', assetAddress);
      location.assign('?fixture=bodyweight-timed&build=' + id);
    } catch (error) {
      history.replaceState(null, '', assetAddress);
      status.dataset.state = 'failed';
      status.textContent = error.status === 404 && timedRecipes.has(id)
        ? `The local build request expired. Choose Build and preview to retry the ${seconds}-second ${armPath.selectedOptions[0].text} rep.`
        : 'Build unavailable. ' + error.message;
      selector.disabled = armPath.disabled = start.disabled = false;
    }
  }
  start.onclick = () => follow(null);
  if (pending !== null) queueMicrotask(() => follow(pending));
}
