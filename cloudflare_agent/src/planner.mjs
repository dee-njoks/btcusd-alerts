import {seconds, fresh, decide, exitReason, entryMessage, exitMessage, iso, sourceFor} from './engine.mjs';

export function validateConfig(c) {
  if (c.mode !== 'signals_only' || c.symbol !== 'BTCUSD' || !['deriv_public','kraken_public'].includes(c.data_provider)) throw new Error('Only public BTCUSD signals are supported');
  if (!['H1', 'H4'].includes(c.timeframe) || !Array.isArray(c.patterns) || !c.patterns.length || c.patterns.some(p => !['pin', 'engulf', 'inside_breakout', 'fakey'].includes(p))) throw new Error('Invalid book configuration');
  if (!Number.isInteger(c.maximum_messages_per_UTC_day) || c.maximum_messages_per_UTC_day < 0 || c.maximum_messages_per_UTC_day > 10) throw new Error('Cap must be 0–10');
  for (const k of ['history_bars', 'pivot_left', 'pivot_right', 'sma_fast', 'sma_slow', 'atr_period', 'exit_watch_max_hours']) {
    if (!Number.isInteger(c[k]) || c[k] < 1) throw new Error('Invalid integer setting');
  }
  for (const k of ['level_tolerance_atr', 'stop_buffer_atr', 'minimum_reward_risk', 'maximum_signal_age_seconds', 'maximum_quote_age_seconds', 'maximum_spread_atr', 'maximum_entry_move_atr', 'cooldown_minutes', 'example_balance_usd', 'example_planned_risk_usd']) {
    if (!Number.isFinite(c[k]) || c[k] <= 0) throw new Error('Invalid positive setting');
  }
  if (c.minimum_reward_risk < 2 || c.history_bars < 400 || c.history_bars > 2000 || c.sma_fast >= c.sma_slow || c.sma_slow >= c.history_bars / 2 || c.atr_period >= c.history_bars / 2 || c.pivot_left + c.pivot_right >= c.history_bars / 2 || c.exit_watch_max_hours > 720 || typeof c.exit_watch_enabled !== 'boolean') throw new Error('Unsafe settings');
}

export function reserve(state, id, kind, text, now, c, expires = now + 90) {
  state.attempts ??= {};
  if (state.attempts[id]) return null;
  state.attempts[id] = iso(now); // Persist suppressed events too; no retrospective replay.
  const day = iso(now).slice(0, 10);
  if (state.budget?.day !== day) state.budget = {day, count: 0};
  state.last_attempt ??= {};
  if (state.budget.count >= c.maximum_messages_per_UTC_day) return null;
  if (state.last_attempt[kind] !== undefined && now - state.last_attempt[kind] < c.cooldown_minutes * 60) return null;
  state.budget.count++;
  state.last_attempt[kind] = now;
  // Keep bounded state; entry-close dedup and the sole active watch have independent keys.
  for (const key of Object.keys(state.attempts).slice(0, -200)) delete state.attempts[key];
  return {id, kind, text, expires};
}

export function needsHistory(state, c, now) {
  const closed = Math.floor(now / seconds(c)) * seconds(c), age = now - closed;
  return age >= 2 && age <= c.maximum_signal_age_seconds && state.evaluated_close !== closed;
}

export function plan(state, c, tick, now, bars, daily) {
  if (!fresh(tick, c, now)) throw new Error('Stale or invalid quote');
  const out = [], closed = Math.floor(now / seconds(c)) * seconds(c);
  state.last_check = iso(now); state.last_success = iso(now); state.last_error = null;
  if (state.watch && (state.watch.timeframe !== c.timeframe || state.watch.provider !== c.data_provider)) state.watch = null;
  if (state.watch && c.exit_watch_enabled) {
    const reason = exitReason(state.watch, tick, c, now, bars, daily);
    if (reason) {
      const m = reserve(state, 'exit:' + state.watch.id, 'exit', exitMessage(state.watch, reason, tick, now), now, c);
      state.watch = null;
      if (m) out.push(m);
    }
  }
  if (state.evaluated_close === closed || now - closed < 2) return out;
  if (now - closed > c.maximum_signal_age_seconds) {
    state.evaluated_close = closed; state.decision = {side: 'WAIT', reason: 'entry window expired; no historical replay', closed};
    return out;
  }
  if (!bars || !daily) throw new Error('New candle requires history');
  let s = decide(bars, daily, tick, c, now);
  if (s.closed !== closed) throw new Error('Newly closed candle unavailable');
  if (state.watch && c.exit_watch_enabled && s.side !== 'WAIT') s = {side: 'WAIT', reason: 'prior setup still watched; no overlapping setups', closed};
  state.evaluated_close = closed; state.decision = {side: s.side, reason: s.reason, closed};
  if (s.side !== 'WAIT') {
    const id = `${c.data_provider}:BTCUSD:${c.timeframe}:${closed}`;
    const m = reserve(state, id, 'entry', entryMessage(s, c), now, c, s.expires);
    if (m) {
      out.push(m);
      if (c.exit_watch_enabled) state.watch = {...s, id, opened: now, provider: c.data_provider, timeframe: c.timeframe};
    }
  }
  return out;
}

export function planError(state, now, c) {
  state.last_check = iso(now); state.last_error = iso(now);
  if (state.last_error_notice !== undefined && now - state.last_error_notice < 21600) return [];
  state.last_error_notice = now;
  const m = reserve(state, `error:${Math.floor(now / 21600)}`, 'error', `BTCUSD data error: current public data unavailable or incomplete. No new setup evaluated.\n${iso(now)}\nSource: ${sourceFor(c)}.`, now, c);
  return m ? [m] : [];
}
