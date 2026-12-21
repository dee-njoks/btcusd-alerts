# $1,000 to $1,500 in one week: objective audit

Frozen previously selected candidate only; no optimization, no risk increase, no live changes. Most weeks overlap training/validation and later prices were already studied. This is descriptive exploratory evidence, not unseen validation.

Each complete, consecutive 7-day block starts flat with $1,000 and the existing 0.5% equity risk per trade. Same selected rules, stops, target, fees, slippage, spread, daily cap and gap handling as the looser-rule study. Weeks are not cherry-picked; the final incomplete block is excluded.

| Start EAT | End EAT | Trades | Ending balance | Return | PF | 50% target met? |
|---|---|---:|---:|---:|---:|---|
| 2026-10-28 15:05:00+03:00 | 2026-11-04 15:05:00+03:00 | 12 | $891.31 | -10.87% | 0.064 | NO |
| 2026-11-04 15:05:00+03:00 | 2026-11-11 15:05:00+03:00 | 27 | $742.55 | -25.74% | 0.111 | NO |
| 2026-11-11 15:05:00+03:00 | 2026-11-18 15:05:00+03:00 | 29 | $875.47 | -12.45% | 0.270 | NO |
| 2026-11-18 15:05:00+03:00 | 2026-11-25 15:05:00+03:00 | 21 | $976.89 | -2.31% | 0.741 | NO |
| 2026-11-25 15:05:00+03:00 | 2026-12-02 15:05:00+03:00 | 25 | $865.40 | -13.46% | 0.215 | NO |
| 2026-12-02 15:05:00+03:00 | 2026-12-09 15:05:00+03:00 | 25 | $909.68 | -9.03% | 0.324 | NO |
| 2026-12-09 15:05:00+03:00 | 2026-12-16 15:05:00+03:00 | 18 | $956.08 | -4.39% | 0.505 | NO |

Before any costs, 0.5% risk with a 2R winner grows the balance by 1% per full winner. In the all-winning case, **41 full wins with no losses** would reach 50%. With the theoretical maximum of 70 trade alerts in seven days, at least **51 wins (72.9%)** are needed if every other trade loses exactly 1R; no particular winning streak is required in that case. Costs/gaps raise the hurdle; custom alerts consume some of the same ten-per-day message allowance.

No reliable 50%-per-week system has been established. The target is not a guarantee or a reason to increase leverage/risk. These historical costs are modeled, not verified Deriv MT5 charges; financing, margin, contract limits and GitHub delays remain unmodeled. No bot settings were changed and no orders were placed.
