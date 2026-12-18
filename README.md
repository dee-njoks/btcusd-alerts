# BTCUSD phone signal alerts

Open-source Python research bot. It fetches public BTC/USD spot candles and sends plain-text Telegram alerts. **It never places trades, connects to Deriv/MT5, requests broker credentials, or sizes MT5 lots without contract specifications.** It is a deterministic technical strategy, not a trained AI model. Python 3.11+; requests, pandas, numpy only.

Read [the actual backtest](reports/backtest.md). **The baseline lost money after modeled costs, and the training-selected variant failed on holdout data.** Hourly research alerts are enabled after confirmed phone delivery; no trades are placed. Set `enabled: false` to pause strategy notifications. No claim of profitability. No process on your laptop is needed after deployment.

## Free cloud deployment

Use a **public GitHub repository** with standard `ubuntu-latest` Actions runners. Those runners are free for public repositories; private repositories have usage quotas. Never use larger paid runners. Source code is public; Telegram credentials belong only in encrypted repository Secrets. Market data is excluded from Git.

1. Create a public GitHub repository named `btcusd-alerts` in your own account. Upload/push this complete folder, including `.github/workflows/`. The `Backtest and checks` workflow runs checks and research; confirm it is green. Its report is in the run summary and a seven-day artifact.
2. In Telegram, open the official **@BotFather**, send `/newbot`, and follow its name/username prompts. Keep the resulting token private. Do not paste it in chat, source code, issues or logs.
3. Open your new bot, press **Start**, and send `hello`. Never share your token in chat or public URLs.
4. Repository → **Settings → Secrets and variables → Actions → New repository secret**. Add `TELEGRAM_BOT_TOKEN`. Then **Actions → Telegram private setup → Run workflow**. Your bot sends your chat ID privately to Telegram without putting it in public logs. Add that value as the second secret, `TELEGRAM_CHAT_ID`. The helper refuses to guess if it finds multiple private chats. Send a fresh `hello` if Telegram's pending updates have expired. Alternatively use `telegram_setup.py` privately with the token in your environment.
5. Repository → **Actions → BTCUSD alerts → Run workflow**, choose `test`, run it. Verify your phone receives a clearly labelled TEST ONLY message. No market signal or trade is generated.
6. Review the research report. To receive the requested baseline alerts despite any weak results, edit `config.json` and set `enabled` to `true`. Commit on the default branch. Run workflow with `signal` to verify execution (it may correctly send nothing). Scheduled evaluations occur at minute **7** each hour to reduce congestion near the hour boundary.

The developer can do implementation and validation; your GitHub sign-in/repository access and Telegram bot creation/secrets require your personal accounts. Deployment is not complete until the hosted run is green and the test reaches your phone.

## What the signal means

One-hour bars; EMA200; SMA-seeded Wilder RSI14 and ATR14. BUY: latest close above EMA200, RSI below 35 at least once in the preceding five bars, previous RSI <=40 and latest RSI >40. SELL: close below EMA200, preceding five-bar RSI above 65, previous RSI >=60 and latest RSI <60. The crossover candle is excluded from the extreme lookback. Only the newest fully closed candle is evaluated.

Entry is the signal close, SL is 1.5 ATR away, TP is twice that distance. Skip a BUY above entry + 0.3 ATR; skip a SELL below entry - 0.3 ATR. Also skip after its printed expiry, if price already crossed SL/TP, or if Deriv's spread/price makes the setup invalid. No intrahour monitoring occurs. Compare all levels with the live Deriv chart: exchange spot prices differ from CFD bid/ask prices.

Sizing example: $1,000 x 1% / stop distance in USD per BTC = BTC quantity. MT5 lots = quantity / BTC per lot from **your contract specifications**. Formula ignores spread, commissions, swaps and gap losses; actual losses can exceed 1%. Multiple alerts may overlap: the example is not a portfolio risk cap.

All strategy and sizing settings are in `config.json`. `timeframe_hours` supports **1 or 4**. Changing settings changes the strategy: rerun research first. Cost assumptions are not verified Deriv rates. Strategy results can be negative and alerts are not personalized advice.

## Reliability and limitations

- Public Kraken OHLC first, Coinbase Exchange candles second, Bitstamp third, each with three attempts and exponential backoff. No market-data API key. Candle times, continuity, warm-up and freshness are checked. Some cloud IPs can be blocked; test actual hosted runners before relying on any source. Primary-source changes may affect EMA/RSI and produce different signals.
- Cron is best effort: GitHub can delay or drop scheduled runs. Only the latest closed candle is evaluated. Signals older than 50 minutes after close are skipped; missed hours are never replayed. For 4H only 00/04/08/12/16/20 UTC boundaries produce new candles.
- `state.json` is committed **before** sending. The workflow serializes all runs. A failed Git push stops delivery. This gives at-most-once send attempts per candle, including reruns, while state is preserved. It cannot guarantee delivery: a crash after reservation or uncertain Telegram timeout can lose a notification. No ambiguous Telegram request is retried because Telegram lacks an idempotency key. Do not delete/reset state or roll back its commit. Test mode is intentionally repeatable.
- All-source errors reserve one short notice per six hours. Send failures appear in Actions logs and do not produce repeated messages. The notification channel cannot report its own outage.
- Every run has Actions logs (candle/source/direction or disabled/error status) and summary. Secrets and Telegram URL/error bodies are not printed. State is public but includes only timestamps and source names, never chat IDs or tokens.
- Default branch must allow the Actions bot to push `state.json`. Branch protection that blocks this causes the run to fail safely before send. Concurrent human edits can also reject a push; no forced pushes are used.
- GitHub may disable schedules on public repositories after 60 days without activity. Check Actions periodically and re-enable if necessary. Free service policies and API availability can change.
- Requirements use compatible version ranges; research metrics may vary slightly with future dependency changes. Code is MIT; downloaded data retains [CryptoDataDownload's CC BY-NC-SA terms](https://www.cryptodatadownload.com/data/), and is not redistributed in the repository.

## Turn it off

**Actions → BTCUSD alerts → ⋯ → Disable workflow** stops scheduled runs. Or set `enabled: false` in `config.json` and commit. Revoke the bot token through @BotFather if compromised; replace the GitHub secret with the new token.

## Local development / reproduce research

These commands are for development only, not ongoing hosting:

```text
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python backtest.py
python bot.py plan
```

Research downloads over two years of hourly Bitstamp BTCUSD history with warm-up, repairs missing candles from Bitstamp's official public API, and rejects remaining gaps. It simulates next-open entries, SL-first ambiguity, gaps, costs and overlapping signals. It chooses among only four prespecified variants on the first half and evaluates the chosen candidate on the untouched second half. The report includes metrics by year, assumptions, and limitations. No settings are silently promoted.

## Sources

- [Kraken OHLC limits / unfinished last candle](https://docs.kraken.com/api-reference/market-data/get-ohlc-data)
- [Coinbase public candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles)
- [Historical data provider](https://www.cryptodatadownload.com/data/)
- [GitHub schedule delay and inactivity rules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [GitHub hosted runner billing](https://docs.github.com/en/actions/concepts/billing-and-usage)
