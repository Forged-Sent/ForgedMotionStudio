const buildId = /^[0-9a-f]{64}$/;
const durations = [3, 4];
const states = ['queued', 'building', 'ready', 'failed'];
const api = '/api/squat-builds';
const startServer = 'From the repository root, run python studio/serve.py and open the local address it prints.';

export function timedDirectory(id, capture) {
  if (typeof id !== 'string' || !(capture ? /^[0-9a-f]{32}$/ : buildId).test(id)) {
    throw Error('Invalid timed build ID.');
  }
  return (capture ? '../work/' : '../outputs/') + 'squat-builds/' + id + '/';
}

export async function readBuild(id, requestedDuration) {
  const response = await fetch(timedDirectory(id, false) + 'build.json', {cache: 'no-store'});
  if (!response.ok) throw Error(`Build record unavailable (HTTP ${response.status}).`);
  const build = await response.json();
  if (build?.schema !== 'fms-squat-build/1' || build.variation !== 'air-squat' ||
      build.public_ready !== false || build.build_id !== id || !durations.includes(build.duration_s) ||
      (requestedDuration !== undefined && build.duration_s !== requestedDuration) ||
      typeof build.glb_sha256 !== 'string' || !buildId.test(build.glb_sha256)) {
    throw Error('The build record does not match the requested asset and duration.');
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
  if (!response.ok) throw Error(job.error || `Build request failed (HTTP ${response.status}).`);
  return job;
}

export function enableBuildControls(activeBuild, suspendArchive) {
  const section = document.querySelector('#rep-builder');
  const selector = document.querySelector('#build-duration');
  const start = document.querySelector('#build-start');
  const status = document.querySelector('#build-status');
  if (activeBuild) selector.value = String(activeBuild.duration_s);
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

  selector.onchange = () => {
    suspendReview();
    status.dataset.state = 'selected';
    status.textContent = `Build to preview the ${selector.value}-second rep.`;
  };
  async function follow(existingId) {
    let seconds = Number(selector.value);
    suspendReview();
    selector.disabled = start.disabled = true;
    status.dataset.state = 'requesting';
    status.textContent = existingId === null ? `Requesting the ${seconds}-second rep…` : 'Reconnecting to the local build…';
    try {
      let job;
      if (existingId === null) {
        job = await requestJob(api, {method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({variation: 'air-squat', duration_s: seconds})});
      } else {
        if (!buildId.test(existingId)) throw Error('Invalid pending build ID. Choose a duration and build again.');
        job = await requestJob(api + '/' + existingId);
        seconds = job.duration_s;
        if (!durations.includes(seconds)) throw Error('Unrecognized pending build duration.');
        selector.value = String(seconds);
      }
      const id = existingId ?? job.id;
      if (typeof id !== 'string' || !buildId.test(id)) throw Error('Invalid local build ID.');
      const address = new URL(assetAddress);
      address.searchParams.set('pending', id);
      history.replaceState(null, '', address);
      for (;;) {
        if (job.id !== id || job.duration_s !== seconds || !states.includes(job.state)) {
          throw Error('The local builder returned a different build or duration.');
        }
        if (job.state === 'failed') throw Error(job.error || job.stage || 'The local build failed.');
        status.dataset.state = job.state;
        if (job.state === 'ready') break;
        status.textContent = `${seconds}-second rep · ${job.stage || job.state}`;
        await new Promise(resolve => setTimeout(resolve, 1000));
        job = await requestJob(api + '/' + id);
      }
      status.textContent = 'Opening the verified build…';
      const ready = await readBuild(id, seconds);
      if (job.glb_sha256 !== ready.glb_sha256) throw Error('The completed job identifies a different GLB.');
      history.replaceState(null, '', assetAddress);
      location.assign('?fixture=bodyweight-timed&build=' + id);
    } catch (error) {
      history.replaceState(null, '', assetAddress);
      status.dataset.state = 'failed';
      status.textContent = 'Build unavailable. ' + error.message;
      selector.disabled = start.disabled = false;
    }
  }
  start.onclick = () => follow(null);
  if (pending !== null) queueMicrotask(() => follow(pending));
}
