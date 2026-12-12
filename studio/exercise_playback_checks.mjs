// Shared observations for fresh builds and portable reviews on a new server.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');

export async function snapshot(page, frame) {
  await page.locator('#scrub').evaluate((input, value) => {
    input.value = value;
    input.dispatchEvent(new Event('input', {bubbles:true}));
  }, frame);
  await page.waitForFunction(frame => {
    const video = document.querySelector('video');
    const state = window.exerciseReview.snapshot();
    const time = frame * state.parameters.duration_s / (Number(document.querySelector('#scrub').max)+1);
    return !video.seeking && video.readyState >= 2 && Math.abs(state.mediaTime-time) < .001 &&
      Math.abs(state.pose.time-time) < .00001 && Object.keys(state.pose.joints).length >= 163;
  }, frame);
  return page.evaluate(() => window.exerciseReview.snapshot());
}

export async function download(page, link, path) {
  const pending = page.waitForEvent('download');
  await page.locator('#' + link).click();
  const file = await pending;
  assert.equal(file.suggestedFilename(), await page.locator('#' + link).getAttribute('download'));
  await file.saveAs(path);
  return hash(await readFile(path));
}

export async function saveChecksum(page, path, sha) {
  const name = await page.locator('#archive').getAttribute('download');
  assert.equal(await page.locator('#checksum').getAttribute('download'),name + '.sha256');
  const digest = await download(page,'checksum',path);
  assert.equal(await readFile(path,'utf8'),sha + '  ' + name + '\n');
  return digest;
}

// Observe the compositor independently of the app's slider and media clock.
export function watchFrames() {
  document.addEventListener('loadedmetadata', event => {
    const movie = event.target;
    if (!(movie instanceof HTMLVideoElement)) return;
    window.lastPresented = null;
    const source = movie.currentSrc;
    function observe(_, {mediaTime}) {
      if (movie.currentSrc !== source) return;
      window.lastPresented = {source, mediaTime};
      movie.requestVideoFrameCallback(observe);
    }
    movie.requestVideoFrameCallback(observe);
  }, true);
}

export async function atFrame(page, camera, index, fps) {
  await page.waitForFunction(({camera,index,fps}) => {
    const movie = document.querySelector('video'), state = window.exerciseReview?.snapshot();
    return state?.camera === camera && !movie.seeking && movie.paused && movie.readyState >= 2 &&
      window.lastPresented?.source === movie.currentSrc && Math.abs(lastPresented.mediaTime - index/fps) < 1e-5 &&
      Math.abs(state.pose.time - lastPresented.mediaTime) < 1e-5 && Number(document.querySelector('#scrub').value) === index;
  }, {camera,index,fps});
  return page.evaluate(async () => {
    const movie = document.querySelector('video');
    const canvas = document.createElement('canvas');
    const w = canvas.width = movie.videoWidth, h = canvas.height = movie.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(movie, 0, 0);
    const pixels = new Uint8Array(await crypto.subtle.digest('SHA-256', ctx.getImageData(0,0,w,h).data));
    const {camera,archive,video,pose} = exerciseReview.snapshot();
    return {camera,archive,video, time:lastPresented.mediaTime, pose:pose.time, wrist:pose.joints['wrist.R'],
      rgba:Array.from(pixels, b => b.toString(16).padStart(2,'0')).join('')};
  });
}
