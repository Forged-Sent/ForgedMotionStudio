import assert from 'node:assert/strict';
import {test} from 'node:test';
import {comparePixels, pixelFailure, playbackCounters, playbackResult} from '../studio/consumer_inspection.mjs';
import {readPlanes} from '../studio/consumer_pixels.mjs';

const view = {fps:30, frames:3};
const table = {frames:Array.from({length:31},(_,i) => [512*i,512,String(i).padStart(64,'0')])};
const sample = i => ({mediaTime:i/30,timestamp_us:Math.round(i*1e6/30),sha256:table.frames[i][2]});

test('pixel evidence needs both strict clocks and the corresponding hash', () => {
  for (const i of [0,3,30]) {
    const row = sample(i);
    for (const delta of [-9,9])
      assert.equal(pixelFailure({...row,timestamp_us:row.timestamp_us+delta},i,30,table),null);
    for (const delta of [-10,10]) {
      const mediaTime = (row.timestamp_us+delta)/1e6;
      assert.match(pixelFailure({...row,mediaTime},i,30,table),/Presentation/);
      assert.match(pixelFailure({...row,timestamp_us:row.timestamp_us+delta},i,30,table),/Decoder/);
    }
    for (const edit of [{timestamp_us:NaN},{timestamp_us:row.timestamp_us+.1},{mediaTime:null},
      {mediaTime:Infinity},{sha256:sample(1).sha256}]) assert.ok(pixelFailure({...row,...edit},i,30,table));
  }
  assert.ok(pixelFailure(sample(0),-1,30,table));
  assert.ok(pixelFailure(sample(0),31,30,table));
});

test('a missing, repeated or reset counter never reads as zero gaps or drops', () => {
  const initial = {presentedFrames:8,quality:{total:20,dropped:1}};
  const after = {total:22,dropped:1};
  const values = (numbers, final=after) =>
    playbackCounters(initial,numbers.map(presentedFrames => ({presentedFrames,quality:initial.quality})),final);
  assert.deepEqual(values([9,10]),{gaps:0,dropped:0});
  assert.deepEqual(values([10,11,14],{total:26,dropped:2}),{gaps:3,dropped:1});
  for (const counters of [[],[9,9],[8,9],[9,8],[null],[9.5],[NaN]]) assert.equal(values(counters).gaps,null);
  for (const final of [null,{total:22,dropped:0},{total:19,dropped:1},{total:20,dropped:1},
    {total:22,dropped:4},{total:22,dropped:null}]) assert.equal(values([9,10],final).dropped,null);
  assert.deepEqual(playbackCounters(null,[],null),{gaps:null,dropped:null});
});

test('a transient drop, counter reset or missing intermediate reading cannot disappear at the endpoint', () => {
  const initial = {presentedFrames:4,quality:{total:20,dropped:0}};
  const final = {total:22,dropped:0};
  for (const quality of [{total:21,dropped:1},{total:23,dropped:0},{total:19,dropped:0},
    {total:20,dropped:NaN},undefined]) {
    const callbacks = [{presentedFrames:5,quality},{presentedFrames:6,quality:final}];
    const counters = playbackCounters(initial,callbacks,final);
    assert.deepEqual(counters,{gaps:0,dropped:null});
    assert.equal(playbackResult(view,{start:0,exact:true,callbacks:[sample(1),sample(2)]},counters),'NOT VERIFIED');
  }
});

test('complete callback times cannot hide a reported drop or submission gap', () => {
  const reading = {start:0, exact:true, callbacks:[sample(1),sample(2)]};
  const ok = {gaps:0,dropped:0};
  assert.equal(playbackResult(view,reading,ok),'PASS');
  assert.equal(playbackResult(view,{...reading,callbacks:[sample(0),...reading.callbacks]},ok),'PASS');
  for (const key of ['gaps','dropped']) {
    assert.equal(playbackResult(view,reading,{...ok,[key]:null}),'NOT VERIFIED');
    assert.equal(playbackResult(view,reading,{...ok,[key]:1}),'FAIL');
  }
  for (const edit of [{exact:false},{start:.001},{callbacks:[]},{callbacks:[sample(0),sample(1)]},
    {callbacks:[sample(2),sample(1)]}]) assert.equal(playbackResult(view,{...reading,...edit},ok),'FAIL');
  const boundary = {...reading,callbacks:[...reading.callbacks,{mediaTime:.100010}]};
  assert.equal(playbackResult({...view,frames:4},boundary,ok),'FAIL');
});

test('closing during a stalled native copy releases exactly once without waiting for its promise', async () => {
  let done, calls = 0;
  class Frame {
    format = 'I420';
    visibleRect = {width:4, height:2};
    copyTo(_, {layout}) { return new Promise(resolve => { done = () => resolve(layout); }); }
    close() { calls++; }
  }
  const abort = new AbortController();
  const read = () => readPlanes({width:4,height:2},{paused:true,readyState:2},Frame,abort.signal);
  const pending = read();
  abort.abort();
  assert.equal(calls,1);
  done();
  await assert.rejects(pending,{name:'AbortError'});
  await assert.rejects(read(),{name:'AbortError'});
  assert.equal(calls,1);
});

function fixture(t, read, supported=true) {
  const doc = globalThis.document = new EventTarget();
  const el = {}, scans = [], requests = [];
  doc.querySelector = doc.getElementById = key =>
    el[key] ??= Object.assign(new EventTarget(),{dataset:{}, textContent:''});
  globalThis.innerWidth = 320;
  globalThis.innerHeight = 640;
  if (supported) globalThis.VideoFrame = class { copyTo() {} };
  const abort = new AbortController();
  t.after(() => {
    abort.abort();
    for (const key of ['document','innerWidth','innerHeight','VideoFrame']) delete globalThis[key];
  });
  let index;
  const movie = Object.assign(new EventTarget(), {pause() {}, paused:true, currentTime:0, requestVideoFrameCallback() {}});
  const player = {movie,presentedFrame:() => index,inspect(i,force) {
    assert.equal(force,true);
    requests.push(i);
    movie.seeking = true;
    movie.currentTime = i/30+.0001;
    movie.dispatchEvent(new Event('seeking'));
  }};
  const observe = comparePixels(player,view,table,abort.signal,r => scans.push(r),read ?? (async () => sample(index)));
  const submit = (i,n) => { index=i; observe({mediaTime:i/30,presentedFrames:n}); };
  const settle = () => { movie.seeking=false; movie.dispatchEvent(new Event('seeked')); };
  const toggle = () => el.pixels.dispatchEvent(new Event('click'));
  return {el,doc,movie,abort,submit,settle,toggle,requests,scans};
}

test('fresh priming and either seek event order are required on every run', async t => {
  const {submit,settle,toggle,scans,requests,el} = fixture(t);
  submit(0,11);
  toggle();
  assert.deepEqual(requests,[1]);
  submit(1,12);
  assert.deepEqual(requests,[1]);
  settle();
  for (let i=0;i<3;i++) {
    assert.ok(el.checkFrames.disabled && el.figcaption.inert);
    if (i===1) settle();
    submit(i,13+i);
    if (i!==1) settle();
    await Promise.resolve();
  }
  assert.deepEqual(requests,[1,0,1,2]);
  assert.equal(scans.at(-1).state,'exact');
  assert.equal(scans.at(-1).samples.length,3);
  assert.ok(!el.checkFrames.disabled && !el.figcaption.inert);
  toggle();
  submit(0,1);
  settle();
  assert.equal(scans.at(-1).state,'incomplete');
  assert.deepEqual(scans.at(-1).samples,[]);
});

test('late copies after hide, stop and replacement cannot complete a different comparison', async t => {
  const pending = [];
  const {doc,abort,toggle,submit,settle,scans,requests,movie} = fixture(t, () =>
    new Promise(resolve => pending.push(resolve)));
  movie.currentTime = .05;
  for (let i=0;i<3;i++) {
    movie.currentTime = .05;
    toggle();
    settle();
    submit(0,10+i);
    assert.equal(pending.length,i+1);
    if (!i) toggle();
    if (i===1) {
      doc.hidden = true;
      doc.dispatchEvent(new Event('visibilitychange'));
      doc.hidden = false;
    }
    if (i===2) abort.abort();
  }
  for (const release of pending) release(sample(0));
  await Promise.resolve();
  assert.deepEqual(scans.map(s => s?.state),[undefined,'partial',undefined,'partial',undefined]);
  assert.deepEqual(requests,[0,0,0]);
});

test('a missing decoder API disables the native comparison without a substitute', t => {
  const {el,scans,requests,toggle} = fixture(t,null,false);
  assert.ok(el.pixels.disabled);
  assert.equal(el.comparison.dataset.state,'unavailable');
  toggle();
  assert.deepEqual(requests,[]);
  assert.deepEqual(scans,[]);
});
