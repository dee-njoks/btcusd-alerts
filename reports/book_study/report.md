# Candlestick-book adaptation: research only

Source: user-provided The Candlestick Trading Bible. PDF pages below refer to the attached 108-page scan, not the printed footer numbers. No book text or images are redistributed.

## Book-to-code mapping

- PDF 49: H1/H4/Daily context and higher-timeframe confirmation; the text discourages noisy M5 pin/engulf scalping. H1 entries use closed Daily context; H4 uses closed Daily and Weekly context.
- PDF 57–65: pin-bar rejection with the trend at support/resistance or moving averages; next-open entry approximates entry after close. Stops are outside the wick.
- PDF 72–76: opposite-color body engulfing; pullback to 8/21 SIMPLE moving averages, not EMA. Trade in the established trend.
- PDF 83 and 99–101: require worthwhile reward/risk and a protective stop; the book does not prescribe $1 winners, ten-cent stops, guaranteed turning points or a low loss count.

## Explicit implementation assumptions (not verbatim book formulas)

- Trend proxy: SMA8 above/below SMA21 with SMA21 rising/falling over three bars. Higher-timeframe values become available only at their close. This is a mechanical approximation of discretionary market structure.
- Pin tail >= two-thirds of range and >=2x body; body <=one-third. Engulfing requires opposite colors and complete body coverage; wick coverage is not required.
- Level proxy: candle touches SMA8/21 or prior 20-bar high/low within 0.25 ATR14. Stop buffer is 0.1 ATR outside the pattern. Known 60-bar high/low approximates next resistance/support; skip if insufficient room for the target. No future swing pivots.
- $0.10 planned NET risk determines fractional BTC quantity from structure and modeled costs. $0.20 (2R reference) and $1.00 (requested 10R) targets are solved net of the same costs. Never squeeze the price stop solely to create a ten-cent stop.
- Cost assumptions: 0.10% fee and 0.05% adverse slippage each side, $1.50 full spread. Not verified historical MT5 costs. Entry next open; SL first on ambiguous bars, worse open on stop gaps; open positions close at split end.
- One position at a time; pause until next EAT day after two consecutive losses, three losing trades, or $0.30 accumulated realized losses. Gaps can exceed limits. Daily UTC alert cap 10. No broker minimum-lot, margin or stop-distance verification; micro quantities may be untradeable.

Data: immutable Bitstamp hourly snapshot, aggregated to complete bars. Scored bounds: ['2018-11-14 00:00:00+00:00', '2022-12-01 00:00:00+00:00', '2024-12-09 00:00:00+00:00', '2026-12-18 00:00:00+00:00']. 50/25/25 chronological split; 26-week context warm-up. Eight fixed configurations. Only the selected $1-target candidate sees final results; unselected final results withheld. These historical periods were seen in previous studies, so this is not a genuinely new future-market holdout.

| Candidate | Split | Trades | Win rate | PF | Net P&L | Ending $1,000 | Target-room skips |
|---|---|---:|---:|---:|---:|---:|---:|
| 1H_pin_net0.2 | train | 173 | 22.5% | 0.582 | $-5.60 | $994.40 | 417 |
| 1H_pin_net0.2 | validate | 83 | 19.3% | 0.478 | $-3.50 | $996.50 | 185 |
| 1H_pin_net1.0 | train | 8 | 0.0% | 0.000 | $-0.80 | $999.20 | 604 |
| 1H_pin_net1.0 | validate | 2 | 0.0% | 0.000 | $-0.20 | $999.80 | 290 |
| 1H_engulf_net0.2 | train | 259 | 22.0% | 0.564 | $-8.80 | $991.20 | 725 |
| 1H_engulf_net0.2 | validate | 69 | 17.4% | 0.421 | $-3.30 | $996.70 | 283 |
| 1H_engulf_net1.0 | train | 11 | 0.0% | 0.000 | $-1.10 | $998.90 | 1060 |
| 1H_engulf_net1.0 | validate | 1 | 0.0% | 0.000 | $-0.10 | $999.90 | 378 |
| 4H_pin_net0.2 | train | 31 | 22.6% | 0.583 | $-1.00 | $999.00 | 70 |
| 4H_pin_net0.2 | validate | 10 | 0.0% | 0.000 | $-1.00 | $999.00 | 36 |
| 4H_pin_net1.0 | train | 0 | 0.0% | undefined | $0.00 | $1000.00 | 106 |
| 4H_pin_net1.0 | validate | 0 | 0.0% | undefined | $0.00 | $1000.00 | 47 |
| 4H_engulf_net0.2 | train | 32 | 18.8% | 0.462 | $-1.40 | $998.60 | 103 |
| 4H_engulf_net0.2 | validate | 10 | 30.0% | 0.857 | $-0.10 | $999.90 | 43 |
| 4H_engulf_net1.0 | train | 0 | 0.0% | undefined | $0.00 | $1000.00 | 138 |
| 4H_engulf_net1.0 | validate | 1 | 0.0% | 0.000 | $-0.10 | $999.90 | 55 |
| 1H_pin_net1.0 | FINAL | 1 | 0.0% | 0.000 | $-0.10 | $999.90 | 243 |

Selection: highest minimum train/validation PF among requested $1-target candidates; tie-break validation trade count. Undefined PF is ranked as zero, not evidence of infinite profitability.

**Not enabled for live execution or Telegram trade entries.** No automatic trades were placed. The old book-independent paper module has not been silently replaced. This prototype has not established executability at a ten-cent loss cap or profitability. Inside-bar and false-breakout chapters are outside this first adaptation. Claims of profitability in the book are not empirical validation of this bot.
