# Brucefx BTCUSD cloud agent

**Current active preset: `pattern_watch`, M5, paper observations only.** See [rules, limits and negative hypothetical cost results](PATTERN_WATCH.md). Scans are every minute; qualifying closed M5 patterns have a two-minute alert window. H1 is context rather than a veto. Hypothetical levels are labelled, and no trade recommendation or profitability claim is made. Ten total message attempts per day, 15-minute entry cooldown, one watched paper setup, and a two-hour watch expiry remain. The previous M15 paragraph below describes the preserved alternative, not the current preset.

**Active strategy:** `intraday_experimental`, **M15 paper practice only** with H1 confirmation. See [rules and losing short-sample results](INTRADAY_PAPER.md). The strict H1/Daily preset is retained as `book-strict.json`; the H1/Daily rule descriptions below are historical. M15 has a five-minute entry window, 30-minute entry cooldown and 24-hour watch expiry. It keeps quote/spread/movement guards and a 10-attempt daily cap. More frequent eligible setups are not evidence of profitability, and no signal is guaranteed on demand.

An open-source deployment of the book signal agent on Cloudflare Workers Free + D1. The market-check schedule runs on Cloudflare, **not GitHub Actions cron**. GitHub Actions is used only when deploying, verifying or pausing the app. Once deployed, the app does not need your computer or a running GitHub job.

## Behaviour

- Public Kraken BTC/USD bid/ask sampled every minute. This is periodic near-real-time monitoring, not a continuous tick stream or a latency guarantee. Deriv's public WebSocket returned HTTP 429 rate limits on scheduled Cloudflare calls, so the cloud default uses REST instead. The desktop Python agent can still use Deriv; do not confuse their source prices.
- H1 closed-candle pin, engulfing, inside-bar breakout and fakey setups with Daily trend and level/SMA confluence. Optional H4 adds closed Weekly confirmation.
- Entry, SL, TP, skip-if level and illustrative $100-account sizing. Signal-only: no broker credentials, account/position reads or orders.
- One watched setup at a time. Minute-sampled stop/target notices and closed-candle reversal warnings. Price can touch and leave a level between checks; shutdowns and data failures can miss events.
- At most 10 Telegram attempts per UTC day across entry, exit, data error and connection-test categories, including the budget migrated from the previous GitHub bot. Caps or cooldowns can suppress exit notices.
- D1 persists state, a lease, evaluated candles, watch and notification reservations before sending. Uncertain delivery is not retried. D1 save failure prevents unreserved sends.
- Missing/incomplete data produces no setup. Reads retry up to twice, including stale quotes or incomplete closed candles, without weakening the freshness checks. Provider Retry-After cooldowns are respected. Telegram reports an outage after three failed scheduled checks in distinct minutes, at most once per six hours. A single recovery status follows an announced outage; short recovered glitches remain quiet. All notices share the daily cap, with entry/exit messages taking priority over recovery. Public prices can differ from your Deriv MT5 contract. The cloud quote-age guard is 60 seconds for its minute cadence. Kraken REST provides up to 720 closed OHLC bars plus a forming bar, which is excluded by the engine.

The book is discretionary. This implementation follows the quantified subset documented in [BOOK_RULES.md](BOOK_RULES.md); it does not reproduce the entire book precisely. It has no demonstrated profitability. The Python reference included here is for correctness comparison, not a profitability backtest. No book PDF or extracted book text is published with this code.

## Deployment

Repository: `dee-njoks/btcusd-alerts`. Run **Actions → Deploy Brucefx cloud agent → Run workflow → deploy** after a Cloudflare deployment connection is available.

Required GitHub Secrets:

- `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`: the existing Brucefx setup. The activation check requires the token to belong to `@Brucefx_bot`.
- `CLOUDFLARE_API_TOKEN`: deployment credential, scoped to Workers management, D1 edit and account read. An approved Wrangler OAuth access token can also be used temporarily. Such an OAuth access token expires; refresh it for a future deployment. The running Worker does not depend on this token remaining valid. Never copy a refresh credential into the repo.

Repository variable: `CLOUDFLARE_ACCOUNT_ID`.

The workflow provisions one D1 database and one Worker, builds/tests, transfers Telegram secrets directly from GitHub Secrets to encrypted Worker runtime variables, verifies public data and the bot identity, sends a **TEST ONLY** notification, then activates. Its generated administration token is secret and rotated at deployment. Telegram values are never committed, placed in source/config files, or returned by the health endpoint. The database does not store Telegram credentials.

New schedules can take up to 15 minutes to propagate. The workflow requires two distinct successful scheduled checks before pausing the old `BTCUSD alerts` GitHub workflow, preventing parallel senders after a successful handover. On a failed handover it pauses the new Worker and keeps previous polling available. Manually rerun only after inspecting the failed step; repeated test attempts can hit the cap/cooldown. Existing active positions are not imported or inferred, and no old M5 setup is automatically watched by the new agent.

Cloudflare Free limits include 100,000 requests/day, 10 ms CPU per invocation, 50 subrequests per invocation and D1 free allowances. A minute schedule is about 1,440 checks/day plus internal service calls. Kraken needs four public REST requests on a new closed candle and two on ordinary minutes. Local engine timings are not a guarantee of deployed CPU use. Review actual Cloudflare errors and CPU metrics; no automatic paid upgrade is configured. Other apps in your account share the quotas.

## Health and stopping

The deployment summary contains the Worker URL. Open `<worker URL>/health` to see enabled status, latest check/success/error, latest candle decision, active setup direction, daily counter and last Telegram result. It contains no Telegram token/chat ID. Its market/check status is public; administrative actions require a secret bearer token. `accepted` means Telegram accepted the API request, not proof you read the message.

`data_health` retains the last failure time/reason, consecutive failed checks and recovery time after an error clears, so a historic Telegram warning can be distinguished from a current outage. Planning is atomic: incomplete history cannot consume reservations, erase a watched setup or update `last_success`.

If you receive no BUY/SELL messages, inspect `decision_summary` on `/health`: it reports recorded H1 evaluations, candidates, reserved entry messages and rejection reasons. Collection starts with the next newly evaluated candle after this feature's installation; it does not invent earlier live records. The [2026-12-26 frequency audit](SIGNAL_FREQUENCY_AUDIT.md) found zero qualifying setups across 96 recent closed candles under labelled proxy-quote assumptions. The running bot's ledger separately showed no entry attempts. Infrastructure success does not establish a useful signal frequency or profitability. This diagnostic update passed 28 test groups and changes no strategy rule.

Reliability settings in `config.json`: `data_attempts` (default 2), `data_retry_delay_ms` (1500), `error_notice_after_failures` (3), `error_notice_cooldown_hours` (6 or more). These settings do not change pattern/trend/SL/TP rules. External APIs and Telegram can still fail; retry and recovery handling cannot guarantee uninterrupted delivery.

To stop immediately without GitHub deployment credentials: Cloudflare → Workers & Pages → `brucefx-btcusd-agent` → Settings → Variables and Secrets → add/change the plain variable **MONITOR_ENABLED** to **false**, then deploy/save. The schedule can remain configured; checks return without monitoring/sending. Set it back to true to permit the stored enabled state, or use the deploy workflow again for a fresh connection check. You can also remove the cron trigger (changes can take time to propagate).

If deployment credentials are current, the workflow's **pause** action also stops the bot. It preserves state and does not re-enable the older GitHub workflow. To restore older polling intentionally, enable `BTCUSD alerts` under GitHub Actions; keep the Worker paused first.

## Changing rules

Edit `cloudflare_agent/config.json` on GitHub Mobile, commit to main, then run the deploy workflow. A config commit alone does not update a running Worker. The cloud feed is deliberately fixed to public BTCUSD and mode to signals_only. The configuration and algorithm match the Python agent's definitions. Parameters are engineering/discretionary approximations, not optimized settings or a promise of profitable trades.

The desktop Python version can stream live ticks if hosted continuously; do not run it alongside this Worker with the same chat unless you accept separate state/budgets. The Cloudflare minute version will not catch every intraminute turn and cannot know whether you entered or closed a trade. Use your broker's protective orders independently of Telegram.

## Local checks

Python 3.11+ and Node 24:

```text
npm ci
python -m pip install numpy pandas
python tests/generate_parity.py
npm test
```

The checks compare 32 deterministic input fixtures against the Python implementation, including BUY and SELL fixtures, and verify causality, candle closure, risk arithmetic, cap/cooldown, error suppression, Telegram identity/redaction, executable-side exits, real emulated D1 lease/CAS persistence and protected endpoints. These tests are functional checks and provide no evidence of investment returns.

Provider references: [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/), [D1 limits](https://developers.cloudflare.com/d1/platform/limits/), [Deriv public market data](https://developers.deriv.com/docs/options/ws-public/).
