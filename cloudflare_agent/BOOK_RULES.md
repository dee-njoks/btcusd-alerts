# How this agent interprets the uploaded book

Source: *The Candlestick Trading Bible*, uploaded 108-page PDF. Page references below are PDF page numbers, including covers. This is an explainable rule engine. It is not a trained predictive model and cannot reproduce every discretionary chart judgment. It has no demonstrated profitability.

| Book material | Implementation | Numerical interpretation added by developer |
| --- | --- | --- |
| Pages 49–50: higher-timeframe analysis | H1 entry with closed Daily confirmation; optional H4 with closed Daily and Weekly confirmation | Trend requires the last two confirmed swing highs and lows to move together, plus SMA8/SMA21 agreement. Mixed structure means WAIT. |
| Pages 57–65: pin bars at relevant levels | Long rejecting wick, small real body; direction follows rejecting wick, not body colour | Rejecting wick at least 2/3 of range and twice body; body at most 1/3 of range. |
| Pages 72–76: engulfing bodies, trend, support/resistance and simple moving averages | Opposite body fully engulfed by the latest closed real body; wick engulfing is unnecessary | Equal body boundaries accepted. Both candles must have nonzero, opposite-colour bodies. |
| Pages 86–92: inside bar and mother-bar breakout | Strictly contained previous bar; latest close outside mother range with trend confirmation | Wait for breakout candle close rather than a pending stop order. SL beyond mother range plus ATR buffer. |
| Pages 93–96: false inside-bar breakout (fakey) and confluence | Inside bar followed by a wick outside mother range and close back inside; rejection body points with trend | Only trend-continuation fakeys are implemented; countertrend versions are excluded. |
| Pages 62–65, 74–76: location/confluence | Pattern touches SMA8/SMA21 or confirmed swing support/resistance | Touch tolerance 0.25 ATR. Swing pivot uses 2 bars on each side and is available only after those two confirmation bars close. All available confirmed swing prices can serve as levels; no subjective level ranking. |
| Pages 83, 99–101: stop, target and reward/risk | Protective stop beyond pattern extreme; target at nearest known opposing swing level, with at least 2R available | Stop buffer 0.1 ATR. ATR is simple mean of 14 true ranges. Targets and stops remain fixed; no trailing stop or automated orders. No target invented if no opposing level exists. |

The book also discusses trendlines, Fibonacci, ranging markets, countertrend trades, and alternative retracement entries. This version does not implement those discretionary choices. It evaluates the trend/level/signal subset above. Do not describe this as following the entire book precisely.

BUY uses the current ask; SELL uses the current bid after the signal candle closes. Reject spreads over 0.15 ATR, movement from the signal close over 0.35 ATR, quotes older than 15 seconds, and signal entries over 15 minutes late. These are engineering limits, not claims from the book. A candle is never scored before closing. The oldest retention-clipped Deriv candle is discarded; internal missing candles fail closed. Weekly bars require seven complete UTC days. No artificial candles are filled in.

Signals explain the pattern and context, show proposed entry/SL/TP, and show an illustrative BTC quantity for a $100 account risking $0.10 before costs. This is not an MT5 lot size. Minimum lots, contract size, spread, fees and gaps can make that cash risk impossible. The quantity is simply `planned USD risk / abs(entry - SL)`; adjust the two example values in config. Fees are not included in this illustrative quantity.

## Exit watches added at your request

This feature is a developer interpretation rather than an assertion that the book predicts reversals. The bot watches only its most recently accepted Telegram setup, persists that watch, and sends at most one follow-up:

- On each fresh tick: BUY stop/target checks use bid; SELL checks use ask. A level notice says review closing or taking profit.
- On the next H1/H4 close: a configured opposite candle pattern plus a close beyond SMA21 against the setup, or opposite entry structure, produces a possible-reversal exit advisory.
- Entry and Daily structure both reversing also produces an exit advisory.
- After seven days the watch expires and sends a notice. This duration is configurable.

There are no simultaneous watched setups. A new entry is suppressed while the previous watch is active. The bot never checks your balance, positions or fills: exit messages apply only if you actually entered its setup. You may have closed it already. The watch ends after one exit notice attempt or cap/cooldown suppression. A network failure, downtime or daily cap can prevent a notice. Restarting preserves watches but cannot reconstruct the order of stop/target touches while offline. Never rely on these messages as guaranteed protection.

## Cloud transport settings

The Cloudflare deployment uses Kraken public BTC/USD REST data after Deriv's public WebSocket was rate-limited (HTTP 429) on scheduled cloud calls. It samples quotes each minute, rather than streaming every tick, and uses a 60-second quote-age limit instead of the desktop agent's 15-second limit. Kraken returns up to 720 closed OHLC candles plus the forming candle, which is excluded. The pattern, trend, confluence, stop and target rules above remain the same. The daily/entry data and quote all come from Kraken; no Deriv setup is evaluated for an exit using Kraken prices. Switching providers retires an existing watch. All cloud messages name their source. Broker prices, spreads and candles can differ.
