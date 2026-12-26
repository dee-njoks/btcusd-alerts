# M5 paper pattern-watch mode — 2026-12-26

The user requested faster notifications after seven live M15 evaluations produced no setup: six failed M15/H1 trend confirmation and one lacked a matching pattern. The data/Telegram system was healthy. This update adds a separate **observational paper mode** rather than representing frequent notifications as profitable trade recommendations.

Active preset: `pattern-watch.json`, copied to `config.json`. Previous `intraday-paper.json` (M15/H1) and `book-strict.json` (H1/Daily) remain available.

- Scan closed M5 candles every minute, with a two-minute freshness window after close.
- Recognize the existing pin, engulfing-body, inside-bar breakout or fakey patterns. Reject conflicting directions.
- Require proximity to SMA8/SMA21 or a confirmed intraday level. Keep fresh bid/ask, spread, movement and stop-distance guards.
- H1 trend is displayed as context. Agreement is no longer required for a **pattern observation**, so a countertrend candle can be reported honestly as such.
- Show BUY-pattern/SELL-pattern direction with **hypothetical** entry, SL and 2R target. Every notification says PAPER PATTERN WATCH ONLY, that a short cost simulation lost money, and that it is not a confirmed trade recommendation.
- Preserve one watched paper setup, a 15-minute entry cooldown and a two-hour watch expiry. Distinct setup exits are no longer suppressed by a previous setup's exit cooldown; each remains deduplicated. All message attempts still share the ten-per-UTC-day cap.
- Never replay expired observations or generate a BUY/SELL direction just to prove delivery. A separate TEST ONLY notice confirms the connection.

## Diagnostic results and limitations

One fixed observation profile, no parameter search, was replayed over 619 eligible M5 candle closes from **2026-12-24 08:35 UTC to 2026-12-26 12:15 UTC**. It recognized **183 qualifying pattern observations** before position/cooldown/execution filtering. This is a much higher observation frequency, not evidence of investment performance.

If treated hypothetically as entries under the same cost model, the replay closed 53 modeled trades, with 30.2% wins, -1.130 average R, 0.146 R-based profit factor and **$86.62 realized balance from $100**, with no open position at the end. Maximum realized-equity drawdown was 13.41%. **The modeled trading result was a loss.** This is why these messages are observations for paper study, not a recommended funded strategy.

Assumptions: next-open quotes use the current spread fraction as a proxy; 0.05% execution slippage and 0.1% fee per side; up to 1% planned risk with 1x notional cap; SL first if stop and target are both touched; adverse gap-through-stop fills. The model omits broker minimum lots, CFD funding/borrow and live reversal-advisory exits. The sample is very short and has no train/validation/holdout split or demonstrated robustness. See `pattern-watch-replay.json`. M15's previous replay remains separate.

Actual delivery frequency can be far below the raw pattern count because the bot tracks only one setup, respects entry cooldowns, rejects moved/stale prices and stops at the daily cap. Neither this frequency diagnostic nor successful software checks establish profitability or guarantee a message at every M5 close.

Functional verification: 39 test groups passed, including existing strict-model comparisons, M15 safeguards, both M5 pattern directions, opposing H1 context, forming-bar exclusion, expired/stale rejection, deduplication, shared budget, independent exits and emulated D1 state. These are software checks, not a profitable-strategy qualification.

Deployment: Cloudflare version `ba32fd67-d9dc-4680-868e-6b7ff0238606` was activated with `pattern_watch`/M5. Telegram accepted the separate TEST ONLY message at **2026-12-26 12:17:35 UTC (15:17:35 EAT)**. The prior presets remain available. No historical BUY-pattern/SELL-pattern observation was replayed to force immediate delivery.
