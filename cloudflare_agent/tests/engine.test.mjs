import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {patterns, pivots, context, weekly, decide, exitReason, fresh, validate} from '../src/engine.mjs';
import {validateConfig, plan, planError, reserve, needsHistory} from '../src/planner.mjs';
import {checkPayload, parseTick, parseBars} from '../src/market.mjs';
import {verifyBot, send} from '../src/telegram.mjs';

const c = JSON.parse(readFileSync(new URL('../book-strict.json', import.meta.url)));
const fixtures = JSON.parse(readFileSync(new URL('./parity.generated.json', import.meta.url)));
test('cloud engine matches 32 independent Python fixtures for context, patterns, pivots, decisions and exits', () => {
  assert.ok(fixtures.some(f => f.expected.side === 'BUY'));
  assert.ok(fixtures.some(f => f.expected.side === 'SELL'));
  for (const f of fixtures) {
    assert.deepEqual(patterns(f.bars), f.patterns);
    assert.equal(context(f.bars, c).direction, f.context);
    assert.deepEqual(pivots(f.bars, c.pivot_left, c.pivot_right), {highs: f.highs, lows: f.lows});
    const actual = decide(f.bars, f.daily, f.tick, c, f.now);
    for (const [key, expected] of Object.entries(f.expected)) {
      if (typeof expected === 'number') assert.ok(Math.abs(actual[key] - expected) < 1e-8, key); else assert.equal(actual[key], expected);
    }
    assert.equal(exitReason(f.watch, f.tick, c, f.now, f.bars, f.daily), f.exit_reason);
  }
});
test('confirmed pivots cannot change the past', () => {
  const f = fixtures[0], all = pivots(f.bars, 2, 2), partial = pivots(f.bars.slice(0, 250), 2, 2);
  assert.deepEqual(partial.highs, all.highs.filter(x => x.at < 250)); assert.deepEqual(partial.lows, all.lows.filter(x => x.at < 250));
});
test('forming entry and Daily bars cannot alter a decision', () => {
  const f = fixtures[0], original = decide(f.bars, f.daily, f.tick, c, f.now);
  const forming = {epoch: Math.floor(f.now / 3600) * 3600, open: 1, high: 1e9, low: 1, close: 1};
  const daily = {...forming, epoch: Math.floor(f.now / 86400) * 86400};
  assert.deepEqual(decide([...f.bars, forming], [...f.daily, daily], f.tick, c, f.now), original);
});
test('bad history, quotes and unsupported config fail closed', () => {
  const f = fixtures[0]; assert.throws(() => validate(f.bars.filter((_, i) => i !== 123), 3600));
  assert.equal(fresh({...f.tick, ask: f.tick.bid - 1}, c, f.now), false);
  assert.equal(fresh({...f.tick, epoch: f.now - c.maximum_quote_age_seconds - 1}, c, f.now), false);
  assert.throws(() => validateConfig({...c, mode: 'orders'}));
  assert.throws(() => validateConfig({...c, maximum_messages_per_UTC_day: 11}));
  assert.throws(() => validateConfig({...c, symbol: 'ETHUSD'}));
  assert.throws(() => validateConfig({...c, data_provider: 'mt5'}));
});
test('weekly needs complete Monday-Sunday groups', () => {
  const monday = Date.parse('2026-01-05T00:00:00Z') / 1000;
  const d = Array.from({length: 10}, (_, i) => ({epoch: monday + i * 86400, open: 1, high: 3, low: 1, close: 2}));
  assert.equal(weekly(d).length, 1); assert.equal(weekly(d)[0].epoch, monday);
});
test('durable reservations prevent duplicates and share cap across entry, exit, error and test', () => {
  const s = {}, now = fixtures[0].now;
  assert.ok(reserve(s, 'a', 'entry', 'a', now, c));
  const restored = JSON.parse(JSON.stringify(s)); assert.equal(reserve(restored, 'a', 'entry', 'a', now + 3600, c), null);
  assert.equal(reserve(restored, 'b', 'entry', 'b', now + 60, c), null);
  for (let i = 0; i < 9; i++) assert.ok(reserve(restored, 'c' + i, 'kind' + i, 'c', now, c));
  assert.equal(reserve(restored, 'last', 'exit', 'last', now, c), null);
  assert.equal(restored.budget.count, 10);
});
test('no history needed on repeated minute checks; expired entry never replays', () => {
  const f = fixtures[0], s = {enabled: true};
  assert.equal(needsHistory(s, c, f.now), true);
  plan(s, c, f.tick, f.now, f.bars, f.daily);
  assert.equal(needsHistory(s, c, f.now + 60), false);
  assert.deepEqual(plan(s, c, {...f.tick, epoch: f.now + 60}, f.now + 60), []);
  const delayed = f.now + 960, s2 = {enabled: true};
  assert.deepEqual(plan(s2, c, {...f.tick, epoch: delayed}, delayed), []);
  assert.equal(s2.decision.side, 'WAIT'); assert.match(s2.decision.reason, /expired/);
});
test('data-error alerts at most every six hours and respect total cap', () => {
  const s = {}, now = fixtures[0].now;
  assert.equal(planError(s, now, c).length, 0);
  assert.equal(planError(s, now + 60, c).length, 0);
  assert.equal(planError(s, now + 120, c).length, 1);
  assert.equal(planError(s, now + 3600, c).length, 0);
  assert.equal(planError(s, now + 21720, c).length, 1);
  const capped = {budget: {day: new Date(now * 1000).toISOString().slice(0, 10), count: 10}};
  assert.equal(planError(capped, now, c).length, 0);
});
test('exit levels use bid for BUY and ask for SELL, persist dedup and never create an order', () => {
  const f = fixtures[0], w = {...f.watch, id: 'prior', side: 'BUY', entry: 100, stop: 99, target: 110, provider: c.data_provider, timeframe: 'H1'};
  const tick = {bid: 98.9, ask: 100, epoch: f.now};
  assert.match(exitReason(w, tick, c, f.now), /STOP/);
  assert.equal(exitReason({...w, side: 'SELL', stop: 110, target: 99}, tick, c, f.now), null);
  const s = {watch: w, evaluated_close: Math.floor(f.now / 3600) * 3600};
  const out = plan(s, c, tick, f.now);
  assert.equal(out.length, 1); assert.match(out[0].text, /EXIT WATCH/); assert.equal(s.watch, null);
  assert.deepEqual(plan(s, c, tick, f.now), []);
});
test('public RPC allowlist rejects account calls and missing bid/ask', () => {
  for (const p of [{buy: 'cryBTCUSD'}, {authorize: 'secret'}, {ticks: 'OTHER'}]) assert.throws(() => checkPayload(p));
  assert.throws(() => parseTick({tick: {symbol: 'cryBTCUSD', quote: 100, epoch: 1}}));
  checkPayload({ticks: 'cryBTCUSD'});
  const d = parseBars({candles: [{epoch: 10, open: 1, high: 2, low: 1, close: 2}, {epoch: 3600, open: 1, high: 2, low: 1, close: 2}]}, 3600);
  assert.equal(d.length, 1);
});
test('Telegram identity must be Brucefx; failures cannot expose token URLs', async () => {
  const env = {TELEGRAM_BOT_TOKEN: '123:private', TELEGRAM_CHAT_ID: '456'};
  await verifyBot(env, async () => ({ok: true, json: async () => ({ok: true, result: {username: 'Brucefx_bot'}})}));
  await assert.rejects(verifyBot(env, async () => ({ok: true, json: async () => ({ok: true, result: {username: 'other'}})})), /expected/);
  await assert.rejects(send('test', env, async () => { throw new Error('123:private'); }), e => !e.message.includes('private'));
});
test('engine CPU smoke check (local timing is not a Cloudflare quota guarantee)', () => {
  const begin = performance.now();
  for (const f of fixtures) decide(f.bars, f.daily, f.tick, c, f.now);
  console.log('Local mean engine time:', ((performance.now() - begin) / fixtures.length).toFixed(3), 'ms');
});
