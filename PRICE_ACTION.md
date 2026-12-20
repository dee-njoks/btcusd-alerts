# User-supplied M5 price-action prototype

The cloud bot ports the signal calculations from `BTCUSD_PriceAction.mq5` into `price_action.py`. It **never executes the EA**, never loads its DemoOrders/RealOrders branches, and never sends orders. Both old researched strategies remain disabled. This separately requested prototype is explicitly **EXPERIMENTAL — PAPER ONLY** and has no verified profitability result.

## Connection and Telegram

The source is Deriv's unauthenticated **public options-market-data** WebSocket, symbol `cryBTCUSD`, verified by `active_symbols` as BTC/USD. It supplies 1,500 M5 candles plus a current tick with bid/ask. Only `active_symbols`, `ticks_history`, and `ticks` are allowlisted. The URL is fixed to the public endpoint. No account login, tokens, passwords, OTPs, positions, balances or trading methods exist in this connector.

This is a Deriv public underlying feed, **not a connection to your MT5 account or proof of identical MT5 CFD prices**. Its public bid/ask spread is checked, but your MT5 spread and contract specification can differ. Compare all levels with MT5 yourself.

The existing `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` GitHub Secrets deliver the setups to the same bot/chat already configured. WAIT decisions are logged in Actions, not sent every five minutes. Only fresh qualifying BUY/SELL paper setups can notify, with a default one-hour cooldown and the shared ten-message-per-UTC-day cap.

## Rules preserved

- M5 breakout plus follow-through, failed breakout and mechanical High 2 / Low 2; mirrored short calculations and the same strong-body/closing-location tests.
- H1 and M15 EMA20 bias from the latest 101 fully closed bars, seeded with the oldest close. EMA direction compares the latest value with three bars earlier, matching the supplied loop.
- ATR is the **arithmetic mean** of 14 true ranges **before** the signal bar, exactly as in the uploaded EA; it is not Wilder ATR.
- Initial stop is 0.2 ATR beyond the last two candles, or five candles for High 2 / Low 2. Initial target is 2R, with outward rounding to the public feed's pip precision.
- Public spread must be <=0.15 ATR. Entry must remain within 0.35 ATR of the signal close. Maximum stop distance is 4 ATR. Entry uses public ask for BUY and bid for SELL.
- Signal data and attempted delivery must be within **30 seconds** of the M5 close; stale quotes (>10 seconds) and incomplete/gapped history are rejected. Forming M5/M15/H1 bars are excluded from decisions. The forming candle cannot change an already-closed signal.

## Necessary differences from the MT5 EA

The public API cannot establish your MT5 equity, open positions, pending orders, minimum lot, margin, tick size, stop restrictions or profit-per-lot. The Python port therefore **does not claim to verify them**. It shows an illustrative $1,000 account at 0.5% risk, in BTC quantity, before fees/gaps:

`BTC quantity = example balance × risk fraction / |entry − SL|`

MT5 lots require your contract's BTC-per-lot; no lot value is guessed. Every paper message asks you to check MT5 price/spread/stop restrictions and existing positions. No SL/TP is actually placed. The hour cooldown reduces notification overlap; it cannot enforce a one-position rule in an account it cannot see.

## Free-cloud timing

GitHub runs `bot.py auto` on a five-minute cron. If it starts too late for the current 30-second window, it waits for the next five-minute boundary, then fetches fresh data. The wait is bounded (305 seconds), and jobs time out after ten minutes. Queued runs check out the latest `main` when they start, rather than stale state pinned to the event SHA. Shared concurrency and commit-before-send state prevent duplicate attempts.

This is **best-effort closed-candle evaluation**, not continuous live-tick monitoring or guaranteed low latency. GitHub can delay/drop runs; pending jobs can be replaced under concurrency. Signals can be skipped. An alert can also arrive on a phone after its printed expiry: **skip expired setups**. If a Git push fails, nothing is sent. An uncertain Telegram send is not retried.

## Controls

Edit `price_action.yml` in GitHub Mobile and commit to main. `enabled: false` stops only these setups. `paper_only` must remain true; changing it to false is rejected. Risk is capped at 2% in this illustrative sizing config; no setting creates orders. `max_signal_age_seconds` cannot exceed 30. Increase `cooldown_minutes` to reduce volume. Old RSI parameters are in a separate disabled file.

The observation alerts in `alerts.yml` remain independent: volatility/breakout watches and one-shot round-number levels continue approximately every 15 minutes. Top-level `alerts.yml.enabled: false` pauses everything. Disable **Actions → BTCUSD alerts** to stop scheduled execution.

## Quality checks and limits

Unit checks cover mirrored patterns, causal higher-timeframe aggregation, forming/future-bar exclusion, expiry, spread/chase/gap rejection, bounded waiting, deduplication, the daily cap, and rejecting account/trading requests. An invalid paper-module config disables that module for the run while preserving custom observations; it cannot enable real orders. `verify_price_action_parity.py` compiles only the uploaded pure calculation core as C++ and compares 2,014 golden/random cases against Python. This is **not MT5 compilation**, broker contract verification or a historical performance backtest. No new profitability claim is made, and the old locked research holdout is not reused to tune this prototype.

Official references: [Deriv public data workflow](https://developers.deriv.com/docs/workflows/), [ticks history](https://developers.deriv.com/docs/data/ticks-history/), [tick stream](https://developers.deriv.com/docs/data/ticks/), [MT5 API limitations](https://legacy-docs.deriv.com/docs/mt5), [GitHub schedule limitations](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).

See [release verification evidence](PRICE_ACTION_QC.md) for the actual cloud runs, results and remaining limits.
