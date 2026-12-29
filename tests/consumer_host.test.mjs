// Run the trusted inline host with the real session access controller.
// The manual Chromium test separately exercises transport and actual media.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {runInNewContext} from 'node:vm';
import {sessionAccess} from '../studio/consumer_session.js';
import {watchDrops} from '../studio/consumer_day.js';

const script = await readFile(new URL('../studio/consumer_host.js',import.meta.url),'utf8');
const identity = {session_sha256:'a'.repeat(64),cache_sha256:'b'.repeat(64)};
const flush = () => new Promise(resolve => setImmediate(resolve));

function counters() {
  const movie = new EventTarget(), play = new EventTarget(), reports = [];
  movie.paused = true;
  movie.ended = false;
  const sample = (totalVideoFrames, droppedVideoFrames) => {
    movie.getVideoPlaybackQuality = () => ({totalVideoFrames,droppedVideoFrames});
  };
  sample(100,4);
  const reset = watchDrops(movie,play,value => reports.push(value));
  play.dispatchEvent(new Event('click'));
  movie.paused = false;
  const send = name => movie.dispatchEvent(new Event(name));
  send('play');
  return {movie,send,sample,reset,result:() => reports.at(-1)};
}

test('day viewer reports the play delta separately and paused scans cannot erase a drop', () => {
  for (const drops of [0,1,3]) {
    const c = counters();
    c.sample(125,4+drops);
    c.send('timeupdate');
    c.movie.ended = c.movie.paused = true;
    c.send('ended');
    assert.equal(c.result(),drops);
    c.sample(150,4+drops+2);
    c.send('seeking');
    c.send('timeupdate');
    assert.equal(c.result(),drops);
    c.reset();
    assert.equal(c.result(),undefined);
  }
});

test('unavailable, stalled or reset counters never supply a clean drop count', () => {
  for (const fault of ['missing','throws','stalled','drop-reset','total-reset','impossible']) {
    const c = counters();
    if (fault === 'missing') delete c.movie.getVideoPlaybackQuality;
    if (fault === 'throws') c.movie.getVideoPlaybackQuality = () => { throw Error(); };
    if (fault === 'drop-reset') c.sample(120,5);
    if (fault === 'total-reset') c.sample(200,4);
    if (fault === 'impossible') c.sample(110,111);
    c.send('timeupdate');
    if (fault !== 'stalled') c.sample(140,4);
    c.send('ended');
    assert.equal(c.result(),null,fault);
  }
});

async function visit(reply, day = false) {
  const button = {}, panel = {hidden:true,querySelector:() => ({})};
  const state = {button, requests:[], messages:[], changes:[]};
  const surface = {
    bind(open, close) { state.open = open; state.close = close; },
    end(message) { state.changes.push(message?.[0] ?? 'withdrawn'); }
  };
  const context = {
    AbortController, AbortSignal, addEventListener() {},
    document:{getElementById:id => id === 'withdraw' ? button : panel},
    setTimeout(fn,delay) { state.delay = delay; state.tick = fn; return 1; },
    clearTimeout() { state.tick = null; },
    async fetch(path,options) {
      state.requests.push([path,options]);
      return reply(path,options);
    },
    mountSession(plan,pins,current,source) {
      assert.equal(pins.cache_sha256,identity.cache_sha256);
      assert.equal(pins.session_sha256,identity.session_sha256);
      state.source = source;
      state.access = sessionAccess(pins,current,reason => {
        state.messages.push(source.ended?.[0] ?? reason);
      });
      state.signal = state.access.open();
      return state.access;
    }
  };
  runInNewContext(script,context);
  context.startHostedSession({...identity,visit:'this-process',plan:{film:{bundle:{bytes:3}}}},
    day ? surface : undefined);
  await flush();
  assert.equal(panel.hidden,false);
  return state;
}

test('a day can lose access before the first tap without mounting a film', async () => {
  for (const status of [410, 409]) {
    let current = 204;
    const v = await visit(() => ({status:current}), true);
    assert.equal(v.access,undefined);
    current = status;
    await v.tick();
    v.open();
    assert.equal(v.access,undefined);
    assert.deepEqual(v.changes,[status === 410 ? 'withdrawn' : 'error']);
    assert.deepEqual(v.requests.map(([path]) => path),['/current','/current']);
  }
});

test('withdrawing from the list never asks for the recording, even if the write fails', async () => {
  for (const status of [204,409]) {
    const v = await visit(path => ({status:path === '/withdraw' ? status : 204}), true);
    await v.button.onclick();
    v.open();
    assert.equal(v.access,undefined);
    assert.deepEqual(v.changes,['checking',status === 204 ? 'withdrawn' : 'error']);
    assert.deepEqual(v.requests.map(([path]) => path),['/current','/withdraw']);
  }
});

test('leaving a day film aborts the pending response without cancelling future policy checks', async () => {
  let deliver;
  const v = await visit(path => path === '/film'
    ? new Promise(resolve => { deliver = resolve; }) : {status:204}, true);
  v.open();
  const pending = v.source.read(v.signal);
  v.close();
  deliver({status:200,headers:new Headers({'Content-Length':'4'}),text:() => 'YWJj'});
  await assert.rejects(pending);
  assert.equal(v.signal.aborted,true);
  await v.tick();
  assert.deepEqual(v.requests.map(([path]) => path),['/current','/film','/current']);
});

test('host uses same-origin empty POSTs and requires a fresh decision before each open', async () => {
  const v = await visit(path => path === '/film'
    ? {status:200,headers:new Headers({'Content-Length':'4'}),text:() => 'YWJj'} : {status:204});
  assert.equal(v.delay,500);
  for (let i=0;i<2;i++) {
    const signal = i ? v.access.open() : v.signal;
    assert.equal(await v.source.read(signal),'YWJj');
    await v.source.confirm(signal);
    v.access.close();
    assert.ok(signal.aborted);
  }
  assert.deepEqual(v.requests.map(([path]) => path),['/current','/film','/current','/film','/current']);
  for (const [,r] of v.requests) {
    assert.equal(r.method,'POST');
    assert.equal(r.body,undefined);
    assert.equal(r.headers['X-FMS-Visit'],'this-process');
    assert.equal(r.mode,'same-origin');
    assert.equal(r.redirect,'error');
    assert.equal(r.credentials,'omit');
    assert.equal(r.cache,'no-store');
  }
});

test('a pending withdrawal detaches immediately but only an acknowledgment reports success', async () => {
  for (const status of [204,409,403]) {
    let finish;
    const v = await visit(path => path === '/withdraw'
      ? new Promise(resolve => { finish = resolve; }) : {status:204});
    const saving = v.button.onclick();
    assert.ok(v.signal.aborted);
    assert.equal(v.access.open(),null);
    assert.equal(v.messages.at(-1),'checking');
    finish({status});
    await saving;
    assert.equal(v.messages.at(-1),status === 204 ? 'withdrawn' : 'error');
    assert.equal(v.tick,null);
    await v.button.onclick();
    assert.equal(v.requests.length,2);
  }
});

test('loss of current access cancels a read even if a delayed success later arrives', async () => {
  for (const status of [410,403,409,null]) {
    let deliver, current = 204;
    const v = await visit(path => {
      if (path === '/film') return new Promise(resolve => { deliver = resolve; });
      if (current === null) throw Error('host gone');
      return {status:current};
    });
    const pending = v.source.read(v.signal);
    current = status;
    await v.tick();
    assert.ok(v.signal.aborted);
    assert.equal(v.messages.at(-1),status === 410 ? 'withdrawn' : 'error');
    deliver({status:200,headers:new Headers({'Content-Length':'4'}),text:() => 'YWJj'});
    await assert.rejects(pending);
    assert.equal(v.access.open(),null);
  }
});

test('a refused or wrong-sized film body never enters the ZIP reader', async () => {
  for (const [status,size] of [[410,'4'],[409,'4'],[200,'5'],[200,''],[200,'04']]) {
    let read = false;
    const v = await visit(path => path === '/current' ? {status:204}
      : {status,headers:new Headers({'Content-Length':size}),text() { read = true; }});
    await assert.rejects(v.source.read(v.signal));
    assert.equal(read,false);
    assert.equal(v.signal.aborted,status === 410);
  }
});

test('withdrawal between checking bytes and creating media also stops a suspended session', async () => {
  let current = 204;
  const v = await visit(() => ({status:current}));
  v.access.close();
  const restored = v.access.open();
  current = 410;
  await assert.rejects(v.source.confirm(restored));
  assert.equal(restored.aborted,true);
  assert.equal(v.access.open(),null);
  assert.equal(v.messages.at(-1),'withdrawn');
});
