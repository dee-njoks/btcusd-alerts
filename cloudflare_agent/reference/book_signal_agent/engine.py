"""Causal, explicitly quantified adaptation of the book's trend-level-signal method."""
from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass
class Decision:
    side: str
    reason: str
    closed: pd.Timestamp
    pattern: str=''
    entry: float=0.
    stop: float=0.
    target: float=0.
    rr: float=0.
    context: str=''
    confluence: str=''
    expires: pd.Timestamp=None
    skip_level: float=0.


def validate(d,hours):
    required=['open','high','low','close']
    if len(d)<100 or not d.index.is_monotonic_increasing or d.index.has_duplicates: raise ValueError('Missing, duplicate or unordered candles')
    if not isinstance(d.index,pd.DatetimeIndex) or d.index.tz is None: raise ValueError('Candles require UTC-aware time')
    a=d[required].to_numpy(dtype=float)
    if not np.isfinite(a).all() or (a<=0).any(): raise ValueError('Invalid candle prices')
    if not ((d.high>=d[['open','close','low']].max(axis=1))&(d.low<=d[['open','close','high']].min(axis=1))).all(): raise ValueError('Invalid OHLC')
    if not (d.index.to_series().diff().dropna()==pd.Timedelta(hours=hours)).all(): raise ValueError('Gaps in candle history')


def pivots(d,left,right):
    """Pivot value is published only right bars AFTER its centre; no future leak."""
    highs=pd.Series(np.nan,index=d.index); lows=highs.copy()
    for i in range(left+right,len(d)):
        centre=i-right; window=d.iloc[centre-left:i+1]
        if d.high.iloc[centre]==window.high.max() and (window.high==d.high.iloc[centre]).sum()==1: highs.iloc[i]=d.high.iloc[centre]
        if d.low.iloc[centre]==window.low.min() and (window.low==d.low.iloc[centre]).sum()==1: lows.iloc[i]=d.low.iloc[centre]
    return highs,lows


def context(d,c):
    hs,ls=pivots(d,c['pivot_left'],c['pivot_right']); hh=hs.dropna(); ll=ls.dropna()
    ma8=d.close.rolling(c['sma_fast']).mean(); ma21=d.close.rolling(c['sma_slow']).mean()
    if len(hh)<2 or len(ll)<2: return 0,hs,ls
    up=hh.iloc[-1]>hh.iloc[-2] and ll.iloc[-1]>ll.iloc[-2]
    down=hh.iloc[-1]<hh.iloc[-2] and ll.iloc[-1]<ll.iloc[-2]
    if up and ma8.iloc[-1]>ma21.iloc[-1]: return 1,hs,ls
    if down and ma8.iloc[-1]<ma21.iloc[-1]: return -1,hs,ls
    return 0,hs,ls


def patterns(d):
    x=d.iloc[-1]; p=d.iloc[-2]; mother=d.iloc[-3]
    span=x.high-x.low; body=abs(x.close-x.open); out=[]
    if span<=0: return out
    lower=min(x.open,x.close)-x.low; upper=x.high-max(x.open,x.close)
    if body<=span/3 and lower>=2*span/3 and lower>=2*body: out.append(('pin',1))
    if body<=span/3 and upper>=2*span/3 and upper>=2*body: out.append(('pin',-1))
    if p.close<p.open and x.close>x.open and x.open<=p.close and x.close>=p.open: out.append(('engulf',1))
    if p.close>p.open and x.close<x.open and x.open>=p.close and x.close<=p.open: out.append(('engulf',-1))
    inside=p.high<mother.high and p.low>mother.low
    if inside and x.close>mother.high: out.append(('inside_breakout',1))
    if inside and x.close<mother.low: out.append(('inside_breakout',-1))
    if inside and x.low<mother.low and mother.low<x.close<mother.high and x.close>x.open: out.append(('fakey',1))
    if inside and x.high>mother.high and mother.low<x.close<mother.high and x.close<x.open: out.append(('fakey',-1))
    return out


def weekly(daily):
    result=daily.resample('W-MON',label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last'})
    count=daily.close.resample('W-MON',label='left',closed='left').count()
    return result.loc[count==7]


def decide(entry_bars,daily,tick,c,now):
    hours=1 if c['timeframe']=='H1' else 4
    last_close=now.floor(f'{hours}h')
    d=entry_bars.loc[entry_bars.index+pd.Timedelta(hours=hours)<=last_close]
    daily=daily.loc[daily.index+pd.Timedelta(days=1)<=now]
    validate(d,hours); validate(daily,24)
    closed=d.index[-1]+pd.Timedelta(hours=hours)
    def wait(reason): return Decision('WAIT',reason,closed)
    if closed!=last_close: return wait('latest closed candle is missing')
    if (now-closed).total_seconds()>c['maximum_signal_age_seconds']: return wait('entry window expired; no historical replay')
    quote_time=pd.to_datetime(tick['epoch'],unit='s',utc=True)
    if abs((now-quote_time).total_seconds())>c['maximum_quote_age_seconds']: return wait('quote stale')
    if not all(np.isfinite(tick[k]) and tick[k]>0 for k in ['bid','ask']) or tick['ask']<tick['bid']: return wait('invalid bid/ask')
    direction,highs,lows=context(d,c); day,_,_=context(daily,c)
    if direction==0 or day!=direction: return wait('entry and Daily structure do not confirm the same trend')
    if hours==4:
        week,_,_=context(weekly(daily),c)
        if week!=direction: return wait('Weekly context does not confirm H4')
    matches=[p for p in patterns(d) if p[0] in c['patterns'] and p[1]==direction]
    if not matches: return wait('no closed-candle pattern with the trend')
    previous=d.close.shift(); tr=pd.concat([d.high-d.low,(d.high-previous).abs(),(d.low-previous).abs()],axis=1).max(axis=1)
    atr=float(tr.rolling(c['atr_period']).mean().iloc[-1]); bar=d.iloc[-1]
    if atr<=0 or tick['ask']-tick['bid']>c['maximum_spread_atr']*atr: return wait('spread exceeds limit')
    entry=float(tick['ask'] if direction==1 else tick['bid'])
    if abs(entry-bar.close)>c['maximum_entry_move_atr']*atr: return wait('price moved too far from signal close')
    tolerance=c['level_tolerance_atr']*atr
    ma8=float(d.close.rolling(c['sma_fast']).mean().iloc[-1]); ma21=float(d.close.rolling(c['sma_slow']).mean().iloc[-1])
    touches=[f'SMA{period}' for period,value in [(c['sma_fast'],ma8),(c['sma_slow'],ma21)] if bar.low-tolerance<=value<=bar.high+tolerance]
    level_values=(lows if direction==1 else highs).dropna().to_numpy()
    touched=[v for v in level_values if abs((bar.low if direction==1 else bar.high)-v)<=tolerance]
    if not touches and not touched: return wait('pattern is away from known levels and moving averages')
    pattern=matches[0][0]
    if pattern=='inside_breakout':
        edge=float(d.low.iloc[-3] if direction==1 else d.high.iloc[-3])
    else: edge=float(bar.low if direction==1 else bar.high)
    stop=edge-direction*c['stop_buffer_atr']*atr; risk=direction*(entry-stop)
    if risk<=tick['ask']-tick['bid']: return wait('stop passed or too close')
    targets=highs.dropna().to_numpy() if direction==1 else lows.dropna().to_numpy()
    targets=[float(v) for v in targets if direction*(v-entry)>0]
    if not targets: return wait('no known next target level')
    target=min(targets) if direction==1 else max(targets); rr=direction*(target-entry)/risk
    if rr<c['minimum_reward_risk']: return wait('next level offers less than the minimum reward/risk')
    confluence=touches+(['confirmed support' if direction==1 else 'confirmed resistance'] if touched else [])
    return Decision('BUY' if direction==1 else 'SELL','trend + level + closed pattern',closed,pattern,entry,stop,target,rr,
                    'Daily '+('up' if day==1 else 'down')+(' + Weekly confirmation' if hours==4 else ''),
                    ', '.join(confluence),closed+pd.Timedelta(seconds=c['maximum_signal_age_seconds']),
                    float(bar.close)+direction*c['maximum_entry_move_atr']*atr)


def message(s,c,source):
    quantity=c['example_planned_risk_usd']/abs(s.entry-s.stop)
    return (f'BTCUSD {s.side} | {c["timeframe"]} | {s.pattern}\n'
            f'{s.context} | {s.confluence}\nEntry: {s.entry:,.3f}\nSL: {s.stop:,.3f}\nTP: {s.target:,.3f}\nR:R 1:{s.rr:.2f}\n'
            f'Skip if price is already {"above" if s.side=="BUY" else "below"}: {s.skip_level:,.3f}\n'
            f'Closed: {s.closed:%Y-%m-%d %H:%M} UTC | expires {s.expires:%H:%M} UTC\n'
            f'Example ${c["example_balance_usd"]:g} account, ${c["example_planned_risk_usd"]:.2f} planned risk: {quantity:.6f} BTC before costs. BTC = risk USD / |entry - SL|; MT5 lots depend on contract.\n'
            f'Source: {source}\nEXPERIMENTAL SIGNAL ONLY. Verify broker price, spread and contract. No orders.')


def exit_reason(watch,tick,c,now,bars=None,daily=None):
    """Advisories for a sent setup, never claims to observe an actual position."""
    if abs(now.timestamp()-tick['epoch'])>c['maximum_quote_age_seconds']: return None
    if not all(np.isfinite(tick[k]) and tick[k]>0 for k in ('bid','ask')) or tick['ask']<tick['bid']: return None
    direction=1 if watch['side']=='BUY' else -1
    executable=tick['bid'] if direction==1 else tick['ask']
    if direction*(executable-watch['stop'])<=0: return 'STOP LEVEL REACHED — review closing if still in this setup'
    if direction*(executable-watch['target'])>=0: return 'TARGET REACHED — review taking profit if still in this setup'
    if (now-pd.Timestamp(watch['opened'])).total_seconds()>=c['exit_watch_max_hours']*3600:
        return 'WATCH EXPIRED — this setup is no longer monitored'
    if bars is None: return None
    hours=1 if c['timeframe']=='H1' else 4
    closed=now.floor(f'{hours}h')
    d=bars.loc[bars.index+pd.Timedelta(hours=hours)<=closed]
    validate(d,hours)
    if d.index[-1]+pd.Timedelta(hours=hours)!=closed: return None
    if closed<=pd.Timestamp(watch['closed']): return None
    if (now-closed).total_seconds()>c['maximum_signal_age_seconds']: return None
    opposite=any(side==-direction and name in c['patterns'] for name,side in patterns(d))
    sma=float(d.close.rolling(c['sma_slow']).mean().iloc[-1])
    weakened=direction*(float(d.close.iloc[-1])-sma)<0
    trend,_,_=context(d,c)
    if opposite and (weakened or trend==-direction):
        return 'POSSIBLE REVERSAL — opposing closed pattern + weakening trend; review closing'
    if daily is not None:
        daily=daily.loc[daily.index+pd.Timedelta(days=1)<=now]; validate(daily,24)
        higher,_,_=context(daily,c)
        if trend==-direction and higher==-direction:
            return 'TREND REVERSED — entry and Daily structure now oppose the setup; review closing'
    return None
