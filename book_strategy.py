"""Testable book-inspired rules; no broker/account/execution/Telegram methods."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from strategy import resample,wilder


def settings(): return json.loads(Path('book_strategy.json').read_text())


def trend(d,c):
    fast=d.close.rolling(c['sma_fast']).mean(); slow=d.close.rolling(c['sma_slow']).mean()
    sign=np.select([(fast>slow)&(slow>slow.shift(c['slope_bars'])),
                    (fast<slow)&(slow<slow.shift(c['slope_bars']))],[1,-1],0)
    return pd.Series(sign,index=d.index),fast,slow


def pin_flags(d,c):
    span=d.high-d.low; body=(d.close-d.open).abs()
    lower=d[['open','close']].min(axis=1)-d.low
    upper=d.high-d[['open','close']].max(axis=1)
    valid=(span>0)&(body<=span*c['pin_body_max_range_fraction'])
    buy=valid&(lower>=span*c['pin_tail_min_range_fraction'])&(lower>=body*c['pin_tail_min_body_multiple'])
    sell=valid&(upper>=span*c['pin_tail_min_range_fraction'])&(upper>=body*c['pin_tail_min_body_multiple'])
    return buy,sell


def engulf_flags(d):
    buy=(d.close>d.open)&(d.close.shift()<d.open.shift())&(d.open<=d.close.shift())&(d.close>=d.open.shift())
    sell=(d.close<d.open)&(d.close.shift()>d.open.shift())&(d.open>=d.close.shift())&(d.close<=d.open.shift())
    return buy,sell


def available(sign,close_times):
    # Index carries the close/availability time, never the higher-timeframe open.
    return sign.reindex(close_times,method='ffill').fillna(0).to_numpy()


def features(raw,hours,pattern,c):
    d=resample(raw,hours).copy(); closed=d.index+pd.Timedelta(hours=hours)
    local,fast,slow=trend(d,c)
    daily=resample(raw,24); ds,_,_=trend(daily,c); ds.index+=pd.Timedelta(days=1)
    context=available(ds,closed)
    if hours==4:
        weekly=raw.resample('W-MON',label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'})
        counts=raw.close.resample('W-MON',label='left',closed='left').count()
        weekly=weekly.loc[counts==168]; ws,_,_=trend(weekly,c); ws.index+=pd.Timedelta(days=7)
        weekly_context=available(ws,closed)
    else: weekly_context=context
    prev=d.close.shift(); tr=pd.concat([d.high-d.low,(d.high-prev).abs(),(d.low-prev).abs()],axis=1).max(axis=1)
    atr=wilder(tr,c['atr_period']); tolerance=atr*c['level_tolerance_atr']
    support=d.low.shift().rolling(c['level_lookback']).min()
    resistance=d.high.shift().rolling(c['level_lookback']).max()
    near_ma=((d.low<=fast+tolerance)&(d.high>=fast-tolerance))|((d.low<=slow+tolerance)&(d.high>=slow-tolerance))
    near_support=(d.low-support).abs()<=tolerance; near_resistance=(d.high-resistance).abs()<=tolerance
    buy,sell=pin_flags(d,c) if pattern=='pin' else engulf_flags(d)
    d['direction']=np.select([buy&(local==1)&(context==1)&(weekly_context==1)&(near_ma|near_support),
                              sell&(local==-1)&(context==-1)&(weekly_context==-1)&(near_ma|near_resistance)],[1,-1],0)
    d['sl_buy']=d.low-c['stop_buffer_atr']*atr
    d['sl_sell']=d.high+c['stop_buffer_atr']*atr
    d['resistance']=d.high.shift().rolling(c['target_room_lookback']).max()
    d['support']=d.low.shift().rolling(c['target_room_lookback']).min()
    return d


def cash_plan(side,entry,stop,c,target):
    fee=c['fee_per_side']; slip=c['slippage_per_side']; fill=entry*(1+side*slip)
    stop_fill=stop*(1-side*slip)
    loss=-(side*(stop_fill-fill)-fee*(fill+stop_fill))
    if loss<=0 or side*(entry-stop)<=0: return None
    qty=c['planned_net_stop_usd']/loss
    tp=((target/qty+(1+fee)*fill)/((1-fee)*(1-slip)) if side==1 else
        ((1-fee)*fill-target/qty)/((1+fee)*(1+slip)))
    if qty<=0 or tp<=0 or side*(tp-entry)<=0: return None
    return dict(side=side,entry=fill,stop=stop,tp=tp,qty=qty)


def simulate(d,hours,start,end,c,target):
    equity=1000.; curve=[equity]; p=None; trades=[]; skips=0; patterns=0
    day=None; losses=consecutive=0; daily_loss=0.; utc_counts={}
    def close(price,t,reason):
        nonlocal equity,p,losses,consecutive,daily_loss
        fill=price*(1-p['side']*c['slippage_per_side'])
        equity+=p['side']*p['qty']*(fill-p['entry'])-p['qty']*fill*c['fee_per_side']
        pnl=equity-p['before']; loss=pnl< -1e-10
        if loss: losses+=1; consecutive+=1; daily_loss+=-pnl
        else: consecutive=0
        trades.append(dict(entry=str(p['time']),exit=str(t),side=p['side'],reason=reason,pnl=pnl,net_r=pnl/c['planned_net_stop_usd'],qty=p['qty']))
        p=None
    indices=np.flatnonzero((d.index>=start)&(d.index+pd.Timedelta(hours=hours)<=end))
    half=c['assumed_full_spread_usd']/2
    for j in indices:
        t=d.index[j]; today=t.tz_convert('Africa/Nairobi').strftime('%Y-%m-%d')
        if day!=today: day=today; losses=consecutive=0; daily_loss=0.
        if j>0 and d.direction.iloc[j-1] and d.index[j-1]+pd.Timedelta(hours=hours)==t:
            patterns+=1
            if p is None and losses<c['maximum_losing_trades_per_EAT_day'] and consecutive<c['maximum_consecutive_losses_per_EAT_day'] and daily_loss<c['maximum_planned_daily_loss_usd']-1e-9 and utc_counts.get(t.strftime('%Y-%m-%d'),0)<c['maximum_alerts_per_UTC_day']:
                side=int(d.direction.iloc[j-1]); row=d.iloc[j-1]; entry=float(d.open.iloc[j])+side*half
                plan=cash_plan(side,entry,float(row.sl_buy if side==1 else row.sl_sell),c,target)
                room=plan is not None and (plan['tp']<=row.resistance if side==1 else plan['tp']>=row.support)
                if not room: skips+=1
                else:
                    p={**plan,'before':equity,'time':t}; equity-=p['qty']*p['entry']*c['fee_per_side']
                    key=t.strftime('%Y-%m-%d'); utc_counts[key]=utc_counts.get(key,0)+1
        if p:
            b=d.iloc[j]; side=p['side']; lo=b.low-side*half; hi=b.high-side*half; op=b.open-side*half
            stop=lo<=p['stop'] if side==1 else hi>=p['stop']; tp=hi>=p['tp'] if side==1 else lo<=p['tp']
            if stop: close(min(op,p['stop']) if side==1 else max(op,p['stop']),t+pd.Timedelta(hours=hours),'SL')
            elif tp: close(p['tp'],t+pd.Timedelta(hours=hours),'TP')
            elif j==indices[-1]: close(b.close-side*half,end,'split_end')
        mark=equity if p is None else equity+p['side']*p['qty']*(d.close.iloc[j]-p['side']*half-p['entry'])
        curve.append(mark)
    pnl=np.array([t['pnl'] for t in trades]); peak=np.maximum.accumulate(curve); loss=-pnl[pnl<0].sum()
    return dict(trades=len(trades),win_rate=float((pnl>0).mean()) if len(pnl) else 0,
                pf=float(pnl[pnl>0].sum()/loss) if loss else None,pnl=equity-1000,ending_balance=equity,
                max_close_drawdown=float(np.max((peak-np.array(curve))/peak)),pattern_signals=patterns,target_room_skips=skips),trades
