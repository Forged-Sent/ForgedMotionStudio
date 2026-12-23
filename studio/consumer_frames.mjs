// Shared independent compositor and RGBA observations for both offline readers.
import assert from 'node:assert/strict';

export function frameReader(page, view) {
  // Independent compositor timestamps, including the first and final frames.
  const presented = async index => {
    await page.waitForFunction(({index,fps}) => {
      const movie = document.querySelector('video');
      const scrub = document.getElementById('scrub'), label = document.getElementById('frame').textContent;
      return movie.paused && !movie.seeking && movie.readyState >= 2 &&
        window.lastPresented?.source === movie.currentSrc && Math.abs(lastPresented.mediaTime-index/fps) < 1e-5 &&
        Number(scrub.value) === index && scrub.getAttribute('aria-valuetext') === label &&
        label === 'Frame ' + (index+1) + ' of ' + (Number(scrub.max)+1) + ' · ' + (index/fps).toFixed(3) + ' s';
    }, {index, fps:view.fps}, {timeout:5000});
    return page.evaluate(() => lastPresented.mediaTime);
  };
  const seek = async (index, fraction = 0) => {
    await page.evaluate(({index,fraction,fps}) => {
      if (fraction) document.querySelector('video').currentTime = (index + fraction) / fps;
      else {
        const input = document.getElementById('scrub');
        input.value = index;
        input.dispatchEvent(new Event('input'));
      }
    }, {index, fraction, fps:view.fps});
    return presented(index);
  };
  const pixels = () => page.evaluate(async () => {
    const video = document.querySelector('video');
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video,0,0);
    const bytes = ctx.getImageData(0,0,canvas.width,canvas.height).data;
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
      n => n.toString(16).padStart(2,'0')).join('');
  });
  return {presented, seek, pixels};
}

export async function checkPlayback(page, view, seek, press, result, {replay=false} = {}) {
  if (replay) assert.ok(await page.locator('video').evaluate(v => v.ended));
  else await seek(0);
  await page.evaluate(() => {
    const movie = document.querySelector('video');
    window.played = [];
    window.videoCounts = () => {
      const {totalVideoFrames, droppedVideoFrames} = movie.getVideoPlaybackQuality();
      return {totalVideoFrames, droppedVideoFrames};
    };
    window.beforePlay = videoCounts();
    window.submissions = [];
    // Keep event ordering and the player's actual verdict if a playback
    // cannot reach the paused check. Callback counts alone can look complete.
    window.transportEvents = [];
    window.transportWatch = new AbortController();
    for (const type of ['seeking','seeked','play','playing','ratechange','pause','ended']) {
      movie.addEventListener(type, () => transportEvents.push({
        type, time:movie.currentTime, ended:movie.ended, paused:movie.paused,
        reported:document.getElementById('continuous').dataset.state
      }), {signal:transportWatch.signal});
    }
    const record = (now, frame) => {
      played.push(frame.mediaTime);
      submissions.push([now, frame.presentedFrames]);
      if (!movie.ended) window.playCallback = movie.requestVideoFrameCallback(record);
    };
    window.playCallback = movie.requestVideoFrameCallback(record);
  });
  await press('#play');
  await page.waitForFunction(() => document.querySelector('video').ended &&
    document.querySelector('#continuous').dataset.state !== 'running', null, {timeout:12000});
  result.played = await page.evaluate(() => {
    document.querySelector('video').cancelVideoFrameCallback(playCallback);
    transportWatch.abort();
    return played;
  });
  result.playback = await page.evaluate(() => ({before:beforePlay, after:videoCounts(), submissions,
    events:transportEvents, state:document.getElementById('continuous').dataset.state,
    message:document.getElementById('continuous').textContent}));
  // Frame zero is already presented by seek(0). A decoder may submit it once
  // more on play. After that, every frame through the endpoint must arrive.
  // Replay must also supply its own fresh, paused frame zero.
  if (replay) assert.equal(result.played[0], 0, 'Replay did not return to zero');
  const played = replay ? result.played.slice(1) : result.played;
  const first = played[0] === 0 ? 0 : 1;
  assert.equal(played.length, view.frames - first, 'Incomplete continuous playback');
  for (const [i, time] of played.entries())
    assert.ok(Math.abs(time - (i + first)/view.fps) < 1e-5, 'Unexpected continuous frame timestamp');
}

// Start from the end of the unmodified play, even when its callback gate
// failed. Collect a second independent sequence from the same video element.
export async function checkPausedFrames(page, view, press, result) {
  const continuous = page.locator('#continuous');
  await page.waitForFunction(() => ['exact','incomplete'].includes(
    document.querySelector('#continuous').dataset.state), null, {timeout:3000});
  result.continuous = await continuous.innerText();
  const seen = new Set([0,...result.played.map(t => Math.round(t * view.fps))]);
  assert.ok(result.continuous.includes(seen.size + '/' + view.frames), result.continuous);
  assert.equal(await continuous.getAttribute('data-state'), result.playFailure ? 'incomplete' : 'exact');
  await page.evaluate(() => {
    const movie = document.querySelector('video');
    window.seekObservations = [];
    function record(_, frame) {
      seekObservations.push([frame.mediaTime, movie.paused, frame.presentedFrames]);
      window.scanCallback = movie.requestVideoFrameCallback(record);
    }
    window.scanCallback = movie.requestVideoFrameCallback(record);
  });
  await press('#checkFrames');
  await page.waitForFunction(() => ['exact','incomplete'].includes(
    document.querySelector('#scan').dataset.state), null, {timeout:25000});
  result.scan = await page.evaluate(() => {
    document.querySelector('video').cancelVideoFrameCallback(scanCallback);
    return {text:document.querySelector('#scan').innerText, observations:seekObservations};
  });
  assert.equal(await page.locator('#scan').getAttribute('data-state'), 'exact', result.scan.text);
  assert.equal(result.scan.observations.length, view.frames);
  for (const [i,[time,paused,number]] of result.scan.observations.entries()) {
    assert.ok(paused && Math.abs(time - i/view.fps) < 1e-5, 'Unexpected paused timestamp at ' + i);
    if (i > 0) assert.ok(number > result.scan.observations[i-1][2], 'Reused video callback');
  }
  assert.equal(await continuous.innerText(), result.continuous, 'Paused check overwrote playback result');
  assert.ok(await page.locator('#play').isEnabled() && await page.locator('#midpoint').isEnabled());
}
