// Public BTC/USD REST data; no credentials. XBT is Kraken's ticker for Bitcoin.
import {seconds} from './engine.mjs';
async function rpc(method, params, fetcher) {
  const url = new URL('https://api.kraken.com/0/public/' + method);
  for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value);
  let r, data;
  try { r = await fetcher(url, {headers: {'Cache-Control': 'no-cache'}, signal: AbortSignal.timeout(7000)}); data = await r.json(); }
  catch { throw new Error('Public REST connection failed'); }
  if (!r.ok || data.error?.length || !data.result) {
    const limited = r.status === 429 || data.error?.some(x => /rate limit|throttled/i.test(x));
    const error = new Error(limited ? 'Public REST rate limited' : 'Public REST request failed');
    const retry = r.headers?.get('Retry-After');
    const seconds = retry ? (Number.isFinite(Number(retry)) ? Number(retry) : (Date.parse(retry) - Date.now()) / 1000) : 0;
    if (Number.isFinite(seconds) && seconds > 0) error.retryAfterSeconds = seconds;
    else if (limited) error.retryAfterSeconds = 60;
    throw error;
  }
  return data.result;
}
function pair(result) {
  const keys = Object.keys(result).filter(k => k !== 'last');
  if (keys.length !== 1 || !['XXBTZUSD','XBTUSD'].includes(keys[0])) throw new Error('Unexpected public BTCUSD response');
  return result[keys[0]];
}
export async function kraken(c, history, fetcher = fetch) {
  const step = seconds(c), before = Date.now() / 1000;
  const historyPromise = history ? Promise.all([
    rpc('OHLC', {pair: 'XBTUSD', interval: step / 60}, fetcher),
    rpc('OHLC', {pair: 'XBTUSD', interval: 1440}, fetcher),
    ...(['intraday_experimental','pattern_watch'].includes(c.strategy)?[rpc('OHLC',{pair:'XBTUSD',interval:60},fetcher)]:[])
  ]) : Promise.resolve(null);
  const [ticker, trades, rows] = await Promise.all([
    rpc('Ticker', {pair: 'XBTUSD'}, fetcher), rpc('Trades', {pair: 'XBTUSD', count: 1}, fetcher), historyPromise
  ]);
  const t = pair(ticker), trade = pair(trades).at(-1);
  if (!t?.a || !t?.b || !trade) throw new Error('Missing executable BTCUSD quote');
  const tick = {bid: Number(t.b[0]), ask: Number(t.a[0]), epoch: Number(trade[2])};
  if (!rows) return {tick};
  if (Math.floor(before / step) !== Math.floor(Date.now() / 1000 / step)) throw new Error('Boundary crossed while downloading');
  const convert = result => pair(result).map(r => ({epoch: Number(r[0]), open: Number(r[1]), high: Number(r[2]), low: Number(r[3]), close: Number(r[4])}));
  return {tick, bars: convert(rows[0]), daily: convert(rows[1]),...(rows[2]?{hourly:convert(rows[2])}:{})};
}
