# Why no BUY/SELL alerts — 2026-12-26

The running bot was healthy at inspection, with a successful check at 09:28:51 UTC and no current data error. Its retained ledger contained **zero entry reservations** and no `last_attempt.entry`. The most recent Telegram delivery was the recovery status on 2026-12-23. This identifies a lack of qualifying setups rather than evidence of blocked entry-message delivery.

An audit of the 96 closed H1 candles from **2026-12-22 10:00 UTC to 2026-12-26 09:00 UTC** found:

| Result | Candles |
| --- | ---: |
| H1/Daily trend gate failed | 90 |
| Trend gate passed, but no matching pattern | 5 |
| Matching setup lacked minimum reward/risk to the nearest target | 1 |
| Qualifying BUY/SELL candidates under the audit assumptions | 0 |

35 candles had at least one enabled pattern before trend filtering. H1/Daily nonzero directions agreed on only six candles. Daily context was neutral on 58 and bearish on 38; H1 context was neutral on 63, bullish on 24 and bearish on nine. Candlestick recognition alone therefore did not create an eligible setup.

Method: Kraken public closed OHLC; causal pivots and closed higher-timeframe data only. Quote prices were approximated with each historical close plus/minus half the current spread. Consequently this is a **rule-frequency diagnostic**, not a profitability backtest, actual historical fills or proof that real entry prices would match these proxy quotes. The first 90 trend failures and five pattern failures do not depend on the proxy spread. The live ledger, rather than this replay, establishes that no entry message was attempted.

Run the diagnostic again with `node tools/filter-audit.mjs 96` from this directory. It never sends alerts or orders. No strategy parameter was optimized against this sample.

## Visibility improvement

The live `/health` endpoint now includes `decision_summary`: recorded candle counts, BUY/SELL candidates, entry reservations, rejection reasons and the latest five evaluations from the last 24 hours. Up to 168 evaluations are retained across restarts. Collection starts with the new version's first evaluated candle; no earlier live decisions are invented or backfilled from the proxy audit. Candles evaluated more than once are counted once. Candidate counts and reserved message counts are separate so caps/cooldowns can be distinguished from strategy rejection.

The current rules have not met the user's desire for frequent intraday signals. More frequent messages would require a separately specified and tested strategy change. Connection tests, successful infrastructure checks and zero rejected setups provide no evidence of trading profitability. This update changes visibility only; it does not relax the book gates or force a BUY/SELL alert.
