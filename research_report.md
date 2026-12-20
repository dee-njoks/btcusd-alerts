# BTCUSD preregistered strategy research

Data: 2018-05-16 00:00:00+00:00 to 2026-12-18 00:00:00+00:00 exclusive; 75,331 contiguous hourly bars including partial edges.
Bitstamp BTCUSD spot via CryptoDataDownload, missing bars repaired from official Bitstamp API. Full 4H/Daily UTC bars only; incomplete edge bars discarded.
Split boundaries: TRAIN ends 2022-09-01 00:00:00+00:00; VALIDATE ends 2024-10-24 00:00:00+00:00; FINAL TEST ends 2026-12-18 00:00:00+00:00. About 50/25/25 by elapsed time, rounded to midnight UTC.
Processed data SHA256: `1868fec2109355dadcd164772609c9edaed5d763779210203cdd433b928391a9`. Preregistered plan SHA256: `c121c64ad7a7cfc7743722a41a19effd5c60d45cde3b9def066fa313aa8ed8d5`.

**Base variants: 30 (Donchian 6, EMA 8, momentum 8, squeeze 8). Two additional robustness variants for the chosen candidate: total 32 distinct strategy configurations.** One buy-and-hold benchmark, evaluated on each split. No 1H sweep.

**Final-test discipline:** only the single frozen candidate is simulated on final data, once. All unselected final results are WITHHELD. Reporting final-test numbers for every candidate would violate the requested untouched holdout. Yearly final numbers are aggregates of that one chosen trade ledger.

## Definitions fixed before research

- Donchian: close crossing beyond the previous N-bar high/low, N=20/40/55. EMA: 20/50 or 50/200 crosses, ATR stop 2/3; trailing stop ratchets only after close, effective next bar. Momentum: N=10/20 rate-of-change crossing +/-2%/4%. Squeeze: 20-bar bands (2 population SD), previous width in lowest 20% of previous 120/252 widths, close crossing prior band; ATR stop 2/3.
- All candidates use ATR14 initial SL and 2:1 initial target; non-EMA candidates use fixed stops. Both long and short; one position at a time; no same-open reentry after exit. Closed-bar signal, next-open fill. Stop-first when SL and TP both touch; gaps through SL fill at worse open. No bar-close trailing look-ahead.
- Costs per side: 0.10% fee plus 0.05% adverse fill slippage. Equity risk budget 1% including modeled stop costs, capped at 1x gross exposure. Smaller exposure can result; BTC spot short availability/CFD financing is not modeled. Cost/risk assumptions are configurable in research_plan.json.
- R = net P&L / initial position monetary risk including modeled stop costs. Return compounds actual trade equity; drawdown includes adverse intrabar marks and closing marks. Splits restart at $1,000 and force close at boundary. For the chosen candidate, curves are rescaled and concatenated across flat split boundaries; BOTH combined and each split maximum drawdown must be <30%. This differs from uninterrupted positions across boundaries.
- Parameters nudged jointly -20%/+20%, rounded integer periods. Robustness: PF >=1, positive average R, no more than 50% average-R decline, DD <30%, on BOTH train and validation. No final-test nudge sweep.
- Positive-year gate: at least 3 of the last 4 COMPLETE calendar years ([2022, 2023, 2024, 2025]); missing/no-trade years count as not positive. Years aggregate by entry year; split boundary trades are force-closed. Every displayed per-year value is restricted to data available to that candidate.

## Every candidate: train and validation

| Candidate | Split | Trades | Win rate | Average R | PF | Max DD | Equity return |
|---|---|---:|---:|---:|---:|---:|---:|
| donchian_4H_01 | train | 302 | 32.5% | -0.109 | 0.833 | 34.5% | -29.9% |
| donchian_4H_01 | validate | 142 | 42.3% | 0.117 | 1.186 | 9.0% | 16.6% |
| donchian_4H_01 | final | WITHHELD | — | — | — | — | — |
| donchian_4H_02 | train | 239 | 34.7% | -0.049 | 0.916 | 19.9% | -12.9% |
| donchian_4H_02 | validate | 110 | 37.3% | -0.006 | 0.978 | 11.5% | -1.5% |
| donchian_4H_02 | final | WITHHELD | — | — | — | — | — |
| donchian_4H_03 | train | 215 | 33.0% | -0.096 | 0.846 | 26.0% | -20.0% |
| donchian_4H_03 | validate | 94 | 37.2% | -0.012 | 0.968 | 11.9% | -1.9% |
| donchian_4H_03 | final | WITHHELD | — | — | — | — | — |
| ema_4H_04 | train | 165 | 31.5% | -0.051 | 0.870 | 17.8% | -8.9% |
| ema_4H_04 | validate | 77 | 35.1% | -0.056 | 0.862 | 12.0% | -4.5% |
| ema_4H_04 | final | WITHHELD | — | — | — | — | — |
| ema_4H_05 | train | 140 | 34.3% | 0.086 | 1.214 | 7.1% | 11.9% |
| ema_4H_05 | validate | 69 | 33.3% | 0.018 | 1.034 | 6.2% | 0.9% |
| ema_4H_05 | final | WITHHELD | — | — | — | — | — |
| ema_4H_06 | train | 42 | 31.0% | -0.041 | 0.897 | 7.8% | -1.9% |
| ema_4H_06 | validate | 23 | 47.8% | 0.063 | 1.148 | 5.0% | 1.3% |
| ema_4H_06 | final | WITHHELD | — | — | — | — | — |
| ema_4H_07 | train | 41 | 46.3% | 0.211 | 1.604 | 4.5% | 8.8% |
| ema_4H_07 | validate | 22 | 50.0% | 0.304 | 2.103 | 2.8% | 6.8% |
| ema_4H_07 | final | WITHHELD | — | — | — | — | — |
| momentum_4H_08 | train | 290 | 32.8% | -0.092 | 0.859 | 31.4% | -25.3% |
| momentum_4H_08 | validate | 142 | 35.2% | -0.055 | 0.902 | 19.4% | -8.5% |
| momentum_4H_08 | final | WITHHELD | — | — | — | — | — |
| momentum_4H_09 | train | 264 | 36.7% | 0.018 | 1.015 | 15.9% | 2.5% |
| momentum_4H_09 | validate | 104 | 42.3% | 0.146 | 1.248 | 11.4% | 15.4% |
| momentum_4H_09 | final | WITHHELD | — | — | — | — | — |
| momentum_4H_10 | train | 240 | 35.0% | -0.034 | 0.932 | 24.3% | -9.6% |
| momentum_4H_10 | validate | 137 | 31.4% | -0.152 | 0.753 | 28.0% | -19.7% |
| momentum_4H_10 | final | WITHHELD | — | — | — | — | — |
| momentum_4H_11 | train | 236 | 37.7% | 0.040 | 1.050 | 16.0% | 7.5% |
| momentum_4H_11 | validate | 116 | 36.2% | -0.029 | 0.941 | 15.2% | -4.2% |
| momentum_4H_11 | final | WITHHELD | — | — | — | — | — |
| squeeze_4H_12 | train | 185 | 33.5% | -0.081 | 0.867 | 24.7% | -15.2% |
| squeeze_4H_12 | validate | 93 | 34.4% | -0.128 | 0.794 | 13.4% | -11.8% |
| squeeze_4H_12 | final | WITHHELD | — | — | — | — | — |
| squeeze_4H_13 | train | 122 | 25.4% | -0.282 | 0.604 | 31.4% | -29.8% |
| squeeze_4H_13 | validate | 64 | 28.1% | -0.263 | 0.622 | 17.8% | -15.9% |
| squeeze_4H_13 | final | WITHHELD | — | — | — | — | — |
| squeeze_4H_14 | train | 174 | 33.9% | -0.070 | 0.880 | 24.5% | -12.8% |
| squeeze_4H_14 | validate | 94 | 37.2% | -0.052 | 0.903 | 11.4% | -5.5% |
| squeeze_4H_14 | final | WITHHELD | — | — | — | — | — |
| squeeze_4H_15 | train | 111 | 27.9% | -0.204 | 0.696 | 21.9% | -21.0% |
| squeeze_4H_15 | validate | 65 | 29.2% | -0.225 | 0.667 | 17.0% | -14.0% |
| squeeze_4H_15 | final | WITHHELD | — | — | — | — | — |
| donchian_24H_16 | train | 52 | 38.5% | 0.086 | 1.125 | 6.7% | 4.0% |
| donchian_24H_16 | validate | 30 | 23.3% | -0.363 | 0.516 | 11.9% | -10.5% |
| donchian_24H_16 | final | WITHHELD | — | — | — | — | — |
| donchian_24H_17 | train | 46 | 43.5% | 0.219 | 1.365 | 5.6% | 10.1% |
| donchian_24H_17 | validate | 24 | 16.7% | -0.492 | 0.380 | 11.8% | -11.3% |
| donchian_24H_17 | final | WITHHELD | — | — | — | — | — |
| donchian_24H_18 | train | 40 | 42.5% | 0.232 | 1.385 | 4.9% | 9.3% |
| donchian_24H_18 | validate | 19 | 21.1% | -0.358 | 0.512 | 8.2% | -6.7% |
| donchian_24H_18 | final | WITHHELD | — | — | — | — | — |
| ema_24H_19 | train | 21 | 47.6% | 0.376 | 2.038 | 6.2% | 8.0% |
| ema_24H_19 | validate | 13 | 15.4% | -0.253 | 0.521 | 3.9% | -3.3% |
| ema_24H_19 | final | WITHHELD | — | — | — | — | — |
| ema_24H_20 | train | 21 | 52.4% | 0.418 | 2.184 | 4.8% | 9.0% |
| ema_24H_20 | validate | 12 | 25.0% | -0.180 | 0.643 | 3.6% | -2.2% |
| ema_24H_20 | final | WITHHELD | — | — | — | — | — |
| ema_24H_21 | train | 8 | 62.5% | 0.129 | 1.523 | 3.0% | 1.0% |
| ema_24H_21 | validate | 3 | 0.0% | -0.820 | 0.000 | 2.5% | -2.4% |
| ema_24H_21 | final | WITHHELD | — | — | — | — | — |
| ema_24H_22 | train | 8 | 25.0% | 0.142 | 1.713 | 2.3% | 1.1% |
| ema_24H_22 | validate | 3 | 33.3% | -0.003 | 0.982 | 2.4% | -0.0% |
| ema_24H_22 | final | WITHHELD | — | — | — | — | — |
| momentum_24H_23 | train | 43 | 39.5% | 0.171 | 1.277 | 11.0% | 7.2% |
| momentum_24H_23 | validate | 25 | 24.0% | -0.280 | 0.595 | 12.0% | -6.9% |
| momentum_24H_23 | final | WITHHELD | — | — | — | — | — |
| momentum_24H_24 | train | 45 | 48.9% | 0.389 | 1.754 | 5.9% | 18.5% |
| momentum_24H_24 | validate | 25 | 28.0% | -0.221 | 0.674 | 9.8% | -5.6% |
| momentum_24H_24 | final | WITHHELD | — | — | — | — | — |
| momentum_24H_25 | train | 36 | 33.3% | -0.015 | 0.964 | 8.4% | -0.9% |
| momentum_24H_25 | validate | 29 | 27.6% | -0.238 | 0.666 | 11.1% | -6.9% |
| momentum_24H_25 | final | WITHHELD | — | — | — | — | — |
| momentum_24H_26 | train | 39 | 35.9% | 0.057 | 1.073 | 8.1% | 1.8% |
| momentum_24H_26 | validate | 27 | 33.3% | -0.077 | 0.873 | 8.5% | -2.3% |
| momentum_24H_26 | final | WITHHELD | — | — | — | — | — |
| squeeze_24H_27 | train | 27 | 48.1% | 0.333 | 1.602 | 5.8% | 9.1% |
| squeeze_24H_27 | validate | 14 | 21.4% | -0.337 | 0.524 | 6.6% | -4.7% |
| squeeze_24H_27 | final | WITHHELD | — | — | — | — | — |
| squeeze_24H_28 | train | 22 | 50.0% | 0.386 | 1.734 | 4.5% | 8.6% |
| squeeze_24H_28 | validate | 10 | 20.0% | -0.361 | 0.494 | 4.5% | -3.6% |
| squeeze_24H_28 | final | WITHHELD | — | — | — | — | — |
| squeeze_24H_29 | train | 22 | 59.1% | 0.636 | 2.500 | 4.8% | 14.7% |
| squeeze_24H_29 | validate | 13 | 38.5% | 0.014 | 1.010 | 6.8% | 0.1% |
| squeeze_24H_29 | final | WITHHELD | — | — | — | — | — |
| squeeze_24H_30 | train | 18 | 50.0% | 0.370 | 1.699 | 4.3% | 6.7% |
| squeeze_24H_30 | validate | 12 | 41.7% | 0.089 | 1.140 | 5.5% | 1.0% |
| squeeze_24H_30 | final | WITHHELD | — | — | — | — | — |

## Parameters and yearly results (train/validate only for unselected candidates)

| Candidate | Parameters | Year | Trades | Win rate | Avg R | Net R | Compounded trade return |
|---|---|---|---:|---:|---:|---:|---:|
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2018 | 44 | 38.6% | 0.054 | 2.37 | 2.0% |
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2019 | 64 | 26.6% | -0.276 | -17.69 | -16.6% |
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2020 | 78 | 37.2% | 0.016 | 1.22 | 0.5% |
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2021 | 75 | 28.0% | -0.210 | -15.76 | -15.1% |
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2022 | 62 | 32.3% | -0.129 | -8.01 | -8.2% |
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2023 | 64 | 43.8% | 0.155 | 9.90 | 9.8% |
| donchian_4H_01 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_01", "n": 20, "stop": 2.0}` | 2024 | 57 | 45.6% | 0.204 | 11.62 | 11.7% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2018 | 35 | 40.0% | 0.094 | 3.27 | 3.0% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2019 | 50 | 32.0% | -0.124 | -6.21 | -6.4% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2020 | 58 | 39.7% | 0.079 | 4.61 | 4.2% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2021 | 56 | 30.4% | -0.142 | -7.93 | -8.1% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2022 | 54 | 31.5% | -0.164 | -8.84 | -8.9% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2023 | 49 | 44.9% | 0.175 | 8.59 | 8.5% |
| donchian_4H_02 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_02", "n": 40, "stop": 2.0}` | 2024 | 47 | 31.9% | -0.126 | -5.91 | -6.1% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2018 | 29 | 37.9% | 0.033 | 0.96 | 0.7% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2019 | 47 | 29.8% | -0.183 | -8.62 | -8.6% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2020 | 54 | 35.2% | -0.039 | -2.12 | -2.5% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2021 | 52 | 25.0% | -0.290 | -15.10 | -14.4% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2022 | 45 | 40.0% | 0.066 | 2.99 | 2.6% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2023 | 40 | 40.0% | 0.045 | 1.79 | 1.5% |
| donchian_4H_03 | `{"family": "donchian", "hours": 4, "id": "donchian_4H_03", "n": 55, "stop": 2.0}` | 2024 | 42 | 35.7% | -0.039 | -1.63 | -2.0% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2018 | 27 | 22.2% | -0.198 | -5.35 | -5.3% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2019 | 31 | 35.5% | -0.030 | -0.94 | -1.1% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2020 | 42 | 33.3% | -0.043 | -1.81 | -2.0% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2021 | 42 | 26.2% | -0.102 | -4.27 | -4.4% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2022 | 35 | 45.7% | 0.147 | 5.13 | 5.1% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2023 | 33 | 36.4% | 0.062 | 2.04 | 1.9% |
| ema_4H_04 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_04", "slow": 50, "stop": 2.0}` | 2024 | 32 | 28.1% | -0.238 | -7.62 | -7.5% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2018 | 23 | 30.4% | 0.015 | 0.34 | 0.2% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2019 | 27 | 33.3% | 0.156 | 4.22 | 4.2% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2020 | 36 | 30.6% | -0.006 | -0.21 | -0.4% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2021 | 32 | 40.6% | 0.123 | 3.92 | 3.8% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2022 | 34 | 29.4% | 0.011 | 0.39 | 0.2% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2023 | 30 | 40.0% | 0.121 | 3.63 | 3.6% |
| ema_4H_05 | `{"family": "ema", "fast": 20, "hours": 4, "id": "ema_4H_05", "slow": 50, "stop": 3.0}` | 2024 | 27 | 33.3% | 0.036 | 0.96 | 0.8% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2018 | 4 | 25.0% | -0.011 | -0.04 | -0.1% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2019 | 10 | 40.0% | 0.116 | 1.16 | 1.1% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2020 | 9 | 33.3% | 0.186 | 1.67 | 1.6% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2021 | 9 | 33.3% | 0.041 | 0.37 | 0.3% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2022 | 14 | 21.4% | -0.504 | -7.05 | -6.8% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2023 | 9 | 66.7% | 0.434 | 3.90 | 3.9% |
| ema_4H_06 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_06", "slow": 200, "stop": 2.0}` | 2024 | 10 | 40.0% | -0.030 | -0.30 | -0.3% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2018 | 4 | 75.0% | 0.914 | 3.66 | 3.7% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2019 | 10 | 60.0% | 0.275 | 2.75 | 2.7% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2020 | 9 | 22.2% | -0.006 | -0.05 | -0.1% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2021 | 8 | 62.5% | 0.319 | 2.55 | 2.5% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2022 | 14 | 21.4% | -0.194 | -2.72 | -2.7% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2023 | 8 | 50.0% | 0.532 | 4.25 | 4.3% |
| ema_4H_07 | `{"family": "ema", "fast": 50, "hours": 4, "id": "ema_4H_07", "slow": 200, "stop": 3.0}` | 2024 | 10 | 70.0% | 0.492 | 4.92 | 5.0% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2018 | 41 | 39.0% | 0.067 | 2.74 | 2.4% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2019 | 63 | 33.3% | -0.088 | -5.55 | -5.9% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2020 | 75 | 30.7% | -0.160 | -12.02 | -11.9% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2021 | 69 | 34.8% | -0.016 | -1.13 | -1.7% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2022 | 57 | 24.6% | -0.308 | -17.56 | -16.5% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2023 | 69 | 36.2% | -0.046 | -3.19 | -3.7% |
| momentum_4H_08 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_08", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2024 | 58 | 37.9% | 0.038 | 2.18 | 1.7% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2018 | 42 | 33.3% | -0.076 | -3.19 | -3.5% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2019 | 49 | 40.8% | 0.137 | 6.69 | 6.4% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2020 | 64 | 34.4% | -0.054 | -3.45 | -3.9% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2021 | 77 | 35.1% | -0.006 | -0.45 | -1.1% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2022 | 44 | 38.6% | 0.030 | 1.32 | 0.9% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2023 | 47 | 40.4% | 0.090 | 4.22 | 3.9% |
| momentum_4H_09 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_09", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2024 | 45 | 48.9% | 0.331 | 14.88 | 15.5% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2018 | 36 | 36.1% | -0.017 | -0.62 | -0.9% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2019 | 59 | 30.5% | -0.172 | -10.16 | -10.1% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2020 | 59 | 33.9% | -0.065 | -3.84 | -4.3% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2021 | 54 | 31.5% | -0.114 | -6.15 | -6.4% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2022 | 52 | 38.5% | 0.067 | 3.46 | 3.0% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2023 | 59 | 27.1% | -0.287 | -16.94 | -15.9% |
| momentum_4H_10 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_10", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2024 | 58 | 39.7% | 0.093 | 5.38 | 5.0% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2018 | 34 | 38.2% | 0.058 | 1.98 | 1.7% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2019 | 54 | 37.0% | 0.027 | 1.44 | 1.0% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2020 | 67 | 32.8% | -0.100 | -6.70 | -7.0% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2021 | 53 | 37.7% | 0.063 | 3.32 | 2.9% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2022 | 41 | 36.6% | -0.022 | -0.91 | -1.3% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2023 | 46 | 43.5% | 0.151 | 6.94 | 6.8% |
| momentum_4H_11 | `{"family": "momentum", "hours": 4, "id": "momentum_4H_11", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2024 | 57 | 36.8% | -0.001 | -0.03 | -0.5% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2018 | 23 | 43.5% | 0.182 | 4.19 | 4.1% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2019 | 42 | 28.6% | -0.236 | -9.89 | -9.7% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2020 | 39 | 28.2% | -0.238 | -9.30 | -9.2% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2021 | 55 | 38.2% | 0.068 | 3.75 | 3.3% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2022 | 43 | 27.9% | -0.245 | -10.55 | -10.3% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2023 | 50 | 38.0% | -0.036 | -1.82 | -2.2% |
| squeeze_4H_12 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_12", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2024 | 26 | 34.6% | -0.123 | -3.20 | -3.3% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2018 | 15 | 26.7% | -0.252 | -3.78 | -3.8% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2019 | 32 | 21.9% | -0.387 | -12.39 | -11.9% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2020 | 26 | 26.9% | -0.244 | -6.34 | -6.3% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2021 | 32 | 25.0% | -0.286 | -9.16 | -9.0% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2022 | 28 | 25.0% | -0.296 | -8.28 | -8.1% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2023 | 33 | 30.3% | -0.192 | -6.34 | -6.4% |
| squeeze_4H_13 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_13", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2024 | 20 | 30.0% | -0.249 | -4.98 | -5.0% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2018 | 18 | 38.9% | 0.047 | 0.85 | 0.7% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2019 | 40 | 27.5% | -0.264 | -10.56 | -10.3% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2020 | 39 | 30.8% | -0.165 | -6.45 | -6.5% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2021 | 49 | 42.9% | 0.198 | 9.68 | 9.6% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2022 | 48 | 27.1% | -0.275 | -13.20 | -12.7% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2023 | 43 | 39.5% | -0.004 | -0.17 | -0.5% |
| squeeze_4H_14 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_14", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2024 | 31 | 41.9% | 0.088 | 2.72 | 2.5% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2018 | 13 | 15.4% | -0.562 | -7.31 | -7.1% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2019 | 29 | 24.1% | -0.325 | -9.43 | -9.2% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2020 | 19 | 36.8% | 0.042 | 0.80 | 0.6% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2021 | 30 | 33.3% | -0.046 | -1.39 | -1.7% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2022 | 34 | 20.6% | -0.412 | -14.02 | -13.3% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2023 | 28 | 32.1% | -0.134 | -3.76 | -3.9% |
| squeeze_4H_15 | `{"family": "squeeze", "hours": 4, "id": "squeeze_4H_15", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2024 | 23 | 34.8% | -0.092 | -2.12 | -2.3% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2018 | 5 | 40.0% | 0.166 | 0.83 | 0.8% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2019 | 12 | 25.0% | -0.276 | -3.31 | -3.4% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2020 | 18 | 50.0% | 0.444 | 8.00 | 8.1% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2021 | 11 | 27.3% | -0.203 | -2.24 | -2.3% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2022 | 10 | 30.0% | -0.282 | -2.82 | -2.8% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2023 | 10 | 30.0% | -0.139 | -1.39 | -1.5% |
| donchian_24H_16 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_16", "n": 20, "stop": 2.0}` | 2024 | 16 | 25.0% | -0.343 | -5.49 | -5.5% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2018 | 4 | 50.0% | 0.441 | 1.76 | 1.7% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2019 | 9 | 33.3% | -0.039 | -0.35 | -0.4% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2020 | 17 | 52.9% | 0.530 | 9.00 | 9.2% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2021 | 10 | 30.0% | -0.124 | -1.24 | -1.3% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2022 | 9 | 33.3% | -0.235 | -2.12 | -2.2% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2023 | 10 | 30.0% | -0.151 | -1.51 | -1.6% |
| donchian_24H_17 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_17", "n": 40, "stop": 2.0}` | 2024 | 11 | 9.1% | -0.662 | -7.29 | -7.1% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2018 | 4 | 50.0% | 0.441 | 1.76 | 1.7% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2019 | 9 | 33.3% | -0.039 | -0.35 | -0.4% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2020 | 14 | 50.0% | 0.445 | 6.24 | 6.3% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2021 | 9 | 33.3% | -0.025 | -0.22 | -0.3% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2022 | 6 | 33.3% | -0.023 | -0.14 | -0.2% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2023 | 9 | 33.3% | -0.057 | -0.51 | -0.6% |
| donchian_24H_18 | `{"family": "donchian", "hours": 24, "id": "donchian_24H_18", "n": 55, "stop": 2.0}` | 2024 | 8 | 12.5% | -0.536 | -4.29 | -4.2% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2018 | 4 | 0.0% | -0.588 | -2.35 | -2.3% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2019 | 3 | 0.0% | -0.933 | -2.80 | -2.8% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2020 | 5 | 80.0% | 0.999 | 4.99 | 5.1% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2021 | 5 | 80.0% | 1.382 | 6.91 | 7.1% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2022 | 6 | 33.3% | -0.037 | -0.22 | -0.3% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2023 | 5 | 20.0% | -0.080 | -0.40 | -0.4% |
| ema_24H_19 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_19", "slow": 50, "stop": 2.0}` | 2024 | 6 | 16.7% | -0.253 | -1.52 | -1.5% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2018 | 4 | 0.0% | -0.634 | -2.53 | -2.5% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2019 | 3 | 33.3% | -0.457 | -1.37 | -1.4% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2020 | 5 | 80.0% | 1.389 | 6.94 | 7.1% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2021 | 5 | 80.0% | 0.991 | 4.95 | 5.0% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2022 | 6 | 33.3% | -0.094 | -0.57 | -0.6% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2023 | 5 | 40.0% | 0.487 | 2.43 | 2.4% |
| ema_24H_20 | `{"family": "ema", "fast": 20, "hours": 24, "id": "ema_24H_20", "slow": 50, "stop": 3.0}` | 2024 | 5 | 20.0% | -0.647 | -3.23 | -3.2% |
| ema_24H_21 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_21", "slow": 200, "stop": 2.0}` | 2019 | 2 | 50.0% | 0.689 | 1.38 | 1.4% |
| ema_24H_21 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_21", "slow": 200, "stop": 2.0}` | 2020 | 3 | 33.3% | -0.332 | -1.00 | -1.0% |
| ema_24H_21 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_21", "slow": 200, "stop": 2.0}` | 2021 | 2 | 100.0% | 0.119 | 0.24 | 0.2% |
| ema_24H_21 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_21", "slow": 200, "stop": 2.0}` | 2022 | 1 | 100.0% | 0.415 | 0.42 | 0.4% |
| ema_24H_21 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_21", "slow": 200, "stop": 2.0}` | 2023 | 3 | 0.0% | -0.820 | -2.46 | -2.4% |
| ema_24H_22 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_22", "slow": 200, "stop": 3.0}` | 2019 | 2 | 50.0% | 0.849 | 1.70 | 1.7% |
| ema_24H_22 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_22", "slow": 200, "stop": 3.0}` | 2020 | 3 | 33.3% | -0.070 | -0.21 | -0.2% |
| ema_24H_22 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_22", "slow": 200, "stop": 3.0}` | 2021 | 2 | 0.0% | -0.154 | -0.31 | -0.3% |
| ema_24H_22 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_22", "slow": 200, "stop": 3.0}` | 2022 | 1 | 0.0% | -0.048 | -0.05 | -0.0% |
| ema_24H_22 | `{"family": "ema", "fast": 50, "hours": 24, "id": "ema_24H_22", "slow": 200, "stop": 3.0}` | 2023 | 3 | 33.3% | -0.003 | -0.01 | -0.0% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2018 | 7 | 42.9% | 0.244 | 1.71 | 1.6% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2019 | 8 | 50.0% | 0.459 | 3.67 | 3.6% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2020 | 11 | 27.3% | -0.199 | -2.18 | -2.3% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2021 | 12 | 25.0% | -0.268 | -3.21 | -3.3% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2022 | 9 | 44.4% | 0.375 | 3.37 | 3.3% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2023 | 15 | 26.7% | -0.238 | -3.58 | -3.6% |
| momentum_24H_23 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_23", "n": 10, "stop": 2.0, "threshold": 0.02}` | 2024 | 6 | 33.3% | 0.095 | 0.57 | 0.5% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2018 | 6 | 33.3% | -0.039 | -0.24 | -0.3% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2019 | 9 | 55.6% | 0.614 | 5.53 | 5.6% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2020 | 11 | 54.5% | 0.588 | 6.46 | 6.5% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2021 | 13 | 30.8% | -0.097 | -1.27 | -1.4% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2022 | 10 | 50.0% | 0.300 | 3.00 | 2.9% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2023 | 14 | 28.6% | -0.186 | -2.61 | -2.7% |
| momentum_24H_24 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_24", "n": 10, "stop": 2.0, "threshold": 0.04}` | 2024 | 7 | 42.9% | 0.156 | 1.09 | 1.0% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2018 | 3 | 66.7% | 0.942 | 2.83 | 2.8% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2019 | 10 | 30.0% | -0.128 | -1.28 | -1.4% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2020 | 6 | 33.3% | -0.021 | -0.13 | -0.2% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2021 | 9 | 33.3% | -0.024 | -0.21 | -0.3% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2022 | 11 | 36.4% | 0.097 | 1.06 | 1.0% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2023 | 15 | 26.7% | -0.236 | -3.54 | -3.6% |
| momentum_24H_25 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_25", "n": 20, "stop": 2.0, "threshold": 0.02}` | 2024 | 11 | 18.2% | -0.560 | -6.16 | -6.0% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2018 | 5 | 60.0% | 0.733 | 3.66 | 3.7% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2019 | 9 | 22.2% | -0.356 | -3.20 | -3.2% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2020 | 9 | 55.6% | 0.623 | 5.61 | 5.6% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2021 | 9 | 22.2% | -0.348 | -3.13 | -3.1% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2022 | 11 | 36.4% | 0.094 | 1.03 | 0.9% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2023 | 12 | 41.7% | 0.188 | 2.26 | 2.2% |
| momentum_24H_26 | `{"family": "momentum", "hours": 24, "id": "momentum_24H_26", "n": 20, "stop": 2.0, "threshold": 0.04}` | 2024 | 11 | 18.2% | -0.555 | -6.10 | -6.0% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2018 | 3 | 33.3% | -0.048 | -0.14 | -0.2% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2019 | 6 | 66.7% | 0.919 | 5.51 | 5.6% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2020 | 7 | 57.1% | 0.646 | 4.52 | 4.5% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2021 | 7 | 28.6% | -0.163 | -1.14 | -1.2% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2022 | 7 | 28.6% | -0.394 | -2.76 | -2.8% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2023 | 6 | 33.3% | -0.073 | -0.44 | -0.5% |
| squeeze_24H_27 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_27", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2024 | 5 | 20.0% | -0.255 | -1.28 | -1.3% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2018 | 3 | 33.3% | -0.033 | -0.10 | -0.1% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2019 | 5 | 60.0% | 0.747 | 3.73 | 3.7% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2020 | 3 | 100.0% | 1.942 | 5.83 | 5.9% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2021 | 7 | 28.6% | -0.156 | -1.09 | -1.2% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2022 | 6 | 33.3% | -0.311 | -1.86 | -1.9% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2023 | 6 | 33.3% | -0.060 | -0.36 | -0.4% |
| squeeze_24H_28 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_28", "lookback": 120, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2024 | 2 | 0.0% | -0.625 | -1.25 | -1.2% |
| squeeze_24H_29 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_29", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2019 | 5 | 60.0% | 0.721 | 3.61 | 3.6% |
| squeeze_24H_29 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_29", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2020 | 6 | 66.7% | 0.920 | 5.52 | 5.6% |
| squeeze_24H_29 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_29", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2021 | 6 | 33.3% | -0.024 | -0.14 | -0.2% |
| squeeze_24H_29 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_29", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2022 | 8 | 50.0% | 0.250 | 2.00 | 1.9% |
| squeeze_24H_29 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_29", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2023 | 8 | 37.5% | 0.047 | 0.38 | 0.3% |
| squeeze_24H_29 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_29", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 2.0}` | 2024 | 2 | 100.0% | 1.403 | 2.81 | 2.8% |
| squeeze_24H_30 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_30", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2019 | 5 | 60.0% | 0.747 | 3.73 | 3.7% |
| squeeze_24H_30 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_30", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2020 | 4 | 50.0% | 0.471 | 1.88 | 1.9% |
| squeeze_24H_30 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_30", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2021 | 6 | 33.3% | -0.016 | -0.10 | -0.2% |
| squeeze_24H_30 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_30", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2022 | 5 | 40.0% | -0.173 | -0.86 | -0.9% |
| squeeze_24H_30 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_30", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2023 | 8 | 37.5% | 0.065 | 0.52 | 0.4% |
| squeeze_24H_30 | `{"family": "squeeze", "hours": 24, "id": "squeeze_24H_30", "lookback": 252, "n": 20, "quantile": 0.2, "stop": 3.0}` | 2024 | 2 | 100.0% | 1.272 | 2.54 | 2.6% |

## Frozen candidate and final test

Chosen: **ema_4H_07**, using only the highest minimum train/validate PF (tie-break: validation average R then ID). This is a ranking rule, not proof of an edge.

| Candidate | Split | Trades | Win rate | Average R | PF | Max DD | Equity return |
|---|---|---:|---:|---:|---:|---:|---:|
| ema_4H_07 | final ONCE | 25 | 32.0% | -0.096 | 0.710 | 5.7% | -2.4% |

| Criterion | Pass? |
|---|---|
| total_trades | FAIL |
| final_trades | FAIL |
| train_pf | PASS |
| validate_pf | PASS |
| final_pf | FAIL |
| positive_years | PASS |
| drawdown | PASS |
| robustness | FAIL |

Combined drawdown with flat split boundaries: 5.7%.

| Nudge | Split | Trades | Win rate | Average R | PF | Max DD | Equity return |
|---|---|---:|---:|---:|---:|---:|---:|
| 0.8 | train | 54 | 29.6% | -0.048 | 0.886 | 8.2% | -2.8% |
| 0.8 | validate | 33 | 45.5% | 0.310 | 1.891 | 3.2% | 10.5% |
| 1.2 | train | 33 | 39.4% | 0.229 | 1.703 | 2.7% | 7.7% |
| 1.2 | validate | 19 | 47.4% | 0.293 | 2.131 | 2.9% | 5.6% |

## Chosen candidate: all available years

| Year | Trades | Win rate | Average R | Net R | Equity return |
|---|---:|---:|---:|---:|---:|
| 2018 | 4 | 75.0% | 0.914 | 3.66 | 3.7% |
| 2019 | 10 | 60.0% | 0.275 | 2.75 | 2.7% |
| 2020 | 9 | 22.2% | -0.006 | -0.05 | -0.1% |
| 2021 | 8 | 62.5% | 0.319 | 2.55 | 2.5% |
| 2022 | 14 | 21.4% | -0.194 | -2.72 | -2.7% |
| 2023 | 8 | 50.0% | 0.532 | 4.25 | 4.3% |
| 2024 | 11 | 63.6% | 0.392 | 4.31 | 4.3% |
| 2025 | 12 | 50.0% | 0.181 | 2.18 | 2.2% |
| 2026 | 12 | 16.7% | -0.331 | -3.97 | -3.9% |

## Buy-and-hold comparison

| Split | Strategy return | Buy-and-hold return | Buy-and-hold max DD | Winner on return |
|---|---:|---:|---:|---|
| train | 8.8% | 136.0% | 74.1% | Buy-and-hold |
| validate | 6.8% | 231.2% | 32.3% | Buy-and-hold |
| final | -2.4% | -33.0% | 67.3% | Strategy |

Buy-and-hold invests all starting equity, with entry/exit costs and no stop; candidate exposure is risk-sized and often below 100%. Benchmark R uses initial capital rather than an unavailable stop risk, so it is not comparable to strategy trade R; its one-trade PF/win rate are not evidence of repeatability.

**NO strategy qualified. No buy/sell strategy alerts are enabled. The RSI pullback remains preserved but disabled.**

## Limitations and reproducibility

This is one venue and one chronological split. Nonselected candidates are not proven failures on final data; they remain unqualified because they were not selected/tested there. Small samples and selection bias remain. No spread history, funding, swap, taxes, short borrow, liquidations, missed cloud runs or discretionary manual executions are modeled. Public spot prices differ from Deriv CFDs. Portfolio leverage is conservatively capped, but gaps can exceed the planned 1% risk.

Run `python research.py screen`, commit reports/research/screen.json, then run `python research.py final` ONCE. A sealed final.json is reused for rendering; the program refuses to rescreen this experiment. To audit, inspect the data/code/plan hashes and frozen selection commit. Historical data is not redistributed; CryptoDataDownload retains its CC BY-NC-SA data licence.

## Qualification status for every candidate

| Candidate | Train PF >=1.3 | Validate PF >=1.3 | Train/validate DD <30% | Final | Qualification |
|---|---|---|---|---|---|
| donchian_4H_01 | FAIL | FAIL | FAIL | WITHHELD | FAIL pre-test gates |
| donchian_4H_02 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| donchian_4H_03 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_4H_04 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_4H_05 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_4H_06 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_4H_07 | PASS | PASS | PASS | Tested ONCE | FAIL |
| momentum_4H_08 | FAIL | FAIL | FAIL | WITHHELD | FAIL pre-test gates |
| momentum_4H_09 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| momentum_4H_10 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| momentum_4H_11 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_4H_12 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_4H_13 | FAIL | FAIL | FAIL | WITHHELD | FAIL pre-test gates |
| squeeze_4H_14 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_4H_15 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| donchian_24H_16 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| donchian_24H_17 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| donchian_24H_18 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_24H_19 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_24H_20 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_24H_21 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| ema_24H_22 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| momentum_24H_23 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| momentum_24H_24 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| momentum_24H_25 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| momentum_24H_26 | FAIL | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_24H_27 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_24H_28 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_24H_29 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |
| squeeze_24H_30 | PASS | FAIL | PASS | WITHHELD | FAIL pre-test gates |

Chosen candidate total trades: **88** (minimum 100); final trades: **25** (minimum 30).
Exactly **32 distinct strategy configurations plus one buy-and-hold benchmark = 33 configurations**. Repeated split evaluations do not count as new parameter variants.
Audit trail: preregistered engine/plan commit `a8cf831`; frozen selection committed in `a93e727` before final evaluation. No final-driven threshold or candidate changes followed.

Deployment note: the separately user-supplied MQL5 price-action prototype is outside this frozen research cohort. Its experimental paper-only alerts do not constitute a pass of these criteria or a new profitability result. Earlier RSI/research candidates remain disabled.

Reproducibility: the upstream download changed after this study. `research_inputs/bitstamp_frozen.csv.gz` preserves the exact original processed input, including repaired gaps, under the previously committed data hash. Audit checks that immutable snapshot; no final strategy simulation was repeated. Snapshot licence and attribution are in `research_inputs/README.md`.
