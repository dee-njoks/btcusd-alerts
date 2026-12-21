# Looser M5 reversal study

Deriv public cryBTCUSD: 2026-10-26 18:25:00+00:00 to 2026-12-21 07:40:00+00:00; 15,987 M5 bars; 3 missing-data intervals.
Train: 2026-10-28 12:05:00+00:00 to 2026-11-24 09:50:00+00:00; validation to 2026-12-07 20:45:00+00:00; final to 2026-12-21 07:40:00+00:00. Six fixed variants; no optimizing the two example timestamps. Only one selected candidate evaluated on final; the invalidated preliminary run and corrected rerun are disclosed below.

These are attempts to confirm a reversal near an already-observed recent extreme, not predictions of the eventual absolute high/low.

Rejection: 20-bar prior high/low, within 0.25/0.5 ATR; body >=20% of range, closing in the upper/lower 40%, with bullish/bearish close and previous-close confirmation. Each band tested with M15 EMA20 alignment or no trend filter. RSI: cross above 35/40 or below 65/60 with candle direction; no H1 gate.

Entry: next M5 open. Fixed 1.5 ATR stop, 2R target, 0.5% equity risk before costs, one position, 30-minute alert cooldown. Fees 0.10% + adverse slippage 0.05% per side; assumed $1.50 spread, not historical MT5 spread. SL first on ambiguity; adverse gaps. Open positions spanning missing data charged a stop; 500-bar warm-up after gaps. Split-end positions close.

| Candidate | Split | Trades | Alerts | Win rate | Average R | PF | DD | Equity return |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| rejection_0.25_True | train | 61 | 67 | 26.2% | -1.653 | 0.118 | 39.9% | -39.9% |
| rejection_0.25_True | validate | 23 | 26 | 26.1% | -1.035 | 0.227 | 12.5% | -11.3% |
| rejection_0.25_False | train | 192 | 244 | 29.7% | -1.410 | 0.125 | 74.8% | -74.5% |
| rejection_0.25_False | validate | 106 | 140 | 40.6% | -0.578 | 0.442 | 28.8% | -26.7% |
| rejection_0.5_True | train | 87 | 105 | 33.3% | -1.286 | 0.191 | 43.9% | -43.2% |
| rejection_0.5_True | validate | 45 | 50 | 26.7% | -1.034 | 0.224 | 21.1% | -20.9% |
| rejection_0.5_False | train | 161 | 251 | 32.3% | -1.345 | 0.148 | 67.3% | -66.5% |
| rejection_0.5_False | validate | 90 | 140 | 32.2% | -0.850 | 0.304 | 33.0% | -32.0% |
| rsi_35_65 | train | 190 | 225 | 24.7% | -1.376 | 0.130 | 73.2% | -73.2% |
| rsi_35_65 | validate | 112 | 132 | 32.1% | -0.841 | 0.302 | 37.8% | -37.8% |
| rsi_40_60 | train | 188 | 249 | 31.4% | -1.295 | 0.165 | 70.8% | -70.7% |
| rsi_40_60 | validate | 105 | 140 | 26.7% | -1.049 | 0.213 | 42.6% | -42.6% |

Frozen selection: **rejection_0.5_True**, highest minimum train/validation PF; tie-break validation average R. Unselected final results withheld.

| Candidate | Split | Trades | Alerts | Win rate | Average R | PF | DD | Equity return |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| rejection_0.5_True | FINAL | 43 | 51 | 41.9% | -0.523 | 0.493 | 12.3% | -10.7% |

**No live-rule change or strategy promotion.** Short exploratory sample cannot meet original multi-year and robustness requirements; no live promotion.
Quality-control disclosure: the preliminary run was invalidated because it included two off-grid partial API records and omitted the existing daily alert cap. The corrected run removes those records and enforces 10 alerts/day, with unchanged six candidate definitions, costs, risk, selection and split proportions. Preliminary results are retained in invalidated_pagination_run.json. The final period had therefore already been glimpsed; this corrected exploratory rerun is not a pristine holdout. Other alert types would reduce the available cap in actual operation.
The original multi-year criteria cannot be established on this short M5 sample. Historical prices on previously discussed dates were already seen; this is exploratory rule evaluation, not a genuinely new future-market holdout. Fees/spread assumptions are not verified Deriv MT5 costs. Leverage, broker minimum lots, margin, financing and GitHub/phone delays are not modeled. Higher alert frequency does not imply better returns. Never force trades to meet a message quota.
