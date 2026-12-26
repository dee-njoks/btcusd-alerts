// Retrospective rule-frequency audit, NOT a profitability backtest or live-delivery record.
import {readFileSync} from 'node:fs';
import {kraken} from '../src/kraken.mjs';
import {decide, context, patterns, seconds, iso, sourceFor} from '../src/engine.mjs';
const c = JSON.parse(readFileSync(new URL('../book-strict.json', import.meta.url)));
const data = await kraken(c, true);
const step = seconds(c), count = Math.min(168, Math.max(1, Number(process.argv[2] ?? 96)));
const completed = data.bars.filter(x => x.epoch + step <= Date.now() / 1000);
const selected = completed.slice(-count), reasons = {}, dailyContexts = {}, entryContexts = {}, candidates = [];
let rawPatterns = 0, aligned = 0;
for (const bar of selected) {
  const closed = bar.epoch + step, now = closed + 5;
  const bars = completed.filter(x => x.epoch <= bar.epoch), days = data.daily.filter(x => x.epoch + 86400 <= now);
  const h = context(bars, c).direction, d = context(days, c).direction;
  entryContexts[h] = (entryContexts[h] ?? 0) + 1; dailyContexts[d] = (dailyContexts[d] ?? 0) + 1;
  const found = patterns(bars).filter(([name]) => c.patterns.includes(name));
  if (found.length) rawPatterns++;
  if (h && h === d) aligned++;
  const spread = data.tick.ask - data.tick.bid;
  const tick = {bid: bar.close - spread / 2, ask: bar.close + spread / 2, epoch: now};
  const decision = decide(bars, days, tick, c, now);
  reasons[decision.reason] = (reasons[decision.reason] ?? 0) + 1;
  if (decision.side !== 'WAIT') candidates.push({closed: iso(closed), side: decision.side, pattern: decision.pattern, rr: decision.rr});
}
console.log(JSON.stringify({generated_at: new Date().toISOString(), source: sourceFor(c),
  method: 'Closed OHLC only. Historical quotes approximated by candle close plus/minus half the current spread. Not historical executions, profit results or proof of actual missed alerts.',
  first_close: iso(selected[0].epoch + step), last_close: iso(selected.at(-1).epoch + step), candles: selected.length,
  candles_with_enabled_pattern: rawPatterns, candles_with_aligned_nonzero_trends: aligned,
  daily_context: dailyContexts, entry_context: entryContexts, wait_or_signal_reasons: reasons, candidate_count: candidates.length, candidates}, null, 2));
