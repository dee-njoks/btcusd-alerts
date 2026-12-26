import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {loadCurrent, safeReason} from '../src/reliability.mjs';
import {plan, planError, validateConfig} from '../src/planner.mjs';
import {kraken} from '../src/kraken.mjs';
const c = JSON.parse(readFileSync(new URL('../book-strict.json', import.meta.url)));
const now = Date.parse('2026-12-23T10:02:00Z') / 1000;
const tick = {bid: 100, ask: 100.01, epoch: now};
const closed = Math.floor(now / 3600) * 3600;

test('market fetch retries a transient failure once, then returns a fresh quote', async () => {
  let calls = 0; const delays = [];
  const load = async () => { if (++calls === 1) throw new Error('Public REST connection failed'); return {tick}; };
  assert.deepEqual(await loadCurrent(load, c, false, () => now, async ms => delays.push(ms)), {tick});
  assert.equal(calls, 2); assert.deepEqual(delays, [1500]);
});
test('retry is bounded and never accepts a stale quote', async () => {
  let calls = 0;
  await assert.rejects(loadCurrent(async () => { calls++; return {tick: {...tick, epoch: now - 61}}; }, c, false, () => now, async () => {}), /Stale/);
  assert.equal(calls, 2);
});
test('incomplete candle history is retried and never reaches the strategy as valid data', async () => {
  const fixture = JSON.parse(readFileSync(new URL('./parity.generated.json', import.meta.url)))[0];
  let calls = 0;
  const complete = {tick: fixture.tick, bars: fixture.bars, daily: fixture.daily};
  const result = await loadCurrent(async () => ++calls === 1 ? {...complete, bars: fixture.bars.slice(0, 99)} : complete,
    c, true, () => fixture.now, async () => {});
  assert.equal(calls, 2); assert.equal(result.bars.length, fixture.bars.length);
});
test('Retry-After defers further requests and is retained for later scheduled runs', async () => {
  let calls = 0, sleeps = 0;
  const error = Object.assign(new Error('Public REST rate limited'), {retryAfterSeconds: 120});
  await assert.rejects(loadCurrent(async () => { calls++; throw error; }, c, false, () => now, async () => { sleeps++; }));
  assert.equal(calls, 1); assert.equal(sleeps, 0);
  const state = {}; planError(state, now, c, error);
  assert.equal(state.data_health.retry_until, now + 120);
});
test('single failure is quiet, repeated same-minute attempts do not create a fake outage, recovery is quiet', () => {
  const state = {evaluated_close: closed};
  assert.deepEqual(planError(state, now, c, new Error('Public REST connection failed')), []);
  assert.deepEqual(planError(state, now + 1, c, new Error('Public REST connection failed')), []);
  assert.equal(state.data_health.consecutive_failures, 1);
  assert.deepEqual(plan(state, c, {...tick, epoch: now + 2}, now + 2), []);
  assert.equal(state.data_health.consecutive_failures, 0);
  assert.equal(state.data_health.last_failure_reason, 'Public REST connection failed');
  assert.equal(state.data_health.last_recovered_at, new Date((now + 2) * 1000).toISOString());
});
test('sustained outage sends one actionable notice, then one durable recovery', () => {
  const state = {evaluated_close: closed};
  assert.equal(planError(state, now, c, new Error('Public REST connection failed')).length, 0);
  assert.equal(planError(state, now + 60, c, new Error('Public REST connection failed')).length, 0);
  const outage = planError(state, now + 120, c, new Error('Public REST connection failed'));
  assert.equal(outage.length, 1); assert.match(outage[0].text, /3 scheduled checks failed/);
  assert.equal(planError(state, now + 180, c).length, 0);
  const recovery = plan(state, c, {...tick, epoch: now + 240}, now + 240);
  assert.equal(recovery.length, 1); assert.equal(recovery[0].kind, 'recovery');
  assert.match(recovery[0].text, /not a trade signal/);
  const restored = JSON.parse(JSON.stringify(state));
  assert.deepEqual(plan(restored, c, {...tick, epoch: now + 300}, now + 300), []);
  assert.equal(restored.budget.count, 2);
});
test('legacy error notification gets one status recovery, never another after restart', () => {
  const state = {evaluated_close: closed, last_delivery: {kind: 'error', status: 'accepted', time: '2026-12-23T02:39:58Z'}};
  assert.equal(plan(state, c, tick, now)[0].kind, 'recovery');
  assert.deepEqual(plan(JSON.parse(JSON.stringify(state)), c, tick, now), []);
});
test('exit notice has budget priority over a recovery message', () => {
  const state = {evaluated_close: closed, budget: {day: '2026-12-23', count: 9}, data_health: {consecutive_failures: 3, outage_notified: true, outage_started: 'earlier'},
    watch: {id: 'setup', side: 'BUY', entry: 100, stop: 99, target: 110, closed: now - 3600, opened: now - 3600, provider: c.data_provider, timeframe: 'H1'}};
  const out = plan(state, c, {...tick, bid: 98.9}, now);
  assert.equal(out.length, 1); assert.equal(out[0].kind, 'exit'); assert.equal(state.budget.count, 10);
});
test('invalid history cannot consume a notification, erase a watch or claim a successful run', () => {
  const state = {last_success: 'previous', watch: {id: 'setup', side: 'BUY', entry: 100, stop: 99, target: 110, closed: now - 3600, opened: now - 3600, provider: c.data_provider, timeframe: 'H1'}};
  const before = structuredClone(state);
  assert.throws(() => plan(state, c, {...tick, bid: 98.9}, now), /history/);
  assert.deepEqual(state, before);
  planError(state, now, c, new Error('New candle requires history'));
  assert.equal(state.last_success, 'previous'); assert.equal(state.watch.id, 'setup'); assert.equal(state.budget, undefined);
});
test('diagnostics redact unknown exceptions and invalid retry settings fail closed', () => {
  assert.equal(safeReason(new Error('token-in-a-URL')), 'Public data evaluation failed');
  assert.throws(() => validateConfig({...c, data_attempts: 0}));
  assert.throws(() => validateConfig({...c, error_notice_cooldown_hours: 1}));
});
test('Kraken rate-limit response preserves provider Retry-After without exposing payloads', async () => {
  await assert.rejects(kraken(c, false, async () => ({ok: false, status: 429, headers: {get: () => '120'}, json: async () => ({error: ['rate limit']})})),
    e => e.message === 'Public REST rate limited' && e.retryAfterSeconds === 120);
});
