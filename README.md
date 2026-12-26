# Brucefx BTCUSD cloud signal agent

**Current mode:** [M5 paper pattern watch](cloudflare_agent/PATTERN_WATCH.md), added at the user's request for faster notifications. Closed patterns at intraday levels can be reported without requiring H1 alignment. These are observations with hypothetical levels, not validated entry recommendations; the short hypothetical trading replay lost money. Earlier M15/H1 and H1/Daily presets remain available. Every alert remains paper-only, and no orders are placed.

**2026-12-26 update:** at the user's request for more active alerts, the active preset is now **M15 experimental paper practice**, with closed H1 moving-average confirmation, a fixed 2R target and no Daily-direction veto. The [short cost diagnostic lost money](cloudflare_agent/INTRADAY_PAPER.md): $100 became $92.93 in realized balance, excluding one open position. This has no proven trading edge. Every entry is marked PAPER ONLY; no orders are placed. The former strict model is preserved in `cloudflare_agent/book-strict.json`. The older H1/Daily deployment notes below describe the prior version.

The active replacement runs on **Cloudflare Workers Free + D1**, with a one-minute schedule independent of GitHub Actions cron. The Brucefx Telegram connection and two scheduled public-data checks were verified on 2026-12-22; the previous `BTCUSD alerts` GitHub workflow is paused. See [cloud operation and setup](cloudflare_agent/README.md), [deployment verification](cloudflare_agent/DEPLOYMENT_REPORT.md), and the [live health endpoint](https://brucefx-btcusd-agent.brucefx-9f3a282517.workers.dev/health).

The [2026-12-23 data-error reliability update](cloudflare_agent/RELIABILITY_FIX.md) adds bounded retries, warnings after three failed scheduled checks, a single recovery status, retained failure diagnostics and atomic planning. All 26 test groups pass; strategy rules and freshness checks remain unchanged.

**No signals since setup:** the [2026-12-26 audit](cloudflare_agent/SIGNAL_FREQUENCY_AUDIT.md) found zero eligible candidates in 96 recent candles under proxy-quote assumptions; the live ledger had zero entry attempts. The main restriction was H1/Daily trend alignment. The health endpoint now retains decision counts and rejection reasons as new candles are evaluated. This visibility update passed 28 test groups; it does not force trade alerts or establish profitability.

The cloud agent uses Kraken BTC/USD public spot data because Deriv's public WebSocket rate-limited scheduled cloud calls. It evaluates closed H1 book patterns with trend/level confluence and sends experimental BUY/SELL setups plus exit-watch notices, never trades. Profitability has not been established. Prices and candles can differ from Deriv MT5.

For the active cloud bot, edit `cloudflare_agent/config.json` and redeploy through `Deploy Brucefx cloud agent`; a config commit alone does not update the running Worker. Future deployments need a valid Cloudflare deployment credential; the temporary OAuth access token used for setup expires, which does not stop the deployed bot. To stop from your phone, set the Worker's plain environment variable `MONITOR_ENABLED` to `false` in Cloudflare and save/deploy.

The material below describes the **legacy GitHub runtime**, retained for reference. Its `alerts.yml` observations and M5 prototype are paused with that workflow. Do not enable it alongside Cloudflare without accounting for their separate state and budgets.

## Legacy observation and paper price-action alerts

**The previous RSI and researched strategies remain disabled.** At the user's separate request, the uploaded MQL5 price-action rules now run as **EXPERIMENTAL — PAPER ONLY** Telegram setups using Deriv's public BTC/USD data. This new prototype has not demonstrated profitability. See [PRICE_ACTION.md](PRICE_ACTION.md) for its timing and MT5 differences. Nothing places trades or logs into an MT5 account. There are no broker credentials, brokerage API keys, or learned AI predictions.

Custom Telegram observations run on free, standard GitHub Actions runners in this public repository. No laptop or personal server is needed. Only `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` belong in encrypted **repository Secrets**, never in files. The existing secrets and confirmed phone connection are reused.

Read [research_report.md](research_report.md) for all families, failed gates, yearly/split results, the buy-and-hold comparison, and limitations. Research is frozen; final results are not retuned on every deployment.

The later user-requested book adaptation is documented in [the book study](reports/book_study/report.md), with PDF page references, explicit numerical assumptions, cost-aware $0.10 risk/$1 target calculations and the 2R reference. Its settings are in `book_strategy.json` with `enabled: false`; it is research code only and has no order/account/Telegram methods. The uploaded book is kept local and is not redistributed. It did not establish profitability or broker minimum-lot feasibility; existing paper alerts are not silently replaced.

## Edit alerts from your phone

1. In GitHub Mobile, open **dee-njoks/btcusd-alerts** → **Browse code** → **alerts.yml**.
2. Open the top-right menu → **Edit File**. Change the settings below; preserve indentation and use spaces, not tabs.
3. Commit to **main**. If the app creates a pull request, merge it into **main** for the change to take effect. If the app hides editing, open the file in your phone's browser and use the pencil icon.
4. Check **Actions → Checks and frozen research audit** for a green run. The next scheduled custom check reads the updated file. Invalid settings fail closed; check Actions if alerts stop after an edit.

Official guides: [GitHub Mobile editing](https://github.blog/changelog/2023-05-11-edit-workflow-files-on-github-mobile/), [editing files](https://docs.github.com/en/repositories/working-with-files/managing-files/editing-files).

## Price levels: one-shot round-number watches

Four one-shot watches are configured: below 43,000/44,000 and above 45,000/46,000, based on the earlier setup quote around 44,495. These are static round numbers, not support/resistance or trade recommendations. A first check seeds each level; already-passed levels do not send retrospective crossings. Edit the list to your own levels, for example:

```yaml
price_levels:
  - id: my-upper-level
    enabled: true
    direction: above
    price: 100000
    repeat: false
    cooldown_minutes: 360
  - id: my-lower-level
    enabled: true
    direction: below
    price: 40000
    repeat: true
    cooldown_minutes: 360
```

These are editing examples, not recommended trading levels. No example level is active by default.

- `above` fires when successive observed prices move from at/below the level to above it; `below` reverses this. It is an observed crossing, not a guarantee of every market crossing between polls.
- `repeat: false` is one-shot. Once reserved/sent, it stays fired even after a later recross. To rearm, use a new ID or change its price/direction. Toggling enabled off/on does not reset its one-shot history.
- `repeat: true` needs a fresh crossing and an elapsed cooldown. Staying above/below never generates repeated reminders. A crossing suppressed by cooldown/cap is dropped; it is not replayed later.
- The first check for a new price definition establishes a baseline. It does not claim a crossing already happened.
- Set an individual `enabled: false` to turn it off; keep every `id` unique. Changing a price definition resets that alert's history. Changing its cooldown does not reset it.

Example message: `BTCUSD crossed above 100,000 (price now 100,120).` A second line gives source and UTC quote time.

## Volatility: enabled by default

Two warnings are configured, each at **2x** its prior 30-day average, with a six-hour cooldown:

- `atr_1h`: Wilder ATR14 on closed hourly candles, divided by the mean of the previous **720 hourly ATR values**.
- `range_24h`: rolling last-24-closed-hour high minus low, divided by the mean of its previous **720 rolling 24H range values**. These windows overlap; the units are USD, not percent.

Edit `multiplier` or `cooldown_minutes`; set each `enabled: false` to stop it. An initially active condition may warn once. It must return to/below its threshold before another warning; cooldown still applies. Incomplete 30-day history is never passed off as a full baseline: that volatility check is skipped and logged.

## Breakout watch: enabled by default

`previous-day-breakout` watches the **previous complete UTC day's** high and low. `previous-week-breakout` watches the **previous complete Monday–Sunday UTC week**. Default cooldowns: six and twelve hours. Both directions are watched; these are observations, not BUY/SELL recommendations.

Set `direction` to `above`, `below`, or `both`. Change `cooldown_minutes`; set `enabled: false` on either watch to stop it. Price must cross a level between comparable snapshots; a continuing breakout does not repeat. A fresh recross can warn after cooldown. Missing full-period candles suppress the affected watch.

## Optional daily summary: OFF by default

Under `daily_summary`, set `enabled: true` and `time_utc: '08:00'` for an example 08:00 UTC summary. It includes current quote, approximate 24H percentage change, and previous day/week high/low. Nairobi is UTC+3: 08:00 UTC is 11:00 Nairobi time.

One summary per scheduled UTC day; a delay up to `grace_minutes` is allowed, including across midnight. It is skipped after the grace window. `cooldown_minutes` also applies; keep it at or below 1440 for daily delivery.

## Schedule, cap, state and reliability

- The workflow is scheduled every **five minutes**. Custom observations are throttled to about every 15 minutes; the M5 paper worker waits at most 305 seconds for a fresh close if it starts late. **GitHub cron can be delayed by several minutes or jobs can be dropped. This is not continuous MT5 tick monitoring, a scalping execution service, or guaranteed 24/7 coverage.** Expired paper setups are dropped. [GitHub schedule limitations](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- Quotes and history come from **Bitstamp**, then **Coinbase**, then **Kraken**, with three request attempts and backoff. No public-data API key. Quote timestamps must be within five minutes; the newest hourly candle must be closed and current. Continuity and OHLC validity are checked. Kraken's 720-bar history can be too short for the complete 30-day rolling-range baseline; price/breakout checks can still work there.
- When the source changes or snapshots are more than 45 minutes apart, crossings rebaseline silently. Missing crossings are never fabricated from another venue's price or replayed after an outage. Compare all observations with Deriv's live CFD quotes/spread: these are exchange spot prices.
- `max_messages_per_day: 10` is a shared UTC-day reservation cap for **observations, M5 paper setups, data errors, volume review, manual tests, and the disabled legacy strategy path**. Lower it, or set it to 0 to silence delivery; explicit increases up to 100 are supported. Reserved but undelivered messages still use budget. A delayed send is dropped if its reservation day has expired; phone arrival time remains outside the bot's control.
- Each alert has cooldown state. All runtime messages reserve their events and daily budget in `state.json`; GitHub commits that state **before sending**. Runs are serialized. A rejected Git push stops delivery. Do not delete/reset/roll back state, since that would erase one-shot history and budget.
- At-most-once **send attempts**, not guaranteed delivery: a crash after reservation or uncertain Telegram timeout can lose a message. Ambiguous Telegram sends are never retried. A failed batch can leave later reserved messages unsent. Alerts suppressed by cap/cooldown are discarded, not queued for the next day.
- All-source data errors generate at most one short error notice per six hours, subject to the same daily cap. Invalid YAML/config fails with an Actions error rather than using guesses. Every check logs source, price, message count, or a sanitized error without tokens/chat IDs.
- Scheduled workflows in inactive public repositories can be disabled by GitHub after 60 days without activity. Review Actions periodically. Free infrastructure and API availability are not guaranteed. No paid runners/services are used.
- Normal operation uses Python 3.11+, requests, pandas, numpy, PyYAML safe parsing, and websockets for the credential-free Deriv public feed. State contains prices/timestamps/counters, never credentials.

## First-week message-volume review

The enabled `volume_review` in `alerts.yml` sends one Telegram summary after seven days of monitoring, subject to the same cap. State retains 14 UTC dates of reservation totals and categories, including zero-message checks. Earlier setup/test messages are marked `pre_monitor` and excluded from the new monitoring count. Edge UTC dates are partial; reservations include delivery failures and are an upper bound on messages actually received. The review reports price/volatility/breakout/paper-setup counts and peak daily volume. It does not automatically change thresholds. If busy, raise volatility multipliers or per-alert cooldowns. Set `volume_review.enabled: false` to turn the review off.

## Turn things off / test

- **One alert:** set its `enabled: false` in `alerts.yml` and commit.
- **All alerts:** top-level `enabled: false` in `alerts.yml`.
- **Only M5 paper setups:** `enabled: false` in `price_action.yml`.
- **All scheduled execution:** **Actions → BTCUSD alerts → ⋯ → Disable workflow**.
- **Manual connection test:** **Actions → BTCUSD alerts → Run workflow → mode: test**. The TEST ONLY message consumes one daily budget slot. `custom` evaluates observations now; `auto` includes the next fresh M5 paper check.
- **Previous RSI/research buy/sell strategies:** still OFF. Keep `config.json` → `enabled: false` and `experimental_strategy.json` → `enabled: false`. The separately uploaded MQL prototype is not a research-qualified strategy; its paper-only switch is enforced in Python.

## Research and audit

Data covers May 2018–December 2026, aggregated from continuous hourly Bitstamp history to closed 4H/Daily bars. Three gaps (204 candles) were repaired from the same exchange's official API. `research_plan.json` fixes costs, split dates, sizing, selection, robustness, and pass criteria. The grid is 30 base strategies + two chosen-candidate nudges + one buy-and-hold benchmark = **33 configurations**. No 1H sweep was added.

Train/validate selection and robustness were frozen in commit `a93e727`, after the engine/plan were preregistered in `a8cf831`. Only the chosen candidate's final test was simulated, once. Unselected final metrics are withheld. `reports/research/final.json` seals outcomes. The audit workflow checks hashes and sealed results; **it does not rerun or tune the final-test strategy**.

The chosen 4H EMA 50/200 with 3-ATR trailing stop had final PF **0.710**, **25** final trades, average **-0.096R**, and equity return **-2.45%**. It had only **88** trades overall and failed the -20% robustness check. No buy/sell strategy qualified. Buy-and-hold earned more in train and validation; the chosen strategy lost less in the final split. Different exposure/risk makes returns imperfect comparisons. Buy-and-hold drawdown uses hourly close marks; strategy drawdown also includes adverse intrabar marks.

For development/auditing only (not required for ongoing hosting):

```text
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python research_audit.py --verify-data --report
```

The frozen engine refuses a new screen after final sealing. `research.py final` reuses existing results rather than simulating again. A genuinely new study needs a separately preregistered experiment and genuinely unseen future holdout, not deletion of the seal to keep searching this test set. Older `reports/backtest.md` records the earlier RSI experiment and is historical, not current deployment status.

Code is MIT. The reproducibility snapshot in `research_inputs/` is separately attributed and licensed [CC BY-NC-SA](research_inputs/README.md); other downloads remain ignored. It preserves the exact original research input because the upstream download later changed. Audits verify its existing hash without rerunning the final strategy test. No backtest proves profitability; no funding, swaps, borrow costs, liquidation, taxes or Deriv historical spreads are modeled. The 1% research risk budget includes modeled stop costs, is capped at 1x gross exposure, and can be exceeded by gaps.
