import assert from 'node:assert/strict';
import {test} from 'node:test';
import {filmClock, playbackCheck} from '../studio/consumer_clock.js';

test('continuous proof checks order and strict sub-10 µs timing at both rates', () => {
  for (const fps of [25,30]) {
    const view = {fps, frames:fps*4};
    const all = Array.from({length:view.frames}, (_,i) => i/fps);
    const play = all.slice(1);
    for (const times of [all, play, play.map(t => t+9.9e-6)])
      assert.deepEqual(playbackCheck(view,0,times), {exact:true, observed:view.frames});
    for (const times of [[0,...all], play.slice(1), play.slice(0,-1), play.toReversed(),
      play.with(12,play[13]), play.with(51,play[51]+10.1e-6), play.with(7,NaN), play.with(7,'0.3')])
      assert.equal(playbackCheck(view,0,times).exact,false);
    assert.equal(playbackCheck(view,1e-5,play).exact,false);
    assert.equal(playbackCheck(view,undefined,all).exact,false);
    assert.equal(playbackCheck(view,0,play.slice(1)).observed,view.frames-1);
  }
});

// Drive actual listener order without manufacturing a successful browser journey.
function fixture(t, supported=true, onPlayback) {
  const doc = globalThis.document = new EventTarget();
  const parts = {};
  const el = id => parts[id] ??= Object.assign(new EventTarget(),{dataset:{}, textContent:''});
  doc.getElementById = doc.querySelector = el;
  const requests = [];
  const movie = Object.assign(new EventTarget(),{currentTime:0, paused:true, playbackRate:1,
    requestVideoFrameCallback:supported ? () => {} : undefined});
  let displayed;
  const player = {movie, presentedFrame:() => displayed, inspect(index) {
    requests.push(index);
    movie.seeking = true;
    movie.currentTime = index/30+.0001;
    movie.dispatchEvent(new Event('seeking'));
  }};
  movie.pause = () => { movie.paused = true; movie.dispatchEvent(new Event('pause')); };
  const abort = new AbortController();
  t.after(() => { abort.abort(); delete globalThis.document; });
  const observe = filmClock(player, {fps:30, frames:4}, abort.signal, onPlayback);
  const fire = event => movie.dispatchEvent(new Event(event));
  const submit = (index, error=0, metadata={}) => {
    displayed = index;
    observe({mediaTime:index/30+error,...metadata});
  };
  const settle = () => { movie.seeking = false; fire('seeked'); };
  const toggle = () => el('checkFrames').dispatchEvent(new Event('click'));
  const state = name => el(name).dataset.state;
  return {doc, el, requests, movie, fire, submit, settle, toggle, abort, state};
}

test('a local timing export retains gaps and duplicate zero, resets for new playback and close', t => {
  let reading;
  const {submit,fire,movie,abort} = fixture(t,true,r => {reading = r;});
  for (let i=0; i<2; i++) {
    movie.ended = false;
    submit(0);
    fire('play');
    assert.equal(reading,null);
    submit(0);
    submit(1);
    submit(3,0,{presentedFrames:25,presentationTime:120.3,expectedDisplayTime:137});
    movie.ended = true;
    fire('ended');
    assert.equal(reading.exact,false);
    assert.equal(reading.observed,3);
    assert.equal(reading.start,0);
    assert.deepEqual(reading.callbacks.map(c => c.mediaTime),[0,1/30,3/30]);
    assert.deepEqual(reading.callbacks.at(-1),{
      mediaTime:.1,presentedFrames:25,presentationTime:120.3,expectedDisplayTime:137});
  }
  abort.abort();
  assert.equal(reading,null);
});

test('a complete scan does not repair a gap in the actual play callbacks', t => {
  const {fire,submit,movie,requests,toggle,state,settle,el} = fixture(t);
  submit(0);
  movie.paused = false;
  fire('play');
  submit(1);
  submit(3);
  movie.currentTime = 4/30;
  movie.ended = movie.paused = true;
  fire('pause');
  fire('ended');
  assert.equal(state('continuous'),'incomplete');
  assert.match(el('continuous').textContent,/3\/4/);
  toggle();
  assert.equal(el('figcaption').inert,true);
  for (let index=0; index<4; index++) {
    assert.equal(requests.at(-1),index);
    if (index%2) settle(); else submit(index);
    assert.equal(requests.length,index+1);
    assert.equal(state('scan'),'running');
    if (index%2) submit(index); else settle();
  }
  assert.equal(state('scan'),'exact');
  assert.equal(state('continuous'),'incomplete');
  assert.equal(el('figcaption').inert,false);
});

test('frame zero requires a new observation, actual timestamps and a matching displayed frame', t => {
  const {submit,requests,toggle,state,settle,el} = fixture(t);
  toggle();
  submit(1);
  settle();
  assert.deepEqual(requests,[1,0]);
  submit(0,1e-5);
  settle();
  assert.equal(state('scan'),'incomplete');
  toggle();
  settle();
  submit(2);
  assert.equal(state('scan'),'incomplete');
  assert.equal(el('midpoint').disabled,false);
});

test('manual stop, visibility change and replacement cancel partial evidence and listeners', t => {
  const {doc,submit,requests,toggle,state,settle,el,abort} = fixture(t);
  toggle();
  toggle();
  assert.equal(state('scan'),'partial');
  toggle();
  doc.hidden = true;
  doc.dispatchEvent(new Event('visibilitychange'));
  assert.equal(state('scan'),'partial');
  doc.hidden = false;
  toggle();
  abort.abort();
  const count = requests.length;
  submit(0);
  settle();
  toggle();
  assert.equal(requests.length,count);
  assert.equal(el('timing').hidden,true);
  assert.equal(el('scan').textContent,'');
  assert.equal(el('continuous').textContent,'');
  assert.equal(el('figcaption').inert,false);
});

test('a seek, pause, nonzero start or speed change invalidates a continuous run', t => {
  const {fire,submit,state,movie} = fixture(t);
  for (const event of ['seeking','pause','ratechange']) {
    submit(0);
    fire('play');
    assert.equal(state('continuous'),'running');
    fire(event);
    fire('ended');
    assert.equal(state('continuous'),'partial');
  }
  submit(1);
  fire('play');
  assert.equal(state('continuous'),'partial');
  submit(0);
  movie.playbackRate = .5;
  fire('play');
  assert.equal(state('continuous'),'partial');
});

test('the fallback transport cannot claim evidence without presentation callbacks', t => {
  const {el, state} = fixture(t,false);
  assert.equal(state('continuous'),'unavailable');
  assert.equal(el('checkFrames').disabled,true);
});

test('ended can race the final callback but never supplies a missing observation', async t => {
  const {fire,submit,state,movie} = fixture(t);
  function untilEnd() {
    movie.ended = false;
    submit(0);
    fire('play');
    submit(1);
    submit(2);
    movie.ended = true;
    fire('pause');
    fire('ended');
    assert.equal(state('continuous'),'running');
  }
  untilEnd();
  submit(3);
  assert.equal(state('continuous'),'exact');
  untilEnd();
  await new Promise(resolve => setTimeout(resolve,250));
  assert.equal(state('continuous'),'incomplete');
  submit(3);
  assert.equal(state('continuous'),'incomplete');
});

test('replay waits for both seek completion and a fresh frame zero before normal play', t => {
  const {el,fire,movie,requests,state,submit,settle} = fixture(t);
  let starts = 0;
  movie.play = async () => {
    starts++;
    movie.ended = movie.paused = false;
    fire('play');
  };
  for (const callbackFirst of [true,false]) {
    movie.ended = movie.paused = true;
    submit(3);
    el('play').dispatchEvent(new Event('click'));
    assert.equal(requests.at(-1),0);
    const count = starts;
    if (callbackFirst) submit(0); else settle();
    assert.equal(starts,count);
    assert.equal(el('figcaption').inert,true);
    if (callbackFirst) settle(); else submit(0);
    assert.equal(starts,count+1);
    assert.equal(el('figcaption').inert,false);
    assert.equal(state('continuous'),'running');
    submit(1);
    if (callbackFirst) submit(2);
    submit(3);
    movie.ended = movie.paused = true;
    fire('ended');
    assert.equal(state('continuous'),callbackFirst ? 'exact' : 'incomplete');
  }
});

test('a real first callback between click and play belongs to this run only', t => {
  let reading;
  const {el,fire,movie,state,submit} = fixture(t,true,r => {reading = r;});
  for (const interrupt of [null,'seeking','pause','ratechange','missing']) {
    movie.ended = false;
    movie.paused = true;
    movie.currentTime = .0001;
    submit(0);
    el('play').dispatchEvent(new Event('click'));
    movie.paused = false;
    movie.currentTime = .017;
    submit(interrupt === 'missing' ? 2 : 1);
    if (interrupt && interrupt !== 'missing') fire(interrupt);
    fire('play');
    if (interrupt && interrupt !== 'missing') {
      assert.equal(state('continuous'),'partial');
      assert.equal(reading,null);
      continue;
    }
    assert.equal(state('continuous'),'running');
    if (!interrupt) submit(2);
    submit(3);
    movie.ended = true;
    fire('ended');
    assert.equal(reading.exact,!interrupt);
    assert.deepEqual(reading.callbacks.map(f => f.mediaTime), interrupt ? [2/30,3/30] : [1/30,2/30,3/30]);
  }
});

test('a stale or cancelled first frame cannot restart playback or erase the paused result', t => {
  const {el,submit,movie,settle,state,toggle,doc,abort} = fixture(t);
  let starts = 0;
  movie.play = async () => { starts++; };
  movie.currentTime = .1;
  toggle();
  for (let i=0; i<4; i++) {submit(i); settle();}
  assert.equal(state('scan'),'exact');
  for (const action of ['bad','stop','hidden','clear']) {
    submit(3);
    el('play').dispatchEvent(new Event('click'));
    assert.equal(state('continuous'),'running');
    if (action === 'stop') toggle();
    if (action === 'hidden') {
      doc.hidden = true;
      doc.dispatchEvent(new Event('visibilitychange'));
      doc.hidden = false;
    }
    if (action === 'clear') abort.abort();
    settle();
    submit(0, action === 'bad' ? 2e-5 : 0);
    assert.equal(starts,0);
    assert.equal(state('continuous'),action === 'clear' ? 'idle' : action === 'bad' ? 'incomplete' : 'partial');
    assert.equal(state('scan'),action === 'clear' ? 'idle' : 'exact');
    assert.equal(el('figcaption').inert,false);
  }
});
