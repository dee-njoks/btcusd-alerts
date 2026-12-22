# Cloud deployment verification — 2026-12-22

Runtime: **Brucefx BTCUSD signals only** on Cloudflare Workers Free and one D1 database. Open-source application code is in this directory under MIT. The hosting platform is Cloudflare; it does not need a running laptop or a recurring GitHub Actions job.

- [Live status](https://brucefx-btcusd-agent.brucefx-9f3a282517.workers.dev/health)
- [Successful deployment/handover workflow](https://github.com/dee-njoks/btcusd-alerts/actions/runs/51088005855)
- Scheduled public-data checks succeeded at **15:04:51 UTC** and **15:05:51 UTC** (18:04:51 and 18:05:51 EAT).
- The existing @Brucefx_bot identity and Telegram chat were reused. Telegram accepted the labelled connection test. API acceptance is not proof of phone notification delivery or that a message was read.
- The old `BTCUSD alerts` GitHub workflow reports `disabled_manually` after the migration's API disable step. Its code, research and custom-alert config remain available as legacy material.

The latest recorded setup evaluation was WAIT: entry/H1 and Daily trend structure did not confirm the same direction. This statement becomes stale; consult live status for current operation. A healthy run may correctly produce no trade setup.

## What was corrected during deployment

1. Used Cloudflare's specific Workers Scripts OAuth scope for scripts, subdomains and schedules, plus D1/account permissions. Login is held in the OS keyring; no refresh credential was transferred into source or GitHub.
2. Added endpoint and authenticated-secret readiness checks before activation. New addresses and encrypted-secret changes can take time to propagate.
3. Confirmed Deriv public WebSocket HTTP 429 rate limits on scheduled cloud calls. The cloud default now uses **Kraken public BTC/USD REST**. It does not connect to a Deriv MT5 account or claim to use that account's CFD prices.
4. Preserved reservations, daily budget and state through code updates. The startup test and one initial data-error notice consumed two attempts that UTC day; the migrated budget was not reset to force delivery. Data errors are limited to one notification attempt per six hours.
5. Scheduled work calls the same Worker's authenticated HTTP handler through a service binding. Database leases serialize checks and administrative changes; durable state is saved before any Telegram send.

## Functional checks

15 cloud test groups pass, including 32 deterministic Python/JavaScript comparison fixtures with BUY and SELL cases. Coverage includes closed-candle exclusion, causal pivots, exact entry/stop/target calculations, weekly completeness, spread/freshness guards, BTCUSD-only feeds, Kraken response parsing, no-account requests, Telegram identity/redaction, executable-side exits, cap/cooldown, duplicate suppression and actual emulated D1 lease/CAS persistence. These are correctness checks, not a profitability backtest.

The source remains experimental and rule-based. No claimed win rate, ending balance or investment return is supported by these checks. Previous backtest reports belong to different strategy implementations.

## Practical limits and stopping

Quotes and stop/target watches are sampled every minute; entry/reversal patterns wait for closed H1 candles. This is not a tick stream or a guarantee to catch intraminute touches, tops or bottoms. The cloud quote-age guard is 60 seconds. A stop/target notice may be suppressed by the ten-attempt daily cap, cooldown, downtime or delivery uncertainty. The agent cannot see whether you entered or closed a position. Verify broker prices, contract size and protective orders yourself.

Stop: Cloudflare → Workers & Pages → `brucefx-btcusd-agent` → Settings → Variables and Secrets → set the plain variable `MONITOR_ENABLED` to `false`, then save/deploy. No broker action is performed. Keep the old GitHub workflow paused unless deliberately restoring it with Cloudflare stopped first.

The Cloudflare deployment credential copied into GitHub was a temporary OAuth access token. Its expiry does not affect the running Worker. Renew the deployment connection when changing or redeploying code; never paste tokens into ChatGPT or commit them.
