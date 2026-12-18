"""Shared causal indicators and signal rules. No trading/account APIs."""
import json
from pathlib import Path
import numpy as np
import pandas as pd


def config():
    c = json.loads(Path('config.json').read_text())
    if c['timeframe_hours'] not in (1,4):
        raise ValueError('timeframe_hours must be 1 or 4')
    if c['primary_source'] not in ('kraken','coinbase'):
        raise ValueError('primary_source must be kraken or coinbase')
    for key in ('ema_period','rsi_period','atr_period','lookback'):
        if not isinstance(c[key],int) or c[key] < 2:
            raise ValueError(f'{key} must be an integer >= 2')
    for key in ('atr_stop','reward_risk','example_balance','max_delay_minutes','error_cooldown_hours'):
        if c[key] <= 0:
            raise ValueError(f'{key} must be positive')
    if not (0 < c['risk_fraction'] <= 1) or c['skip_atr'] < 0 or c['cost_bps_per_side'] < 0:
        raise ValueError('Invalid risk, skip or cost parameter')
    return c


def wilder(series, period):
    """Wilder mean seeded by a simple mean of the first period valid values."""
    values = series.to_numpy(dtype=float)
    out = np.full(len(values), np.nan)
    valid = np.flatnonzero(np.isfinite(values))
    if len(valid) >= period:
        start = valid[period - 1]
        out[start] = values[valid[:period]].mean()
        for i in range(start + 1, len(values)):
            out[i] = (out[i - 1] * (period - 1) + values[i]) / period
    return pd.Series(out, index=series.index)


def indicators(df, c):
    d = df.copy()
    p = c['ema_period']
    # Explicit SMA seed followed by causal EMA recursion.
    ema = np.full(len(d), np.nan)
    if len(d) >= p:
        ema[p - 1] = d.close.iloc[:p].mean()
        for i in range(p, len(d)):
            ema[i] = ema[i-1] + 2 / (p + 1) * (d.close.iloc[i] - ema[i-1])
    d['ema'] = ema
    change = d.close.diff()
    gain = wilder(change.clip(lower=0), c['rsi_period'])
    loss = wilder(-change.clip(upper=0), c['rsi_period'])
    d['rsi'] = 100 - 100 / (1 + gain / loss)
    d.loc[(gain == 0) & (loss == 0), 'rsi'] = 50
    prev = d.close.shift()
    tr = pd.concat([d.high-d.low, (d.high-prev).abs(), (d.low-prev).abs()], axis=1).max(axis=1)
    d['atr'] = wilder(tr, c['atr_period'])
    # Previous five candles, excluding the latest crossover candle.
    recent_low = d.rsi.shift().rolling(c['lookback']).min()
    recent_high = d.rsi.shift().rolling(c['lookback']).max()
    buy = (d.close > d.ema) & (recent_low < c['buy_extreme']) & (d.rsi.shift() <= c['buy_cross']) & (d.rsi > c['buy_cross'])
    sell = (d.close < d.ema) & (recent_high > c['sell_extreme']) & (d.rsi.shift() >= c['sell_cross']) & (d.rsi < c['sell_cross'])
    d['direction'] = np.select([buy, sell], [1, -1], default=0)
    return d


def setup(row, c):
    side = int(row.direction)
    entry = float(row.close)
    distance = c['atr_stop'] * float(row.atr)
    if side not in (-1, 1) or not np.isfinite(distance) or distance <= 0:
        raise ValueError('Invalid signal')
    return dict(side=side, entry=entry, sl=entry-side*distance,
                tp=entry+side*c['reward_risk']*distance, distance=distance,
                skip=entry+side*c['skip_atr']*float(row.atr))


def resample(df, hours):
    if hours == 1:
        return df
    out = df.resample(f'{hours}h', origin='epoch').agg(
        {'open':'first', 'high':'max', 'low':'min', 'close':'last', 'volume':'sum'})
    counts = df.close.resample(f'{hours}h', origin='epoch').count()
    return out.loc[counts == hours].dropna()
