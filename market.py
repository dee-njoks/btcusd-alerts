"""Only unauthenticated public spot-market GET endpoints."""
import json
import logging
import ssl
import time
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import pandas as pd
import numpy as np
from strategy import resample


def get_json(url, params=None):
    if params:
        url += '?' + urlencode(params)
    # OS trust includes enterprise CA certificates on Windows; verification stays on.
    context = ssl.create_default_context()
    for attempt in range(3):
        try:
            req = Request(url, headers={'User-Agent': 'BTCUSD-alert-research/1.0'})
            with urlopen(req, timeout=25, context=context) as r:
                return json.load(r)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def frame(rows):
    d = pd.DataFrame(rows, columns=['time','open','high','low','close','volume'])
    d['time'] = pd.to_datetime(d.time, unit='s', utc=True)
    d = d.set_index('time').astype(float).sort_index()
    if d.index.has_duplicates:
        raise ValueError('Duplicate candles')
    if d.empty or not np.isfinite(d.to_numpy()).all() or not (d[['open','high','low','close']] > 0).all().all():
        raise ValueError('Invalid prices')
    if not ((d.high >= d[['open','close','low']].max(axis=1)) &
            (d.low <= d[['open','close','high']].min(axis=1))).all():
        raise ValueError('Invalid OHLC')
    return d


def kraken(hours):
    data = get_json('https://api.kraken.com/0/public/OHLC', {'pair':'XBTUSD','interval':60*hours})
    if data['error']:
        raise ValueError('Kraken API error')
    values = next(v for k,v in data['result'].items() if k != 'last')
    return frame([[r[0],r[1],r[2],r[3],r[4],r[6]] for r in values])


def coinbase(hours):
    # At least 600 bars to reduce EMA seed differences between sources.
    end = pd.Timestamp.now(tz='UTC').floor('h')
    chunks = []
    for _ in range(3 if hours == 1 else 9):
        start = end-pd.Timedelta(hours=250)
        rows = get_json('https://api.exchange.coinbase.com/products/BTC-USD/candles',
                        {'granularity':3600,'start':start.isoformat(),'end':end.isoformat()})
        chunks.extend([[r[0],r[3],r[2],r[1],r[4],r[5]] for r in rows])
        end = start
        time.sleep(.15)
    d = frame(list({r[0]:r for r in chunks}.values()))
    return resample(d, hours)


def bitstamp(hours):
    data = get_json('https://www.bitstamp.net/api/v2/ohlc/btcusd/',
                    {'step':3600*hours,'limit':720,'exclude_current_candle':'true'})
    return frame([[int(r['timestamp']),r['open'],r['high'],r['low'],r['close'],r['volume']]
                  for r in data['data']['ohlc']])


def live(c, now=None):
    now = now if now is not None else pd.Timestamp.now(tz='UTC')
    hours = c['timeframe_hours']
    sources = (['kraken','coinbase'] if c['primary_source'] == 'kraken' else ['coinbase','kraken']) + ['bitstamp']
    for source in sources:
        try:
            d = globals()[source](hours)
            d = d.loc[d.index + pd.Timedelta(hours=hours) <= now]
            if len(d) < c['ema_period'] + 50:
                raise ValueError('Insufficient warm-up')
            closed = d.index[-1] + pd.Timedelta(hours=hours)
            expected = now.floor(f'{hours}h')
            if closed != expected:
                raise ValueError('Stale candle')
            if not (d.index.to_series().diff().dropna() == pd.Timedelta(hours=hours)).all():
                raise ValueError('Gaps in market data')
            return d, source
        except Exception as e:
            logging.warning('%s failed (%s)', source, type(e).__name__)
    raise RuntimeError('All market-data sources failed or returned stale/incomplete candles')
