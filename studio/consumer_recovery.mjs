// Offline fault injection for consumer_smoke. Install only after the unmodified
// playback run. No hook can supply a successful read, digest or decoded frame.
import assert from 'node:assert/strict';
import {join} from 'node:path';

export async function checkCleared(page, state) {
  assert.ok(await page.evaluate(expected => {
    const el = id => document.getElementById(id);
    const movie = document.querySelector('video');
    return el('status').dataset.state === expected && movie.paused &&
      !movie.hasAttribute('src') && !movie.hasAttribute('poster') &&
      !el('poster').hasAttribute('src') && el('midpoint').hidden &&
      el('screen').hidden && !el('empty').hidden && el('close').hidden &&
      !el('checks').textContent && !el('frame').textContent &&
      el('timing').hidden && !el('continuous').textContent && !el('scan').textContent &&
      !document.querySelector('figcaption').inert &&
      !el('scrub').hasAttribute('aria-valuetext') && el('scrub').value === '0' &&
      !el('zip').value && !el('zip').disabled && live.ObjectURL === 0;
  }, state), 'Stale media, controls or checks after ' + state);
}

export function interruptions() {
  const probe = window.probe = {reads:0, aborted:0, hashes:0};
  const hold = stage => {
    if (probe.next !== stage) return;
    probe.next = null;
    probe.waiting = stage;
    return new Promise(resolve => { probe.release = resolve; });
  };
  const read = FileReader.prototype.readAsArrayBuffer;
  FileReader.prototype.readAsArrayBuffer = function(file) {
    probe.reads++;
    this.addEventListener('abort', () => probe.aborted++, {once:true});
    read.call(this,file);
    if (probe.next === 'read') {
      probe.next = null;
      document.getElementById('close').click();
    }
  };
  const digest = crypto.subtle.digest.bind(crypto.subtle);
  crypto.subtle.digest = async (...args) => {
    const number = ++probe.hashes;
    const actual = await digest(...args);
    if (number === probe.atHash) await hold('digest');
    return actual;
  };
  const decode = HTMLImageElement.prototype.decode;
  HTMLImageElement.prototype.decode = async function() {
    await decode.call(this);
    await hold('poster');
  };
  // Suppress exactly one real loadeddata notification to keep load pending.
  document.addEventListener('loadeddata', event => {
    if (probe.next !== 'video') return;
    event.stopImmediatePropagation();
    probe.next = null;
    probe.waiting = 'video';
  }, true);
  // Only damage observations in an explicitly armed, paused scan. Do not
  // alter any encoded data, or provide a timestamp for an unobserved frame.
  document.addEventListener('seeked', event => {
    if (probe.next === 'restore-seeked') {
      probe.next = null;
      event.stopImmediatePropagation();
      probe.waiting = 'restore-seeked';
      return;
    }
    if (probe.next !== 'seeked' || document.getElementById('scan').dataset.state !== 'running') return;
    probe.next = null;
    event.stopImmediatePropagation();
  }, true);
  const request = HTMLVideoElement.prototype.requestVideoFrameCallback;
  HTMLVideoElement.prototype.requestVideoFrameCallback = function(callback) {
    return request.call(this, (time, frame) => {
      if (probe.next === 'restore-time' ||
          (probe.next === 'timestamp' && document.getElementById('scan').dataset.state === 'running'))
        return callback(time, {...frame, mediaTime:frame.mediaTime + .000020});
      callback(time, frame);
    });
  };
  const create = URL.createObjectURL.bind(URL);
  URL.createObjectURL = blob => {
    if (probe.next === blob.type) {
      probe.next = null;
      return create(new Blob(['invalid'],{type:blob.type}));
    }
    return create(blob);
  };
}

export async function checkRecovery({page, zipPath, press, view, presented, pixels, result, out}) {
  await page.reload();
  await page.evaluate(interruptions);
  const log = result.recovery;
  const input = page.locator('#zip');
  const choose = () => input.setInputFiles(zipPath);
  const arm = next => page.evaluate(next => {
    probe.next = next;
    probe.atHash = probe.hashes + 3; // Whole ZIP, manifest, first payload.
  }, next);
  const settled = async state => {
    await page.locator('#status[data-state="' + state + '"]').waitFor({timeout:25000});
    if (state !== 'verified') return checkCleared(page,state);
    await presented(0);
    assert.equal(await pixels(),result.rgba[0]);
    assert.equal(await page.evaluate(() => live.ObjectURL),2);
  };
  await page.screenshot({path:join(out,'choose-' + result.width + '.png')});
  await arm('read');
  await choose();
  await settled('idle');
  log.aborted_reads = await page.evaluate(() => probe.aborted);
  assert.equal(log.aborted_reads,1);
  assert.equal(await page.evaluate(() => probe.hashes),0);

  log.races = [];
  for (const stage of ['digest','poster','video']) {
    for (const action of ['cancel','replace','reject','pagehide']) {
      await arm(stage);
      await choose();
      await page.waitForFunction(name => probe.waiting === name,stage,{timeout:5000});
      const pending = await page.evaluate(() => ({
        urls:live.ObjectURL, checking:document.getElementById('status').dataset.state,
        cancel:document.getElementById('close').innerText,
        hidden:document.getElementById('screen').hidden && document.getElementById('midpoint').hidden
      }));
      assert.deepEqual(pending,{urls:{digest:0,poster:1,video:2}[stage],checking:'checking',cancel:'Cancel',hidden:true});
      if (action === 'cancel') await press('#close');
      if (action === 'replace') await choose();
      if (action === 'reject')
        await input.setInputFiles({name:'wrong.zip',mimeType:'application/zip',buffer:Buffer.from('wrong')});
      if (action === 'pagehide') await page.evaluate(() => window.dispatchEvent(new Event('pagehide')));
      const expected = action === 'replace' ? 'verified' : action === 'reject' ? 'error' : 'idle';
      await settled(expected);
      const late = await page.evaluate(async () => {
        const before = probe.hashes, source = document.querySelector('video').currentSrc;
        probe.release?.();
        probe.waiting = probe.release = null;
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        return {extra_hashes:probe.hashes-before, changed_source:source !== document.querySelector('video').currentSrc};
      });
      assert.deepEqual(late,{extra_hashes:0,changed_source:false});
      await settled(expected);
      log.races.push({stage,action,expected,...pending,...late});
    }
  }
  log.decoder_failures = [];
  for (const type of ['image/png','video/mp4']) {
    await arm(type);
    await choose();
    await settled('error');
    log.decoder_failures.push({type,reason:await page.locator('#status').innerText()});
    await choose();
    await settled('verified');
  }

  log.frame_checks = [];
  for (const fault of ['timestamp','seeked','stop','close']) {
    await arm(fault);
    await press('#checkFrames');
    if (fault === 'close') {
      await press('#close');
      await settled('idle');
      await choose();
      await settled('verified');
      log.frame_checks.push({fault, reopened:true});
      continue;
    }
    if (fault === 'stop') await press('#checkFrames');
    const state = fault === 'stop' ? 'partial' : 'incomplete';
    await page.locator('#scan[data-state="' + state + '"]').waitFor({timeout:5000});
    assert.ok(await page.locator('#midpoint').isEnabled());
    log.frame_checks.push({fault, state, message:await page.locator('#scan').innerText()});
    await arm(null);
  }

  log.seek_bursts = [];
  for (const last of [view.frames-1,0,view.poster_frame,2]) {
    await press('#play');
    await page.waitForFunction(() => !document.querySelector('video').paused);
    const indices = [1,view.frames-1,view.poster_frame,0,view.frames-2,5,last];
    const pending = await page.locator('#scrub').evaluate((slider, values) => {
      for (const n of values) {
        slider.value = n;
        slider.dispatchEvent(new Event('input'));
      }
      return document.getElementById('frame').textContent;
    },indices);
    assert.equal(pending,'Seeking…');
    const pts = await presented(last);
    assert.equal(await pixels(),result.rgba[last]);
    log.seek_bursts.push({indices,pending,pts});
  }
  await press('#play');
  await page.waitForFunction(() => document.querySelector('video').currentTime > .25);
  // Deliberately simulate a hidden document. Headless tabs may all be visible.
  const time = await page.evaluate(() => {
    Object.defineProperty(document,'hidden',{value:true,configurable:true});
    document.dispatchEvent(new Event('visibilitychange'));
    const movie = document.querySelector('video');
    if (!movie.paused) throw Error('Playback continued while hidden');
    delete document.hidden;
    document.dispatchEvent(new Event('visibilitychange'));
    return movie.currentTime;
  });
  await page.waitForFunction(() => document.querySelector('video').paused && document.getElementById('play').textContent === 'Play');
  const index = Number(await page.locator('#scrub').inputValue());
  const pts = await presented(index);
  assert.equal(await pixels(),result.rgba[index]);
  assert.equal(await page.locator('video').evaluate(v => v.currentTime),time);
  log.simulated_visibility = {time,index,pts};
  await press('#play');
  await page.waitForFunction(t => document.querySelector('video').currentTime > t+.1,time);
  await press('#close');
  await settled('idle');
  await choose();
  await settled('verified');
  await page.evaluate(() => window.dispatchEvent(new Event('pagehide')));
  await settled('idle');
  log.urls = await page.evaluate(() => ({
    created:resourceTotals.created.ObjectURL, released:resourceTotals.released.ObjectURL, retained:live.ObjectURL
  }));
  assert.ok(log.urls.created > 0 && log.urls.created === log.urls.released && !log.urls.retained);
}
