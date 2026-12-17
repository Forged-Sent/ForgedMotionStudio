// Manual offline evidence. Compare browser decoder samples before RGB conversion.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';

// A probe supplies the table, never its own authority. Bind the independently
// pinned table to this actual player movie before comparing any observations.
export function checkedTimeline(receipt, expected, film) {
  assert.match(expected, /^[0-9a-f]{64}$/);
  assert.equal(receipt.schema, 'fms-consumer-receipt/1');
  assert.equal(receipt.public_ready, false);
  assert.equal(receipt.development_only, true);
  assert.equal(receipt.integrity, 'PASS');
  assert.deepEqual(receipt.film, film);
  const {probe} = receipt;
  assert.equal(probe.decoded.registered, true);
  assert.equal(probe.decoded.sha256, expected);
  assert.equal(receipt.timeline_sha256, expected);
  const {frames, time_base, video_sha256} = probe.decoded.timeline;
  const {width, height, frames:count, fps} = film.presentation;
  const ticks = probe.ticks_per_frame;
  assert.ok(Number.isSafeInteger(ticks) && ticks > 0);
  assert.match(time_base, /^[1-9]\d*\/[1-9]\d*$/);
  const [num, den] = time_base.split('/').map(BigInt);
  assert.equal(num * BigInt(ticks) * BigInt(fps), den);
  assert.equal(probe.time_base, time_base);
  assert.equal(probe.frames, count);
  assert.equal(probe.fps, fps);
  assert.ok(Array.isArray(frames) && frames.length === count);
  for (const [i, row] of frames.entries()) {
    assert.ok(Number.isSafeInteger(i * ticks) && Array.isArray(row) && row.length === 3);
    assert.equal(row[0], i * ticks);
    assert.equal(row[1], ticks);
    assert.match(row[2], /^[0-9a-f]{64}$/);
  }
  // Same ASCII-only sorted representation as consumer_decode.py.
  const table = {frames, height, pixel_format:'yuv420p', schema:'fms-decoded-timeline/1',
    time_base, video_sha256, width};
  assert.deepEqual(probe.decoded.timeline, table);
  assert.equal(createHash('sha256').update(JSON.stringify(table)).digest('hex'), expected);
  return table;
}

export {readPlanes} from './consumer_pixels.mjs';

export function checkObservation(sample, index, time, fps, table) {
  assert.ok(Number.isInteger(index) && index >= 0 && index < table.frames.length);
  assert.ok(Number.isSafeInteger(sample.timestamp_us) && Math.abs(sample.timestamp_us*fps - index*1e6) < 10*fps,
    'Native frame timestamp outside tolerance at ' + index);
  assert.ok(Number.isFinite(time) && Math.abs(time - index/fps) < 1e-5, 'Wrong compositor time at ' + index);
  assert.equal(sample.sha256, table.frames[index][2], 'Decoded YUV differs at frame ' + index);
}
