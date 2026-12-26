// Mechanical adaptation of BOOK_RULES.md. No execution or account APIs.
export const seconds = c => ({M5:300,M15:900,H1:3600,H4:14400})[c.timeframe] ?? NaN;
export const iso = t => new Date(t * 1000).toISOString();
const mean = a => a.reduce((s, v) => s + v, 0) / a.length;

export function validate(d, step) {
  if (d.length < 100) throw new Error('Insufficient candles');
  for (let i = 0; i < d.length; i++) {
    const x = d[i];
    if (!['epoch', 'open', 'high', 'low', 'close'].every(k => Number.isFinite(x[k]))) throw new Error('Invalid candle');
    if ([x.open, x.high, x.low, x.close].some(v => v <= 0) || x.high < Math.max(x.open, x.close, x.low) || x.low > Math.min(x.open, x.close, x.high)) throw new Error('Invalid OHLC');
    if (x.epoch % step || (i && x.epoch - d[i - 1].epoch !== step)) throw new Error('Gaps or unaligned candles');
  }
}

export function pivots(d, left, right) {
  const highs = [], lows = [];
  for (let i = left + right; i < d.length; i++) {
    const centre = i - right, h = d[centre].high, l = d[centre].low;
    let high = true, low = true;
    for (let j = centre - left; j <= i; j++) {
      if (j !== centre && d[j].high >= h) high = false;
      if (j !== centre && d[j].low <= l) low = false;
    }
    if (high) highs.push({at: i, value: h});
    if (low) lows.push({at: i, value: l});
  }
  return {highs, lows};
}

export function context(d, c) {
  const p = pivots(d, c.pivot_left, c.pivot_right);
  if (p.highs.length < 2 || p.lows.length < 2 || d.length < c.sma_slow) return {...p, direction: 0};
  const h = p.highs, l = p.lows;
  const fast = mean(d.slice(-c.sma_fast).map(x => x.close)), slow = mean(d.slice(-c.sma_slow).map(x => x.close));
  const up = h.at(-1).value > h.at(-2).value && l.at(-1).value > l.at(-2).value && fast > slow;
  const down = h.at(-1).value < h.at(-2).value && l.at(-1).value < l.at(-2).value && fast < slow;
  return {...p, direction: up ? 1 : down ? -1 : 0};
}

export function patterns(d) {
  const x = d.at(-1), p = d.at(-2), m = d.at(-3), span = x.high - x.low, body = Math.abs(x.close - x.open), out = [];
  if (span <= 0) return out;
  const lower = Math.min(x.open, x.close) - x.low, upper = x.high - Math.max(x.open, x.close);
  if (body <= span / 3 && lower >= 2 * span / 3 && lower >= 2 * body) out.push(['pin', 1]);
  if (body <= span / 3 && upper >= 2 * span / 3 && upper >= 2 * body) out.push(['pin', -1]);
  if (p.close < p.open && x.close > x.open && x.open <= p.close && x.close >= p.open) out.push(['engulf', 1]);
  if (p.close > p.open && x.close < x.open && x.open >= p.close && x.close <= p.open) out.push(['engulf', -1]);
  const inside = p.high < m.high && p.low > m.low;
  if (inside && x.close > m.high) out.push(['inside_breakout', 1]);
  if (inside && x.close < m.low) out.push(['inside_breakout', -1]);
  if (inside && x.low < m.low && x.close > m.low && x.close < m.high && x.close > x.open) out.push(['fakey', 1]);
  if (inside && x.high > m.high && x.close > m.low && x.close < m.high && x.close < x.open) out.push(['fakey', -1]);
  return out;
}

export function weekly(d) {
  const groups = new Map();
  for (const x of d) {
    const day = Math.floor(x.epoch / 86400), monday = day - ((day + 3) % 7);
    const a = groups.get(monday) || []; a.push(x); groups.set(monday, a);
  }
  return [...groups].filter(([, a]) => a.length === 7).map(([day, a]) => ({epoch: day * 86400, open: a[0].open, high: Math.max(...a.map(x => x.high)), low: Math.min(...a.map(x => x.low)), close: a.at(-1).close}));
}

export function fresh(tick, c, now) {
  return tick && ['bid', 'ask', 'epoch'].every(k => Number.isFinite(tick[k])) && tick.bid > 0 && tick.ask >= tick.bid && Math.abs(now - tick.epoch) <= c.maximum_quote_age_seconds;
}

export function decide(bars, days, tick, c, now) {
  const step = seconds(c), lastClose = Math.floor(now / step) * step;
  const d = bars.filter(x => x.epoch + step <= lastClose), daily = days.filter(x => x.epoch + 86400 <= now);
  validate(d, step); validate(daily, 86400);
  const closed = d.at(-1).epoch + step, wait = reason => ({side: 'WAIT', reason, closed});
  if (closed !== lastClose) return wait('latest closed candle is missing');
  if (now - closed > c.maximum_signal_age_seconds) return wait('entry window expired; no historical replay');
  if (!fresh(tick, c, now)) return wait('quote stale or invalid');
  const trend = context(d, c), direction = trend.direction, day = context(daily, c).direction;
  if (!direction || direction !== day) return wait('entry and Daily structure do not confirm the same trend');
  if (step === 14400 && context(weekly(daily), c).direction !== direction) return wait('Weekly context does not confirm H4');
  const matches = patterns(d).filter(([name, side]) => c.patterns.includes(name) && side === direction);
  if (!matches.length) return wait('no closed-candle pattern with the trend');
  const ranges = d.slice(-c.atr_period).map((x, j) => {
    const previous = d[d.length - c.atr_period + j - 1]?.close;
    return previous === undefined ? x.high - x.low : Math.max(x.high - x.low, Math.abs(x.high - previous), Math.abs(x.low - previous));
  });
  const atr = mean(ranges), bar = d.at(-1), spread = tick.ask - tick.bid;
  if (atr <= 0 || spread > c.maximum_spread_atr * atr) return wait('spread exceeds limit');
  const entry = direction === 1 ? tick.ask : tick.bid;
  if (Math.abs(entry - bar.close) > c.maximum_entry_move_atr * atr) return wait('price moved too far from signal close');
  const tolerance = c.level_tolerance_atr * atr;
  const touches = [c.sma_fast, c.sma_slow].filter(p => {
    const value = mean(d.slice(-p).map(x => x.close)); return bar.low - tolerance <= value && value <= bar.high + tolerance;
  }).map(p => `SMA${p}`);
  const touched = (direction === 1 ? trend.lows : trend.highs).some(x => Math.abs((direction === 1 ? bar.low : bar.high) - x.value) <= tolerance);
  if (!touches.length && !touched) return wait('pattern is away from known levels and moving averages');
  const pattern = matches[0][0], edgeBar = pattern === 'inside_breakout' ? d.at(-3) : bar;
  const edge = direction === 1 ? edgeBar.low : edgeBar.high;
  const stop = edge - direction * c.stop_buffer_atr * atr, risk = direction * (entry - stop);
  if (risk <= spread) return wait('stop passed or too close');
  const targets = (direction === 1 ? trend.highs : trend.lows).map(x => x.value).filter(v => direction * (v - entry) > 0);
  if (!targets.length) return wait('no known next target level');
  const target = direction === 1 ? Math.min(...targets) : Math.max(...targets), rr = direction * (target - entry) / risk;
  if (rr < c.minimum_reward_risk) return wait('next level offers less than the minimum reward/risk');
  if (touched) touches.push(direction === 1 ? 'confirmed support' : 'confirmed resistance');
  return {side: direction === 1 ? 'BUY' : 'SELL', reason: 'trend + level + closed pattern', closed, pattern, entry, stop, target, rr,
    context: `Daily ${day === 1 ? 'up' : 'down'}${step === 14400 ? ' + Weekly confirmation' : ''}`, confluence: touches.join(', '),
    expires: closed + c.maximum_signal_age_seconds, skip_level: bar.close + direction * c.maximum_entry_move_atr * atr};
}

export function exitReason(w, tick, c, now, bars, days) {
  if (!fresh(tick, c, now)) return null;
  const direction = w.side === 'BUY' ? 1 : -1, price = direction === 1 ? tick.bid : tick.ask;
  if (direction * (price - w.stop) <= 0) return 'STOP LEVEL REACHED — review closing if still in this setup';
  if (direction * (price - w.target) >= 0) return 'TARGET REACHED — review taking profit if still in this setup';
  if (now - w.opened >= c.exit_watch_max_hours * 3600) return 'WATCH EXPIRED — this setup is no longer monitored';
  if (!bars) return null;
  const step = seconds(c), closed = Math.floor(now / step) * step, d = bars.filter(x => x.epoch + step <= closed);
  validate(d, step);
  if (d.at(-1).epoch + step !== closed || closed <= w.closed || now - closed > c.maximum_signal_age_seconds) return null;
  const opposite = patterns(d).some(([name, side]) => side === -direction && c.patterns.includes(name));
  const weakened = direction * (d.at(-1).close - mean(d.slice(-c.sma_slow).map(x => x.close))) < 0, trend = context(d, c).direction;
  if (opposite && (weakened || trend === -direction)) return 'POSSIBLE REVERSAL — opposing closed pattern + weakening trend; review closing';
  if (days) {
    const daily = days.filter(x => x.epoch + 86400 <= now); validate(daily, 86400);
    if (trend === -direction && context(daily, c).direction === -direction) return 'TREND REVERSED — entry and Daily structure now oppose the setup; review closing';
  }
  return null;
}

const price = x => x.toLocaleString('en-US', {minimumFractionDigits: 3, maximumFractionDigits: 3});
export const sourceFor = c => c.data_provider === 'kraken_public' ? 'Kraken public BTC/USD spot; not Deriv MT5 quotes' : 'Deriv public BTC/USD; not authenticated MT5 quotes';
export function entryMessage(s, c) {
  const quantity = c.example_planned_risk_usd / Math.abs(s.entry - s.stop);
  if(c.strategy==='pattern_watch') return `PAPER PATTERN WATCH ONLY\nShort cost simulation lost money.\nBTCUSD ${s.side}-pattern | M5 | ${s.pattern}\n${s.context} | ${s.confluence}\nHypothetical entry: ${price(s.entry)}\nHypothetical SL: ${price(s.stop)}\nHypothetical TP: ${price(s.target)}\nModel R:R 1:${s.rr.toFixed(2)}\nSkip ${s.side==='BUY'?'above':'below'}: ${price(s.skip_level)}\nClosed: ${iso(s.closed)}\nExpires: ${iso(s.expires)}\nSource: ${sourceFor(c)}\nObservation for paper practice, not a confirmed trade recommendation. No proven edge. No orders.`;
  return `${c.strategy === 'intraday_experimental' ? 'PAPER ONLY — short cost test lost money\n' : ''}BTCUSD ${s.side} | ${c.timeframe} | ${s.pattern}\n${s.context} | ${s.confluence}\nEntry: ${price(s.entry)}\nSL: ${price(s.stop)}\nTP: ${price(s.target)}\nR:R 1:${s.rr.toFixed(2)}\nSkip if already ${s.side === 'BUY' ? 'above' : 'below'}: ${price(s.skip_level)}\nClosed: ${iso(s.closed)}\nExpires: ${iso(s.expires)}\n$${c.example_balance_usd} example; $${c.example_planned_risk_usd.toFixed(2)} planned risk: ${quantity.toFixed(6)} BTC before costs.\nBTC = risk USD / |entry - SL|. Verify MT5 contract/minimum lots.\nSource: ${sourceFor(c)}\nEXPERIMENTAL SIGNAL ONLY. No orders.`;
}
export function exitMessage(w, reason, tick, now) {
  return `${['M5','M15'].includes(w.timeframe)?'PAPER ONLY\n':''}BTCUSD EXIT WATCH | ${w.side} setup\n${reason}\nOriginal entry: ${price(w.entry)}\nBid / ask: ${price(tick.bid)} / ${price(tick.ask)}\n${iso(now)}\nSource: ${sourceFor({data_provider: w.provider})}\n${w.timeframe==='M5'?'Hypothetical paper setup only.':'Only if you entered that setup.'} No position is read or closed. Reversal is uncertain.`;
}
