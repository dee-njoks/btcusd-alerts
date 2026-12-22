import {seconds} from './engine.mjs';
const URL = 'https://api.derivws.com/trading/v1/options/ws/public';
const SYMBOL = 'cryBTCUSD';

export function checkPayload(p) {
  const keys = Object.keys(p).sort().join(',');
  if (!['ticks', 'count,end,granularity,style,ticks_history'].includes(keys) || (p.ticks ?? p.ticks_history) !== SYMBOL) throw new Error('Read-only BTCUSD request rejected');
}

export function parseTick(response) {
  const t = response.tick;
  if (!t || t.symbol !== SYMBOL || !['bid', 'ask', 'epoch'].every(k => t[k] !== undefined && Number.isFinite(Number(t[k])))) throw new Error('Missing executable BTCUSD quote');
  return {bid: Number(t.bid), ask: Number(t.ask), epoch: Number(t.epoch)};
}

export function parseBars(response, step) {
  if (!Array.isArray(response.candles)) throw new Error('Missing candles');
  const d = response.candles.map(x => Object.fromEntries(['epoch', 'open', 'high', 'low', 'close'].map(k => [k, Number(x[k])])));
  if (d.length && d[0].epoch % step) d.shift(); // oldest retention-clipped record only
  return d;
}

export function channel(ws) {
  let id = 0; const pending = new Map();
  const fail = () => {
    for (const p of pending.values()) { clearTimeout(p.timer); p.reject(new Error('Public socket closed')); }
    pending.clear();
  };
  ws.addEventListener('close', fail); ws.addEventListener('error', fail);
  ws.addEventListener('message', e => {
    let r;
    try { r = JSON.parse(e.data); } catch { fail(); return; }
    const p = pending.get(r.req_id);
    if (!p) return;
    clearTimeout(p.timer); pending.delete(r.req_id);
    if (r.error) p.reject(new Error('Public market request failed')); else p.resolve(r);
  });
  return {
    request(payload) {
      checkPayload(payload); const req_id = ++id;
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => { pending.delete(req_id); reject(new Error('Public market timeout')); }, 7000);
        pending.set(req_id, {resolve, reject, timer});
        try { ws.send(JSON.stringify({...payload, req_id})); } catch { clearTimeout(timer); pending.delete(req_id); reject(new Error('Public socket send failed')); }
      });
    },
    close() { ws.close(1000, 'complete'); fail(); }
  };
}

export async function market(c, history, connect = async () => {
  const r = await fetch(URL, {headers: {Upgrade: 'websocket'}, signal: AbortSignal.timeout(7000)});
  if (!r.webSocket) throw new Error('Public WebSocket upgrade failed (HTTP ' + r.status + ')');
  r.webSocket.accept(); return r.webSocket;
}) {
  const socket = channel(await connect());
  try {
    const before = parseTick(await socket.request({ticks: SYMBOL}));
    if (!history) return {tick: before};
    const step = seconds(c), request = granularity => ({ticks_history: SYMBOL, style: 'candles', granularity, count: c.history_bars, end: 'latest'});
    const [h, d] = await Promise.all([socket.request(request(step)), socket.request(request(86400))]);
    const tick = parseTick(await socket.request({ticks: SYMBOL}));
    if (Math.floor(before.epoch / step) !== Math.floor(tick.epoch / step)) throw new Error('Boundary crossed while downloading');
    return {tick, bars: parseBars(h, step), daily: parseBars(d, 86400)};
  } finally { socket.close(); }
}
