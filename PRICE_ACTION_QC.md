# Price-action release verification — 20 December 2026

The Python paper-only port is enabled in `price_action.yml`, using the existing
Telegram Secrets. Older RSI/researched strategies remain disabled. No account
login or order path is present in the public connector.

| Evidence | Verified result |
|---|---|
| [Final cloud checks](https://github.com/dee-njoks/btcusd-alerts/actions/runs/50671115920) | 43 unit tests, 2,014 comparisons with the uploaded pure MQL calculation core, and frozen research audit passed. |
| [Public Deriv preflight](https://github.com/dee-njoks/btcusd-alerts/actions/runs/50670327872) | Public BTC/USD candles and bid/ask available from GitHub; H1/M15 aggregation and EMA context verified. |
| [Fresh M5 evaluation](https://github.com/dee-njoks/btcusd-alerts/actions/runs/50671118770) | The 19:45 UTC candle was evaluated at 19:45:04 UTC. Decision: WAIT, no confirmed setup; no fake trade alert was sent. State committed successfully. |
| [Queued Telegram test](https://github.com/dee-njoks/btcusd-alerts/actions/runs/50671151710) | Ran after the prior state commit; reservation push succeeded and Telegram accepted the TEST ONLY message. Phone delivery itself is not acknowledged by the API. |

Corrections made during verification: refetch when a history request crosses a
candle boundary; latest-main checkout for queued jobs; immutable, attributed
original research input; expired-message suppression; both-sided entry-chase
band; isolated invalid paper config so custom observations can continue.

These checks establish calculation consistency and tested operational behavior,
**not profitability, MT5 compilation, exact MT5 CFD-feed parity, live-account risk
verification, continuous ticks, or guaranteed future cloud/phone availability**.
The original MT5 order modes are not used. Signals remain experimental/paper-only.
