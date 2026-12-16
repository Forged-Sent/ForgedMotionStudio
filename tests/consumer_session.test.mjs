import assert from 'node:assert/strict';
import {test} from 'node:test';
import {sessionAccess} from '../studio/consumer_session.js';

const identity = {session_sha256:'a'.repeat(64),cache_sha256:'b'.repeat(64)};
const fresh = () => ({...identity,signal:new AbortController().signal});

test('reread independent authority on every resume without borrowing an old grant', () => {
  let count = 0, grant = fresh();
  const states = [];
  const access = sessionAccess(identity, () => { count++; return grant; }, reason => states.push(reason));
  const first = access.open();
  access.close();
  assert.ok(first.aborted);
  const second = access.open();
  assert.equal(second.aborted, false);
  assert.notEqual(first, second);
  assert.equal(count, 2);
  grant = {...fresh(),cache_sha256:'c'.repeat(64)};
  assert.equal(access.open(), null);
  assert.ok(second.aborted);
  assert.equal(states.at(-1), 'withdrawn');
  grant = fresh();
  assert.equal(access.open(), null);
  assert.equal(count, 3);
});

test('withdrawn grant cancels an in-flight decoder and survives the hidden interval', async () => {
  for (const hidden of [false,true]) {
    const host = new AbortController();
    let grant = {...identity, signal:host.signal};
    const cleared = [];
    const access = sessionAccess(identity, () => grant, state => cleared.push(state));
    const signal = access.open();
    const read = Promise.resolve().then(() => signal.throwIfAborted());
    if (hidden) access.close();
    host.abort();
    await assert.rejects(read, {name:'AbortError'});
    assert.equal(cleared.at(-1),'withdrawn');
    grant = fresh();
    assert.equal(access.open(),null);
    access.close('error');
    assert.equal(cleared.at(-1),'withdrawn');
  }
});

test('no current grant, malformed trust, mismatched session and unavailable host all stay text-only', () => {
  const cancelled = new AbortController();
  cancelled.abort();
  for (const value of [undefined, null, {}, {...identity, signal:{aborted:false}},
    {...fresh(),session_sha256:'c'.repeat(64)}, {...identity, signal:cancelled.signal},
    {...fresh(),cache_sha256:null}, {...fresh(), get signal() { throw Error('missing'); }},
    Promise.resolve(fresh())]) {
    const states = [];
    const access = sessionAccess(identity, () => value, state => states.push(state));
    assert.equal(access.open(), null);
    assert.deepEqual(states, ['withdrawn']);
  }
  for (const pin of ['ABC','a'.repeat(63),'B'.repeat(64),[identity.cache_sha256],false]) {
    const saved = {...identity,cache_sha256:pin};
    assert.equal(sessionAccess(saved, () => ({...fresh(),...saved}), () => {}).open(), null);
  }
});

test('cancelling a superseded host does not clear a newly checked view', () => {
  const old = new AbortController(), next = new AbortController();
  let grant = {...identity, signal:old.signal};
  const states = [];
  const access = sessionAccess(identity, () => grant, state => states.push(state));
  const first = access.open();
  grant = {...identity, signal:next.signal};
  const second = access.open();
  old.abort();
  assert.ok(first.aborted && !second.aborted);
  assert.deepEqual(states,['closed']);
  next.abort();
  assert.ok(second.aborted);
  assert.deepEqual(states,['closed','withdrawn']);
});

test('a synchronous veto during replacement or grant lookup cannot revive a session', () => {
  for (const at of ['cancel','grant','field']) {
    let count = 0;
    const states = [];
    const access = sessionAccess(identity, () => {
      if (++count === 2) {
        if (at === 'grant') access.withdraw();
        if (at === 'field') return {...identity, get signal() {
          access.withdraw();
          return fresh().signal;
        }};
      }
      return fresh();
    }, state => states.push(state));
    const signal = access.open();
    if (at === 'cancel') signal.addEventListener('abort', () => access.withdraw());
    assert.equal(access.open(), null);
    assert.ok(signal.aborted);
    assert.equal(states.at(-1),'withdrawn');
    assert.equal(access.open(), null);
  }
});
