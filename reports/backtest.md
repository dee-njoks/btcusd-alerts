# BTCUSD backtest report

Generated: 2026-12-18T09:21:59.498876+00:00
Evaluation: 2024-12-18 01:00:00+00:00 through 2026-12-18 01:00:00+00:00 (exclusive). Training/test split: 2025-12-18 01:00:00+00:00.
Source: [Bitstamp BTCUSD hourly via CryptoDataDownload](https://www.cryptodatadownload.com/cdd/Bitstamp_BTCUSD_1h.csv).
Raw-file SHA256: `40c19f6cf26837178c570b87b22d1b41c8fbdf755ccf7c152e1a740c0eb1cfea`.
Processed hourly input SHA256 (includes repairs): `04a865890e00ea9b2ad53d43fc45607809a2fa420b635fa03484de50f41397d2`.
Rows including warm-up: 18,720; original gaps: 3; candles repaired from official Bitstamp API: 204; remaining gaps: 0. Data is spot BTC/USD, not Deriv CFD quotes.

## Baseline and years

| Period / variant | Trades | Win rate | Avg net R | Profit factor | Max MTM drawdown | Net R |
|---|---:|---:|---:|---:|---:|---:|
| Full baseline | 142 | 31.0% | -0.343 | 0.604 | 55.61% | -48.65 |
| 2024 | 3 | 33.3% | -0.454 | 0.421 | 2.67% | -1.36 |
| 2025 | 72 | 33.3% | -0.249 | 0.700 | 23.23% | -17.96 |
| 2026 | 67 | 29.9% | -0.406 | 0.544 | 33.52% | -27.19 |

Yearly simulations close positions at each year boundary, so their totals can differ from the continuous full run.

## Training-only variant selection

| Period / variant | Trades | Win rate | Avg net R | Profit factor | Max MTM drawdown | Net R |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 72 | 33.3% | -0.264 | 0.681 | 22.19% | -18.97 |
| RSI_30_40_70_60 | 21 | 38.1% | -0.168 | 0.783 | 8.11% | -3.52 |
| ATR_2 | 72 | 36.1% | -0.121 | 0.839 | 16.84% | -8.74 |
| 4H | 24 | 37.5% | 0.021 | 1.030 | 7.78% | 0.50 |

Chosen research candidate: **4H**, highest training average net R among variants with at least 20 trades. Four candidates were specified before selection. Holdout was not used to tune thresholds.

| Period / variant | Trades | Win rate | Avg net R | Profit factor | Max MTM drawdown | Net R |
|---|---:|---:|---:|---:|---:|---:|
| Chosen candidate: untouched second half | 21 | 28.6% | -0.254 | 0.682 | 10.12% | -5.33 |
| Baseline: untouched second half | 70 | 30.0% | -0.399 | 0.551 | 34.59% | -27.93 |

**The baseline does not demonstrate a consistent edge after modeled costs. Do not describe it as profitable.**
**The training-selected variant also fails to show positive holdout expectancy. No variant is promoted to live trading.**
The config retains the requested baseline. Scheduled research alerts are enabled after confirmed phone delivery; no trades are placed. Test notifications remain available.

## Execution, sizing and limitations

- EMA200 uses SMA seed, then standard EMA. RSI14 and ATR14 use SMA-seeded Wilder smoothing. Signals use only closed bars; extremes are in the preceding five bars, excluding the crossover bar.
- Entry on the next hourly open (a feasible proxy for the previous close); fixed SL/TP from the signal close. Favorable gaps beyond 0.3 ATR or gaps past SL are skipped. Same-bar ambiguity always hits SL first; stop gaps use the worse open.
- Costs: 10 basis points per side (20 bps round trip) as a spread, fee and slippage proxy. Not a verified Deriv spread. No financing/swap costs; stress test costs before use.
- Each signal is simulated independently, including overlapping positions, matching the alert stream. Fixed $10 nominal risk per trade on a $1,000 starting account; no compounding, leverage, margin constraints, or portfolio risk cap.
- Average R and profit factor include both-side costs and period-end exits. Win means positive net result. R denominator is the original 1.5 ATR stop distance (variant-specific).
- Drawdown uses aggregate hourly close mark-to-market equity, including costs and overlapping trades. Intrahour drawdown can be worse. Yearly results restart at $1,000.
- Delayed manual fills, phone delivery failures, live spot-source differences, Deriv CFD basis/spread and discretionary skips are not reproduced. No backtest proves profitability.
- 4H bars require four complete hourly bars. Each split closes open positions and begins flat; indicators use earlier data causally. A single chronological split does not establish statistical significance.

## Reproduce

`python backtest.py` downloads the file if absent and writes this report, results JSON and individual baseline trades. The download can change; use the recorded SHA256 to identify this run. Market data retains its provider licence (CC BY-NC-SA); it is not covered by the code MIT licence.
