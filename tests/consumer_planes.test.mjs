import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {test} from 'node:test';
import {checkObservation, checkedTimeline, readPlanes} from '../studio/consumer_planes.mjs';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const size = {width:4, height:2};
const movie = {paused:true, seeking:false, readyState:2};
const i420 = Uint8Array.of(0,1,2,3,4,5,6,7, 17,19, 23,29);
const nv12 = Uint8Array.of(0,1,2,3,4,5,6,7, 17,23, 19,29);

function sample(format, bytes, options={}) {
  const closed = [];
  class Frame {
    constructor(source) {
      assert.equal(source, movie);
      Object.assign(this, {format, timestamp:33333, visibleRect:size}, options);
    }
    async copyTo(buffer, {layout}) {
      assert.deepEqual(layout, format === 'NV12'
        ? [{offset:0,stride:4}, {offset:8,stride:4}]
        : [{offset:0,stride:4}, {offset:8,stride:2}, {offset:10,stride:2}]);
      buffer.set(bytes);
      return layout;
    }
    close() { closed.push(true); }
  }
  return {result:readPlanes(size, movie, Frame), closed};
}

test('NV12 and I420 give the same planar hash without rounding or RGB conversion', async () => {
  for (const [format, bytes] of [['NV12',nv12], ['I420',i420]]) {
    const {result, closed} = sample(format, bytes);
    assert.deepEqual(await result, {format, timestamp_us:33333, sha256:sha(i420)});
    assert.deepEqual(closed, [true]);
  }
  const swapped = await sample('NV12', i420).result;
  assert.notEqual(swapped.sha256, sha(i420));
});

test('failed copies release the frame and unknown formats cannot supply observations', async () => {
  for (const [format, options] of [['RGBX',{}], [null,{}], ['I420',{visibleRect:{width:2,height:2}}],
      ['NV12',{copyTo:async () => [{offset:0,stride:4}]}],
      ['I420',{copyTo:async () => {throw Error('decode failed');}}]]) {
    const {result, closed} = sample(format, i420, options);
    await assert.rejects(result);
    assert.deepEqual(closed, [true]);
  }
  for (const edit of [{paused:false},{seeking:true},{readyState:1}])
    await assert.rejects(readPlanes(size, {...movie,...edit}, class {}), /settled/);
});

function example(fps) {
  const film = {presentation:{...size, frames:3, fps}, film_id:'a'.repeat(64)};
  const time_base = '1/' + fps*512;
  const table = {frames:[0,1,2].map(i => [i*512,512,sha(String(i))]), height:2,
    pixel_format:'yuv420p', schema:'fms-decoded-timeline/1', time_base, video_sha256:sha('video'), width:4};
  const pin = sha(JSON.stringify(table));
  const receipt = {schema:'fms-consumer-receipt/1', development_only:true, public_ready:false, integrity:'PASS',
    film:structuredClone(film), timeline_sha256:pin,
    probe:{time_base, ticks_per_frame:512, frames:3, fps, decoded:{registered:true, sha256:pin, timeline:table}}};
  return {film, table, pin, receipt};
}

test('each frame and rational tick must match the independent timeline and film', () => {
  for (const fps of [25,30]) {
    const {film, table, pin, receipt} = example(fps);
    assert.deepEqual(checkedTimeline(receipt, pin, film), table);
    for (const edit of [
      r => r.public_ready = true, r => r.film.film_id = 'b'.repeat(64),
      r => r.probe.decoded.registered = false, r => r.probe.ticks_per_frame = 511,
      r => r.probe.decoded.timeline.frames.pop(), r => r.probe.decoded.timeline.frames.reverse(),
      r => r.probe.decoded.timeline.frames[0][1] = 0, r => r.probe.decoded.timeline.frames[2][0]++,
      r => r.probe.decoded.timeline.frames[1][2] = sha('2'), r => r.probe.decoded.timeline.video_sha256 = sha('other'),
      r => r.probe.decoded.timeline.time_base = '1/0', r => r.probe.decoded.timeline.pixel_format = 'rgb24',
      r => r.probe.decoded.timeline.width++, r => r.probe.decoded.timeline.ready = true]) {
      const changed = structuredClone(receipt);
      edit(changed);
      assert.throws(() => checkedTimeline(changed, pin, film));
    }
    assert.throws(() => checkedTimeline(receipt, sha('substitute'), film));
  }
});

test('fresh PTS cannot excuse previous pixels, or matching pixels a stale callback', () => {
  const {table} = example(25);
  const first = {timestamp_us:0, sha256:sha('0')};
  checkObservation(first, 0, 0, 25, table);
  checkObservation({...first,timestamp_us:9}, 0, .000009, 25, table);
  for (const delta of [10,-10,0.5,NaN]) {
    assert.throws(() => checkObservation({...first,timestamp_us:delta}, 0, 0, 25, table));
  }
  assert.throws(() => checkObservation(first, 0, .000010, 25, table));
  assert.throws(() => checkObservation({...first,timestamp_us:40000}, 1, .04, 25, table));
  assert.throws(() => checkObservation({...first,sha256:sha('1')}, 1, .04, 25, table));
  assert.throws(() => checkObservation(first, 3, .12, 25, table));
});
