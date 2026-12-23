# Data-error handling fix — 2026-12-23

The reported Telegram message was an earlier data-error alert. At inspection, the live bot had already recovered: the last successful scheduled check was 10:48:51 UTC (13:48:51 EAT), current error was null, and the last error notification had been accepted at 02:39:58 UTC (05:39:58 EAT). The original implementation did not retain the error reason after recovery, so the exact earlier cause cannot be established from that state. It also alerted on the first failed check and did not announce recovery.

Changes:

- Bounded retries for public-data failures, stale quotes and incomplete closed candles; freshness limits remain unchanged.
- Respect provider Retry-After, including carrying long cooldowns across scheduled checks rather than repeatedly requesting a throttled endpoint.
- Notify after three failed scheduled checks in distinct minutes; retain the six-hour error-notice cooldown.
- One deduplicated recovery status after an announced outage, under the shared ten-attempt daily cap. Entry/exit notices reserve their budget before informational recovery notices.
- Keep last failure time/reason and recovery history visible in `data_health`, even when current health is good.
- Plan on a draft state and apply changes only after a successful evaluation. Invalid history must not consume alert reservations, erase an active setup watch or claim `last_success`.
- Migrate an old accepted error notification to one healthy-status update when the upgraded bot next completes a successful check.

26 automated test groups passed, including deterministic Python/JavaScript strategy comparisons, feed parsing, transient/stale/incomplete-data retries, long cooldowns, outage thresholds, same-minute deduplication, recovery persistence, daily-cap priority, rollback on planning errors, safe diagnostics and actual emulated D1 transactions.

No trading parameters, pattern filters, SL/TP calculations, message cap or broker access were changed. This improves failure handling and observability; it cannot eliminate external API outages or guarantee Telegram delivery. The bot still never places trades.

Live deployment: Cloudflare version `7f3d9bc7-6c14-470c-b0a3-b00049c895f5`. The upgraded scheduled code completed a successful check at **10:55:51 UTC (13:55:51 EAT)** with zero consecutive failures. Telegram accepted its one recovery status at 10:55:51 UTC. The daily counter moved from one prior error attempt to two total attempts, preserving the cap. The legacy GitHub polling workflow remains disabled. These are recorded verification events, not a guarantee of future uptime; use the live health endpoint for current status.
