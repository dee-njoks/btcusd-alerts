import config from '../config.json' with {type: 'json'};
import {iso, decide, fresh, seconds, sourceFor} from './engine.mjs';
import {validateConfig, needsHistory, plan, planError, reserve} from './planner.mjs';
import {market} from './market.mjs';
import {kraken} from './kraken.mjs';
import {verifyBot, send} from './telegram.mjs';
import {acquire, save, release, read} from './store.mjs';
validateConfig(config);
const SOURCE = sourceFor(config);
const marketData = config.data_provider === 'kraken_public' ? kraken : market;
const nowUTC = () => Date.now() / 1000;
const json = (v, status = 200) => Response.json(v, {status, headers: {'Cache-Control': 'no-store'}});

export async function cycle(env) {
  const start = nowUTC(), lease = await acquire(env.DB, start);
  if (!lease) return {busy: true};
  const state = lease.state;
  try {
    if (!state.enabled || env.MONITOR_ENABLED === 'false') return {enabled: false};
    let out;
    try {
      const data = await marketData(config, needsHistory(state, config, nowUTC()));
      out = plan(state, config, data.tick, nowUTC(), data.bars, data.daily);
    } catch (error) {
      out = planError(state, nowUTC(), config);
      const safe = ['Stale or invalid quote','Public WebSocket upgrade failed','Public socket closed','Public market timeout','Public market request failed','Boundary crossed while downloading','Missing executable BTCUSD quote','Insufficient candles','Gaps or unaligned candles','Invalid OHLC','Newly closed candle unavailable','New candle requires history','Missing candles','Public REST connection failed','Public REST request failed','Unexpected public BTCUSD response'];
      state.last_error_reason = safe.includes(error.message) || /^Public WebSocket upgrade failed \(HTTP \d{3}\)$/.test(error.message) ? error.message : 'Public data evaluation failed';
    }
    await save(env.DB, lease); // If this fails, never send.
    for (const m of out) {
      if (nowUTC() > m.expires) continue;
      try { await send(m.text, env); state.last_delivery = {time: iso(nowUTC()), status: 'accepted', kind: m.kind}; }
      catch {
        state.last_delivery = {time: iso(nowUTC()), status: 'failed_or_uncertain', kind: m.kind};
        if (m.kind === 'entry' && state.watch?.id === m.id) state.watch = null;
      }
    }
    await save(env.DB, lease);
    console.log(JSON.stringify({event: 'BTCUSD check', time: state.last_check, decision: state.decision?.side, error: Boolean(state.last_error), messages: out.length, duration_ms: Math.round((nowUTC() - start) * 1000)}));
    return {enabled: true, decision: state.decision, messages_reserved: out.length};
  } finally { await release(env.DB, lease); }
}

async function admin(request, env, action) {
  if (!env.ADMIN_TOKEN || request.headers.get('Authorization') !== 'Bearer ' + env.ADMIN_TOKEN) return json({error: 'Unauthorized'}, 401);
  if (action === 'status') return json({authorized: true});
  const lease = await acquire(env.DB, nowUTC());
  if (!lease) return json({error: 'Busy; retry after two minutes'}, 409);
  let phase = 'state';
  try {
    const state = lease.state;
    if (action === 'pause') { state.enabled = false; await save(env.DB, lease); return json({enabled: false}); }
    if (action !== 'activate') return json({error: 'Unknown action'}, 404);
    // Confirm the saved bot, closed-candle history and executable quote BEFORE activation.
    phase = 'telegram_identity'; await verifyBot(env);
    phase = 'market_data';
    const data = await marketData(config, true), now = nowUTC();
    const d = decide(data.bars, data.daily, data.tick, config, now);
    if (!fresh(data.tick, config, now) || d.closed !== Math.floor(now / seconds(config)) * seconds(config)) throw new Error('Current market verification failed');
    phase = 'budget'; const body = await request.json();
    const day = iso(now).slice(0, 10);
    const seed = body.old_day === day && Number.isInteger(body.old_count) && body.old_count >= 0 ? body.old_count : 0;
    const current = state.budget?.day === day ? state.budget.count : 0;
    state.budget = {day, count: Math.max(seed, current)};
    const test = reserve(state, `test:${crypto.randomUUID()}`, 'test', `TEST ONLY — @Brucefx_bot\nBTCUSD book agent connected to Cloudflare.\nOne-minute quote checks; H1 closed-candle setups; exit watches. No orders.\nSource: ${SOURCE}\n${iso(now)}`, now, config);
    if (!test) { await save(env.DB, lease); return json({error: 'Test suppressed by daily cap or cooldown; activation unchanged'}, 429); }
    await save(env.DB, lease);
    phase = 'telegram_delivery'; await send(test.text, env);
    phase = 'activation_state';
    state.enabled = true; state.activated = iso(now); state.last_verified = iso(now); state.last_delivery = {time: iso(now), status: 'accepted', kind: 'test'};
    await save(env.DB, lease);
    return json({enabled: true, telegram: 'accepted', bot: '@Brucefx_bot', market_check: d.side, source: SOURCE});
  } catch (error) { error.publicStage = phase; throw error; }
  finally { await release(env.DB, lease); }
}

export default {
  async scheduled(controller, env, ctx) {
    // Use an HTTP request context for the outbound WebSocket handshake.
    ctx.waitUntil(env.SELF.fetch('https://internal.invalid/admin/cycle', {
      method: 'POST', headers: {Authorization: 'Bearer ' + env.ADMIN_TOKEN}
    }).then(r => { if (!r.ok) console.log('BTCUSD scheduled service invocation failed'); })
      .catch(() => console.log('BTCUSD worker/state failure; no unreserved message sent')));
  },
  async fetch(request, env) {
    const path = new URL(request.url).pathname;
    if (request.method === 'GET' && path === '/health') {
      try {
        const s = await read(env.DB);
        return json({service: 'Brucefx BTCUSD signals only', enabled: Boolean(s.enabled) && env.MONITOR_ENABLED !== 'false', cadence: 'one-minute schedule; not a tick stream', source: SOURCE,
          last_check: s.last_check ?? null, last_success: s.last_success ?? null, last_error: s.last_error ?? null, last_error_reason: s.last_error ? s.last_error_reason ?? 'unspecified' : null,
          decision: s.decision ?? null, watching_setup: s.watch?.side ?? null, budget: s.budget ?? null, last_delivery: s.last_delivery ?? null});
      } catch { return json({error: 'State unavailable'}, 503); }
    }
    if (request.method === 'POST' && path.startsWith('/admin/')) {
      if (path === '/admin/cycle') {
        if (!env.ADMIN_TOKEN || request.headers.get('Authorization') !== 'Bearer ' + env.ADMIN_TOKEN) return json({error: 'Unauthorized'}, 401);
        try { return json(await cycle(env)); } catch { return json({error: 'Worker/state unavailable'}, 503); }
      }
      try { return await admin(request, env, path.slice(7)); }
      catch (error) { return json({error: 'Verification, state or delivery failed; inspect settings. No automatic retry of Telegram attempts.', stage: error.publicStage ?? 'state'}, 502); }
    }
    return json({error: 'Not found'}, 404);
  }
};
