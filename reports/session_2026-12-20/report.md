# BTCUSD price-action replay: 2026-12-20, 00:00–07:00 EAT

UTC window: 2026-12-19 21:00:00+00:00 to 2026-12-20 04:00:00+00:00. Starting account balance $1,000; configured risk 0.5% of current equity per entry before costs (initial risk $5).

**Hypothetical public-feed replay, not actual Deriv MT5 account profit.** The module was enabled after this morning window; no historical trades are claimed to have been sent or placed.

Uses all 84 M5 bars and earlier H1/M15 warm-up. The same `price_action.decide` rules run at each next-bar open, using only earlier closed candles. The configured 60-minute alert cooldown applies. One manually held position at a time; alerts while a position is open consume alert cooldown but do not open another position. Only new session entries are modeled; the account starts flat.

Historical public candles are quote OHLC, not historical bid/ask. A constant **$1.50 full spread is ASSUMED**, not measured for this session or verified for MT5. Entries use next open +/- half spread. Exits use the executable side, stop-first if both SL/TP touch, adverse open for gaps. Unclosed positions are flattened at 07:00 EAT. Intrabar exit times are unknown; the table labels the containing candle end.

| Scenario | Trades | Wins / losses | Net P&L | Return | Ending balance |
|---|---:|---:|---:|---:|---:|
| No extra fees/slippage; modeled $1.50 spread | 0 | 0 / 0 | $0.00 | 0.00% | $1000.00 |
| Cost stress: 0.10% fee + 0.05% slippage per side | 0 | 0 / 0 | $0.00 | 0.00% | $1000.00 |

## No extra fees/slippage; modeled $1.50 spread

Eligible alerts: 0; raw setups: 0; skipped while position open: 0. Modeled commission $0.00; slippage $0.00. Peak notional/equity: 0.00x.

| Entry EAT | Direction | Pattern | Filled entry | SL | TP | Result | P&L |
|---|---|---|---:|---:|---:|---|---:|

## Cost stress: 0.10% fee + 0.05% slippage per side

Eligible alerts: 0; raw setups: 0; skipped while position open: 0. Modeled commission $0.00; slippage $0.00. Peak notional/equity: 0.00x.

| Entry EAT | Direction | Pattern | Filled entry | SL | TP | Result | P&L |
|---|---|---|---:|---:|---:|---|---:|

## Limits

- No parameter tuning was performed on this window. Historical bid/ask, actual commission, swaps, broker minimum lot, stop restrictions, leverage/margin eligibility and manual execution delays are unknown. A wider spread can suppress signals entirely via the 0.15 ATR filter. The cost stress is an assumption, not an assertion of Deriv charges.
- Position quantities follow the existing 0.5% risk formula and may require leveraged CFD exposure. No historical margin check is possible without account/contract data. Fees, slippage and gaps can make losses exceed the nominal $5 initial risk.
- This assumes every eligible fresh close was evaluated and the full daily message allowance was available. Actual GitHub delays, missed runs, earlier-day cooldown/positions and other alert types can change which entries occur. The seven-hour sample cannot establish profitability.
- Download SHA256: `527ac707be8de7f023dc34c40c88ff6412f3b9fde7a4f7bed8129bda4607dd23`. Cached raw download is in ignored `data\intraday_2026-12-20_deriv_m5.json`. The frozen earlier research study is unchanged; these are separate user-requested session results.
