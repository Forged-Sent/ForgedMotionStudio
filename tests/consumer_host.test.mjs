// Run the trusted inline host with the real session access controller.
// The manual Chromium test separately exercises transport and actual media.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {runInNewContext} from 'node:vm';
import {sessionAccess} from '../studio/consumer_session.js';

const script = await readFile(new URL('../studio/consumer_host.js',import.meta.url),'utf8');
const identity = {session_sha256:'a'.repeat(64),cache_sha256:'b'.repeat(64)};
const flush = () => new Promise(resolve => setImmediate(resolve));

async function visit(reply) {
  const button = {}, panel = {hidden:true,querySelector:() => ({})};
  const state = {button, requests:[], messages:[]};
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
  context.startHostedSession({...identity,visit:'this-process',plan:{film:{bundle:{bytes:3}}}});
  await flush();
  assert.equal(panel.hidden,false);
  return state;
}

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
