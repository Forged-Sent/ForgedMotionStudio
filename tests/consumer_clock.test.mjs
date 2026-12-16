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
function fixture(t, supported=true) {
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
  const observe = filmClock(player, {fps:30, frames:4}, abort.signal);
  const fire = event => movie.dispatchEvent(new Event(event));
  const submit = (index, error=0) => {
    displayed = index;
    observe({mediaTime:index/30+error});
  };
  const settle = () => { movie.seeking = false; fire('seeked'); };
  const toggle = () => el('checkFrames').dispatchEvent(new Event('click'));
  const state = name => el(name).dataset.state;
  return {doc, el, requests, movie, fire, submit, settle, toggle, abort, state};
}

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
