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

export async function checkPlayback(page, view, seek, press, result) {
  await seek(0);
  await page.evaluate(() => {
    const movie = document.querySelector('video');
    window.played = [];
    window.videoCounts = () => {
      const {totalVideoFrames, droppedVideoFrames} = movie.getVideoPlaybackQuality();
      return {totalVideoFrames, droppedVideoFrames};
    };
    window.beforePlay = videoCounts();
    window.submissions = [];
    const record = (now, frame) => {
      played.push(frame.mediaTime);
      submissions.push([now, frame.presentedFrames]);
      if (!movie.ended) movie.requestVideoFrameCallback(record);
    };
    movie.requestVideoFrameCallback(record);
  });
  await press('#play');
  await page.waitForFunction(() => document.querySelector('video').ended, null, {timeout:12000});
  result.played = await page.evaluate(() => played);
  result.playback = await page.evaluate(() => ({before:beforePlay, after:videoCounts(), submissions}));
  // Frame zero is already presented by seek(0). A decoder may submit it once
  // more on play. After that, every frame through the endpoint must arrive.
  const first = result.played[0] === 0 ? 0 : 1;
  assert.equal(result.played.length, view.frames - first, 'Incomplete continuous playback');
  for (const [i, time] of result.played.entries())
    assert.ok(Math.abs(time - (i + first)/view.fps) < 1e-5, 'Unexpected continuous frame timestamp');
}
