# Experimental intraday paper alerts — 2026-12-26

The user requested more frequent BTCUSD alerts after the strict H1/Daily model produced none. This replacement is **paper practice only**, not a validated real-money strategy. Each entry starts with `PAPER ONLY — short cost test lost money`. No trades are placed and no broker credentials are used.

## Fixed rules

- Entries use closed **M15** candles, checked each minute. H1 simple moving averages 8/21 and price relative to SMA21 must agree with M15. Daily alignment no longer vetoes the setup.
- Same four candle families: pin, engulfing body, inside-bar breakout and fakey. A pattern must touch SMA8/SMA21 or a confirmed intraday level within 0.25 ATR.
- Stop beyond the pattern/mother extreme with the existing 0.1 ATR buffer; minimum stop distance 0.5 ATR. A passed/invalid stop is rejected.
- Target is a fixed 2R, instead of requiring a 2R distance to the nearest historical pivot. This is a deliberate strategy change, not a claim to follow the whole book precisely.
- Current executable bid/ask, spread guard 0.15 ATR, movement guard 0.35 ATR, quotes at most 60 seconds old. Entry window five minutes after close. No forming-candle entries or replay of expired historical signals.
- Thirty-minute entry cooldown, one active setup watch, 24-hour watch expiry. Stop/target notices sample live quotes each minute; possible-reversal notices use closed candles. No account position is read or closed.
- Total cap remains 10 message attempts per UTC day across entries, exits, tests and status/error notices.

The previous model is preserved in `book-strict.json`, and its original Python/JavaScript comparisons remain separate. `intraday-paper.json` is the experimental preset; active deployment settings are `config.json`. Config validation requires `paper_only: true` for the experimental model.

## Short cost diagnostic — a failed profitability result

One fixed candidate was defined before the replay; there was no parameter search. Public Kraken M15 candles permit only a short window. The replay covered **2026-12-19 23:15 UTC to 2026-12-26 10:15 UTC**, evaluating 619 potential signal candles after indicator warmup.

| Metric | Result |
| --- | ---: |
| Raw qualifying candidates, before watch/cooldown/execution filtering | 50 |
| Completed modeled trades | 30 |
| Win rate | 33.3% |
| Average net R per completed trade | -0.643 |
| Profit factor in R | 0.388 |
| $100 example, realized ending balance | $92.93 |
| Maximum realized-equity drawdown | 8.44% |
| Unclosed position at window end | 1 SELL, unvalued in realized balance |

Costs: 0.1% fee and 0.05% execution slippage **per side**. Historical bid/ask is unavailable, so the current observed spread fraction is used as an explicitly approximate quote proxy. Signals use closed candles, entries are at modeled next open; SL is assumed first when both stop/target are touched. Gap-through-stop fills are adverse. Planned risk is up to 1% equity, capped at 1x notional. Short borrowing/CFD funding, broker contract constraints and live reversal-advisory exits are not modeled. Open-position mark-to-market is omitted from the realized balance/drawdown figures. These limits prevent treating the figures as an exact broker backtest.

The candidate **lost money after modeled costs**. No train/validation/final holdout or long-run robustness criterion was met. It is enabled solely as clearly marked paper-practice notifications at the user's request for more active alerts. It must not be described as profitable, book-perfect or suitable for a funded account. The study does not promise a signal every 15 minutes; a fresh qualifying pattern is still required.

See `intraday-replay.json` for the recorded output and `tools/intraday-replay.mjs` for reproducibility. The diagnostic is independent of actual Telegram delivery counts. The deployment sends a separate `TEST ONLY` notification to confirm connection; it never fabricates a BUY/SELL entry to test delivery.

Live activation: Telegram accepted the Brucefx TEST ONLY notice at **2026-12-26 10:24:58 UTC (13:24:58 EAT)**. Health reported the active `intraday_experimental` M15 mode, a successful scheduled check and no data error. Older candles are not replayed as new entries. The first fresh M15 decision opportunity following activation is the 10:30 UTC close, subject to the configured data/strategy checks. Historical H1 decisions are kept separately from the current strategy's health summary. Functional verification passed 35 test groups; that does not improve the losing cost-test result above.
