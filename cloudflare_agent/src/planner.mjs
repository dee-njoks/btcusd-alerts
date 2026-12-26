import {seconds, fresh, entryMessage, exitMessage, iso, sourceFor} from './engine.mjs';
import {decide, exitReason} from './strategy.mjs';
import {safeReason} from './reliability.mjs';

export function validateConfig(c) {
  if (c.mode !== 'signals_only' || c.symbol !== 'BTCUSD' || !['deriv_public','kraken_public'].includes(c.data_provider)) throw new Error('Only public BTCUSD signals are supported');
  if (!['H1', 'H4','M15','M5'].includes(c.timeframe) || !Array.isArray(c.patterns) || !c.patterns.length || c.patterns.some(p => !['pin', 'engulf', 'inside_breakout', 'fakey'].includes(p))) throw new Error('Invalid book configuration');
  const paper=['intraday_experimental','pattern_watch'].includes(c.strategy);
  if(!['book_strict','intraday_experimental','pattern_watch'].includes(c.strategy??'book_strict') || (paper&&(c.timeframe!==(c.strategy==='pattern_watch'?'M5':'M15')||c.data_provider!=='kraken_public'||!Number.isFinite(c.minimum_stop_atr)||c.minimum_stop_atr<.5||c.minimum_stop_atr>3||c.paper_only!==true)) || (!paper&&['M5','M15'].includes(c.timeframe))) throw new Error('Invalid strategy/timeframe combination');
  if (!Number.isInteger(c.maximum_messages_per_UTC_day) || c.maximum_messages_per_UTC_day < 0 || c.maximum_messages_per_UTC_day > 10) throw new Error('Cap must be 0–10');
  for (const k of ['history_bars', 'pivot_left', 'pivot_right', 'sma_fast', 'sma_slow', 'atr_period', 'exit_watch_max_hours']) {
    if (!Number.isInteger(c[k]) || c[k] < 1) throw new Error('Invalid integer setting');
  }
  for (const k of ['level_tolerance_atr', 'stop_buffer_atr', 'minimum_reward_risk', 'maximum_signal_age_seconds', 'maximum_quote_age_seconds', 'maximum_spread_atr', 'maximum_entry_move_atr', 'cooldown_minutes', 'example_balance_usd', 'example_planned_risk_usd']) {
    if (!Number.isFinite(c[k]) || c[k] <= 0) throw new Error('Invalid positive setting');
  }
  if (c.minimum_reward_risk < 2 || c.history_bars < 400 || c.history_bars > 2000 || c.sma_fast >= c.sma_slow || c.sma_slow >= c.history_bars / 2 || c.atr_period >= c.history_bars / 2 || c.pivot_left + c.pivot_right >= c.history_bars / 2 || c.exit_watch_max_hours > 720 || typeof c.exit_watch_enabled !== 'boolean') throw new Error('Unsafe settings');
  if (!Number.isInteger(c.data_attempts) || c.data_attempts < 1 || c.data_attempts > 3 || !Number.isInteger(c.error_notice_after_failures) || c.error_notice_after_failures < 1 || c.error_notice_after_failures > 10) throw new Error('Invalid retry/outage settings');
  if (!Number.isFinite(c.data_retry_delay_ms) || c.data_retry_delay_ms < 1000 || c.data_retry_delay_ms > 3000 || !Number.isFinite(c.error_notice_cooldown_hours) || c.error_notice_cooldown_hours < 6) throw new Error('Invalid retry/cooldown settings');
}

export function reserve(state, id, kind, text, now, c, expires = now + 90) {
  state.attempts ??= {};
  if (state.attempts[id]) return null;
  state.attempts[id] = iso(now); // Persist suppressed events too; no retrospective replay.
  const day = iso(now).slice(0, 10);
  if (state.budget?.day !== day) state.budget = {day, count: 0};
  state.last_attempt ??= {};
  if (state.budget.count >= c.maximum_messages_per_UTC_day) return null;
  // Exit IDs are already unique per setup; a previous setup must not mute this one's stop/target.
  if (kind!=='exit' && state.last_attempt[kind] !== undefined && now - state.last_attempt[kind] < c.cooldown_minutes * 60) return null;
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

function planCore(state, c, tick, now, bars, daily, hourly) {
  if (!fresh(tick, c, now)) throw new Error('Stale or invalid quote');
  const out = [], closed = Math.floor(now / seconds(c)) * seconds(c);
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
  let s = decide(bars, daily, tick, c, now, hourly);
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

export function plan(state, c, tick, now, bars, daily, hourly) {
  // An invalid candle must not consume a message budget or silently retire a watch.
  const draft = structuredClone(state);
  const out = planCore(draft, c, tick, now, bars, daily, hourly);
  if (draft.evaluated_close !== state.evaluated_close && draft.decision) {
    draft.audit_started_at ??= iso(now);
    draft.evaluations ??= [];
    draft.evaluations.push({closed: draft.decision.closed, evaluated_at: iso(now), timeframe:c.timeframe, strategy:c.strategy??'book_strict', side: draft.decision.side,
      reason: draft.decision.reason, entry_delivery: out.some(m => m.kind === 'entry') ? 'reserved' : draft.decision.side === 'WAIT' ? 'no_setup' : 'suppressed_by_budget_or_cooldown'});
    draft.evaluations = draft.evaluations.slice(-168);
  }
  const health = draft.data_health ?? {};
  const legacyNotice = !draft.data_health && draft.last_delivery?.kind === 'error' && draft.last_delivery?.status === 'accepted';
  if (health.consecutive_failures > 0 || legacyNotice) health.last_recovered_at = iso(now);
  if (health.outage_notified || legacyNotice) {
    // Reserve recovery after entry/exit so informational notices cannot take their last slot.
    const recovered = reserve(draft, 'recovery:' + (health.outage_started ?? draft.last_delivery?.time), 'recovery',
      `BTCUSD data checks are healthy again. Monitoring is active.\n${iso(now)}\nSource: ${sourceFor(c)}\nThis is a status update, not a trade signal.`, now, c);
    if (recovered) out.push(recovered);
  }
  health.consecutive_failures = 0; health.outage_notified = false; health.outage_started = null; health.retry_until = null;
  draft.data_health = health;
  draft.last_check = iso(now); draft.last_success = iso(now); draft.last_error = null;
  Object.assign(state, draft);
  return out;
}

export function decisionSummary(state, now, c) {
  const matches = (state.evaluations ?? []).filter(x=>!c||((x.timeframe??'H1')===c.timeframe&&(x.strategy??'book_strict')===(c.strategy??'book_strict')));
  const rows = matches.filter(x => x.closed > now - 86400 && x.closed <= now);
  const reasons = {};
  for (const row of rows) reasons[row.reason] = (reasons[row.reason] ?? 0) + 1;
  return {collection_started: c?matches[0]?.evaluated_at??null:state.audit_started_at??null, window: 'last 24 hours, recorded evaluations for the selected strategy only',
    evaluated_candles: rows.length, buy_candidates: rows.filter(x => x.side === 'BUY').length,
    sell_candidates: rows.filter(x => x.side === 'SELL').length, entry_messages_reserved: rows.filter(x => x.entry_delivery === 'reserved').length,
    reasons, recent: rows.slice(-5)};
}

export function planError(state, now, c, error) {
  state.last_check = iso(now); state.last_error = iso(now);
  const health = state.data_health ??= {};
  const minute = Math.floor(now / 60);
  if (health.last_failed_minute !== minute) health.consecutive_failures = (health.consecutive_failures ?? 0) + 1;
  health.last_failed_minute = minute;
  health.outage_started ??= iso(now);
  health.last_failure_at = iso(now); health.last_failure_reason = safeReason(error);
  if (error?.retryAfterSeconds > 0 && Number.isFinite(error.retryAfterSeconds)) health.retry_until = now + error.retryAfterSeconds;
  state.last_error_reason = health.last_failure_reason;
  if (health.consecutive_failures < c.error_notice_after_failures) return [];
  const cooldown = c.error_notice_cooldown_hours * 3600;
  if (state.last_error_notice !== undefined && now - state.last_error_notice < cooldown) return [];
  const m = reserve(state, `error:${health.outage_started}:${Math.floor(now / cooldown)}`, 'error',
    `BTCUSD data error: ${health.last_failure_reason}. ${health.consecutive_failures} scheduled checks failed.\nNo new setup evaluated. Checks continue automatically.\n${iso(now)}\nSource: ${sourceFor(c)}`, now, c);
  if (m) { state.last_error_notice = now; health.outage_notified = true; }
  return m ? [m] : [];
}
