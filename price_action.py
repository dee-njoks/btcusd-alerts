"""Closed-candle, signal-only port of the supplied MQL5 core. No order API."""
from collections import namedtuple
import math
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

Bar=namedtuple('Bar','open high low close')


def config():
    c=yaml.safe_load(Path('price_action.yml').read_text())
    if not isinstance(c.get('enabled'),bool) or c.get('paper_only') is not True:
        raise ValueError('Price action must be explicitly paper-only')
    if c.get('symbol')!='cryBTCUSD': raise ValueError('Unsupported price-action symbol')
    for key in ('reward_multiple','risk_percent','example_balance','max_spread_atr','max_price_move_atr','max_signal_age_seconds','max_quote_age_seconds','max_wait_seconds','cooldown_minutes','error_cooldown_hours'):
        if type(c.get(key)) not in (int,float) or not math.isfinite(c[key]) or c[key]<=0: raise ValueError('Invalid price-action parameter: '+key)
    if c['risk_percent']>2 or c['max_signal_age_seconds']>30 or c['max_wait_seconds']>305:
        raise ValueError('Risk/freshness/wait settings exceed permitted bounds')
    return c


def top(b,i,d): return b[i].high if d==1 else -b[i].low
def bottom(b,i,d): return b[i].low if d==1 else -b[i].high
def ceiling(b,first,count,d): return max(top(b,i,d) for i in range(first,first+count))


def strong(b,i,d):
    r=b[i].high-b[i].low
    return r>0 and d*(b[i].close-b[i].open)>=.55*r and top(b,i,d)-d*b[i].close<=.25*r


def core_setup(b,d,h,m,atr):
    if atr<=0 or not strong(b,1,d) or b[1].high-b[1].low>2.5*atr: return 0
    close=d*b[1].close; pad=.1*atr
    if h==d and m==d:
        level=ceiling(b,3,20,d)
        if strong(b,2,d) and d*b[2].close>level+pad and close>top(b,2,d): return 1
        pivot=2
        for i in range(3,10):
            if top(b,i,d)>top(b,pivot,d): pivot=i
        if pivot>=4 and top(b,1,d)>top(b,2,d) and top(b,2,d)<=top(b,3,d) and close>top(b,2,d) and close<top(b,pivot,d):
            attempts=sum(top(b,j,d)>top(b,j+1,d) and top(b,j+1,d)<=top(b,j+2,d) for j in range(pivot-1,1,-1))
            if attempts==1: return 3
    if h==-d or m==-d: return 0
    edge=-ceiling(b,3,20,-d)
    if d*b[2].close<edge-pad and close>edge+pad and close>top(b,2,d): return 2
    return 0


def bias(closed):
    if len(closed)<101: raise ValueError('Need 101 closed higher-timeframe bars')
    values=closed.close.iloc[-101:].to_numpy(); ema=float(values[0]); old=ema
    for j,value in enumerate(values[1:],start=1):
        ema+=(value-ema)*2/21
        if j==97: old=ema  # source series index 4
    return 1 if values[-1]>ema and ema>old else (-1 if values[-1]<ema and ema<old else 0)


def aggregate(closed,minutes):
    d=closed.resample(f'{minutes}min',origin='epoch').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'})
    count=closed.close.resample(f'{minutes}min',origin='epoch').count()
    return d.loc[count==minutes//5]


def decide(raw,tick,c,now):
    qtime=pd.to_datetime(int(tick['epoch']),unit='s',utc=True)
    close_time=qtime.floor('5min')
    age=(qtime-close_time).total_seconds()
    wall_age=(now-close_time).total_seconds()
    if not 0<=age<=c['max_signal_age_seconds'] or not 0<=wall_age<=c['max_signal_age_seconds'] or abs((now-qtime).total_seconds())>c['max_quote_age_seconds']:
        return None,'expired or stale quote'
    d=raw.loc[raw.index+pd.Timedelta(minutes=5)<=close_time]
    if len(d)<1224 or d.index[-1]+pd.Timedelta(minutes=5)!=close_time:
        return None,'insufficient or stale M5 history'
    if not (d.index.to_series().diff().dropna()==pd.Timedelta(minutes=5)).all(): return None,'gaps in M5 history'
    h1=aggregate(d,60); m15=aggregate(d,15)
    h=bias(h1); m=bias(m15)
    b=[None]+[Bar(*r) for r in d[['open','high','low','close']].iloc[-22:][::-1].itertuples(index=False,name=None)]
    atr=sum(max(b[i].high,b[i+1].close)-min(b[i].low,b[i+1].close) for i in range(2,16))/14
    ask=float(tick['ask']); bid=float(tick['bid'])
    if not all(math.isfinite(v) and v>0 for v in (ask,bid,atr)) or ask<bid or ask-bid>c['max_spread_atr']*atr:
        return None,'public spread or volatility filter'
    side=1; kind=core_setup(b,1,h,m,atr)
    if not kind: side=-1; kind=core_setup(b,-1,h,m,atr)
    if not kind: return None,'no confirmed setup'
    entry=ask if side==1 else bid
    if abs(entry-b[1].close)>c['max_price_move_atr']*atr: return None,'price moved'
    pip=int(tick['pip_size'])
    if not 0<=pip<=8: return None,'invalid public precision'
    step=10**(-pip)
    anchor=-ceiling(b,1,5 if kind==3 else 2,-side)
    sl=side*math.floor((anchor-.2*atr)/step)*step
    distance=side*(entry-sl)
    tp=side*math.ceil((side*entry+c['reward_multiple']*distance)/step)*step
    if sl<=0 or tp<=0 or distance<=ask-bid or distance>4*atr: return None,'stop distance'
    name={1:'breakout + follow-through',2:'failed breakout',3:'High 2' if side==1 else 'Low 2'}[kind]
    return dict(side=side,kind=kind,name=name,entry=entry,sl=sl,tp=tp,atr=atr,
                h1=h,m15=m,close=close_time,expires=close_time+pd.Timedelta(seconds=c['max_signal_age_seconds']),
                skip=b[1].close+side*c['max_price_move_atr']*atr,
                entry_low=b[1].close-c['max_price_move_atr']*atr,
                entry_high=b[1].close+c['max_price_move_atr']*atr,
                quantity=c['example_balance']*c['risk_percent']/100/distance,
                max_spread=c['max_spread_atr']*atr),'setup'


def message(s,c):
    direction='BUY' if s['side']==1 else 'SELL'
    trend=lambda value:{1:'up',-1:'down',0:'mixed'}[value]
    return (f"EXPERIMENTAL — PAPER ONLY\nBTCUSD {direction} | M5 | {s['name']}\n"
            f"H1 {trend(s['h1'])} | M15 {trend(s['m15'])}\n"
            f"Entry: {s['entry']:,.3f}\nSL: {s['sl']:,.3f}\nTP: {s['tp']:,.3f}\nR:R 1:{c['reward_multiple']:g}\n"
            f"Skip outside {s['entry_low']:,.3f}–{s['entry_high']:,.3f}; MT5 spread must be <= {s['max_spread']:.3f}.\n"
            f"Example ${c['example_balance']:g} at {c['risk_percent']:g}% risk: {s['quantity']:.6f} BTC before costs.\n"
            'Formula: balance × risk fraction / |entry − SL|. Check broker BTC-per-lot.\n'
            f"Closed {s['close']:%Y-%m-%d %H:%M:%S} UTC; expires {s['expires']:%H:%M:%S} UTC.\n"
            'Source: Deriv PUBLIC cryBTCUSD; not your MT5 account feed. Verify MT5 price, spread, stop rules and existing positions. No orders.')
