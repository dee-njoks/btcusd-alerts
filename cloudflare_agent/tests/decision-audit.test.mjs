import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {plan, decisionSummary} from '../src/planner.mjs';
const c = JSON.parse(readFileSync(new URL('../book-strict.json', import.meta.url)));
test('recorded reasons count once per closed candle, never every minute or retrospectively', () => {
  const fixture = JSON.parse(readFileSync(new URL('./parity.generated.json', import.meta.url)))[0], state = {};
  plan(state, c, fixture.tick, fixture.now, fixture.bars, fixture.daily);
  assert.equal(state.evaluations.length, 1);
  plan(state, c, {...fixture.tick, epoch: fixture.now + 60}, fixture.now + 60);
  assert.equal(state.evaluations.length, 1);
  const summary = decisionSummary(state, fixture.now + 60);
  assert.equal(summary.evaluated_candles, 1);
  assert.equal(Object.values(summary.reasons).reduce((a,b) => a+b,0), 1);
  assert.equal(summary.collection_started, new Date(fixture.now * 1000).toISOString());
  assert.equal(decisionSummary({}, fixture.now).evaluated_candles, 0);
});
test('history stays bounded and counts candidates separately from reserved messages', () => {
  const now = Date.parse('2026-12-26T09:00:05Z') / 1000, closed = Math.floor(now / 3600) * 3600;
  const state = {evaluations: Array.from({length:168}, (_, i) => ({closed: closed - (168-i)*3600, side:'WAIT',reason:'old',entry_delivery:'no_setup'}))};
  const late = now + 1200;
  plan(state, c, {bid:100,ask:100.01,epoch:late}, late);
  assert.equal(state.evaluations.length, 168);
  const summary = decisionSummary({evaluations:[{closed,side:'BUY',reason:'setup',entry_delivery:'suppressed_by_budget_or_cooldown'}]}, now);
  assert.equal(summary.buy_candidates, 1); assert.equal(summary.entry_messages_reserved, 0);
});
