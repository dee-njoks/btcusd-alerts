import test from 'node:test';
import assert from 'node:assert/strict';
import {kraken} from '../src/kraken.mjs';

test('Kraken parser requests BTCUSD only, uses executable quotes and makes no account request', async () => {
  const calls = [], epoch = Math.floor(Date.now() / 1000), candle = [Math.floor(epoch / 3600) * 3600, '100', '104', '99', '103', '0', '1', 2];
  const fetcher = async (url, options) => {
    calls.push(url.pathname);
    assert.equal(url.origin, 'https://api.kraken.com'); assert.equal(url.searchParams.get('pair'), 'XBTUSD');
    assert.equal(options.headers.Authorization, undefined);
    const result = url.pathname.endsWith('/Ticker') ? {XXBTZUSD: {b: ['102.9'], a: ['103.1']}} :
      url.pathname.endsWith('/Trades') ? {XXBTZUSD: [['103', '1', epoch]], last: 'cursor'} : {XXBTZUSD: [candle], last: epoch};
    return {ok: true, json: async () => ({error: [], result})};
  };
  const d = await kraken({timeframe: 'H1'}, true, fetcher);
  assert.deepEqual(d.tick, {bid: 102.9, ask: 103.1, epoch});
  assert.equal(d.bars[0].close, 103); assert.equal(calls.length, 4);
  calls.length = 0; await kraken({timeframe: 'H1'}, false, fetcher);
  assert.equal(calls.length, 2); assert.ok(calls.every(p => !p.endsWith('/OHLC')));
});
test('Kraken errors and an unexpected currency fail closed', async () => {
  await assert.rejects(kraken({timeframe: 'H1'}, false, async () => ({ok: false, status: 503, json: async () => ({error: ['temporary outage']})})), /Public REST request failed/);
  await assert.rejects(kraken({timeframe: 'H1'}, false, async () => ({ok: true, json: async () => ({error: [], result: {XXBTZJPY: []}})})), /Unexpected public BTCUSD/);
});
