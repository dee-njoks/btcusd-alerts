# Frozen public market-data input

`bitstamp_frozen.csv.gz` preserves the exact processed hourly input used by the
previously sealed research experiment. Its decompressed bytes must match
`reports/research/screen.json` → `data_hash`. It is frozen for reproducibility;
the upstream download can revise history. No strategy results were recalculated
when this snapshot was added.

Source and attribution: [CryptoDataDownload, Bitstamp BTCUSD hourly](https://www.cryptodatadownload.com/cdd/Bitstamp_BTCUSD_1h.csv),
with 204 missing candles repaired from [Bitstamp's public OHLC API](https://www.bitstamp.net/api/v2/ohlc/btcusd/).
Modification: sorted/normalized timestamp and OHLCV columns; missing candles
repaired from the same venue, then CSV serialization preserved exactly.

This data is **not MIT-licensed code**. It retains CryptoDataDownload's
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-nc-sa/4.0/)
terms as stated on [the provider's data page](https://www.cryptodatadownload.com/data/).
Retain attribution, use noncommercially, and apply the same licence to shared
adaptations. No provider endorsement, broker-specific accuracy, or profitability
is asserted. Other downloaded market data remains in ignored `data/`.
