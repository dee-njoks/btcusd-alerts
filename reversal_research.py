"""Separate exploratory M5 reversal study. Does not modify or send live alerts."""
import json
from pathlib import Path
import hashlib
from collections import Counter
import numpy as np
import pandas as pd
from market import frame
from strategy import wilder
from price_action import aggregate

PLAN={'risk':.005,'fee':.001,'slippage':.0005,'spread':1.5,'atr_stop':1.5,'target_r':2,
      'daily_message_cap':10,
      'cooldown_minutes':30,'split':[.5,.25,.25],'minimum_total_trades':100,'minimum_final_trades':30,
      'minimum_pf':1.3,'maximum_dd':.3,'note':'Exploratory short history cannot establish original multi-year/robustness qualification. No automatic live promotion. Missing-data gaps: charge any open position a stop, then require 500 consecutive M5 bars of warm-up.'}


def candidates():
    return [dict(id=f'rejection_{band}_{trend}',family='rejection',band=band,m15_filter=trend) for band in (.25,.5) for trend in (True,False)]+[
        dict(id='rsi_35_65',family='rsi',threshold=35),dict(id='rsi_40_60',family='rsi',threshold=40)]


def features(raw,c):
    d=raw.copy(); previous=d.close.shift()
    tr=pd.concat([d.high-d.low,(d.high-previous).abs(),(d.low-previous).abs()],axis=1).max(axis=1)
    atr=wilder(tr,14); direction=pd.Series(0,index=d.index)
    if c['family']=='rejection':
        low=d.low.shift().rolling(20).min(); high=d.high.shift().rolling(20).max()
        span=d.high-d.low; body=(d.close-d.open).abs()
        buy=(d.low<=low+c['band']*atr)&(d.close>d.open)&(d.close>d.close.shift())&(d.close>=d.low+.6*span)&(body>=.2*span)
        sell=(d.high>=high-c['band']*atr)&(d.close<d.open)&(d.close<d.close.shift())&(d.close<=d.low+.4*span)&(body>=.2*span)
        if c['m15_filter']:
            m=aggregate(d,15); ema=m.close.ewm(span=20,adjust=False,min_periods=100).mean()
            # Shift availability to the M15 close before forwarding to M5 closes.
            trend=(m.close-ema); trend.index+=pd.Timedelta(minutes=15)
            at_close=trend.reindex(d.index+pd.Timedelta(minutes=5),method='ffill').to_numpy()
            buy &= at_close>0; sell &= at_close<0
        direction.loc[buy]=1; direction.loc[sell]=-1
    else:
        change=d.close.diff(); gain=wilder(change.clip(lower=0),14); loss=wilder(-change.clip(upper=0),14)
        rsi=100-100/(1+gain/loss); rsi.loc[(gain==0)&(loss==0)]=50
        threshold=c['threshold']
        direction.loc[(rsi.shift()<=threshold)&(rsi>threshold)&(d.close>d.open)]=1
        direction.loc[(rsi.shift()>=100-threshold)&(rsi<100-threshold)&(d.close<d.open)]=-1
    continuous=d.index.to_series().diff().eq(pd.Timedelta(minutes=5))
    run=continuous.groupby((~continuous).cumsum()).cumcount()
    direction.loc[run<500]=0
    d['atr']=atr; d['direction']=direction
    return d


def simulate(d,start,end):
    equity=1000.; peak=equity; dd=0.; pos=None; last_signal=None; trades=[]; alerts=0; gaps=0; fees=0.
    daily=Counter()
    times=d.index; a={k:d[k].to_numpy() for k in ['open','high','low','close','atr','direction']}
    indices=np.flatnonzero((times>=start)&(times<end)); half=PLAN['spread']/2
    def close(rawexit,stamp,reason):
        nonlocal equity,pos,fees
        p=pos; fill=rawexit*(1-p['side']*PLAN['slippage']); charge=p['qty']*fill*PLAN['fee']
        equity+=p['side']*p['qty']*(fill-p['fill'])-charge; fees+=charge
        pnl=equity-p['before']
        trades.append(dict(entry=str(p['time']),exit=str(stamp),side=p['side'],reason=reason,pnl=pnl,r=pnl/p['risk'],entry_price=p['fill'],sl=p['sl'],tp=p['tp']))
        pos=None
    for j in indices:
        t=times[j]
        contiguous=j>0 and t-times[j-1]==pd.Timedelta(minutes=5)
        if pos and not contiguous:
            rawstop=min(a['open'][j]-half,pos['sl']) if pos['side']==1 else max(a['open'][j]+half,pos['sl'])
            close(rawstop,t,'gap_assumed_SL'); gaps+=1
        if contiguous and a['direction'][j-1] and np.isfinite(a['atr'][j-1]):
            side=int(a['direction'][j-1]); distance=PLAN['atr_stop']*a['atr'][j-1]
            quoted=a['open'][j]+side*half
            sl=a['close'][j-1]-side*distance; tp=a['close'][j-1]+side*PLAN['target_r']*distance
            if quoted>0 and side*(quoted-sl)>0 and side*(tp-quoted)>0 and daily[t.strftime('%Y-%m-%d')]<PLAN['daily_message_cap'] and PLAN['spread']<=.15*a['atr'][j-1] and (not last_signal or (t-last_signal).total_seconds()>=PLAN['cooldown_minutes']*60):
                last_signal=t; alerts+=1; daily[t.strftime('%Y-%m-%d')]+=1
                if pos is None and equity>0:
                    qty=equity*PLAN['risk']/abs(quoted-sl); fill=quoted*(1+side*PLAN['slippage']); charge=qty*fill*PLAN['fee']
                    pos=dict(side=side,fill=fill,qty=qty,risk=qty*abs(quoted-sl),sl=sl,tp=tp,before=equity,time=t)
                    equity-=charge; fees+=charge
        if pos:
            p=pos; side=p['side']; lo=a['low'][j]-side*half; hi=a['high'][j]-side*half
            stop=lo<=p['sl'] if side==1 else hi>=p['sl']; target=hi>=p['tp'] if side==1 else lo<=p['tp']
            if stop:
                op=a['open'][j]-side*half
                close(min(op,p['sl']) if side==1 else max(op,p['sl']),t+pd.Timedelta(minutes=5),'SL')
            elif target: close(p['tp'],t+pd.Timedelta(minutes=5),'TP')
            elif j==indices[-1]: close(a['close'][j]-side*half,end,'split_end')
        mark=equity if pos is None else equity+pos['side']*pos['qty']*(a['close'][j]-pos['side']*half-pos['fill'])
        peak=max(peak,mark); dd=max(dd,(peak-mark)/peak)
    pnl=np.array([r['pnl'] for r in trades]); rs=np.array([r['r'] for r in trades]); loss=-pnl[pnl<0].sum()
    return dict(trades=len(trades),alerts=alerts,win_rate=float((pnl>0).mean()) if len(pnl) else 0,
                average_r=float(rs.mean()) if len(rs) else 0,pf=float(pnl[pnl>0].sum()/loss) if loss else 0,
                drawdown=dd,return_pct=(equity/1000-1)*100,ending_balance=equity,fees=fees,gap_stops=gaps),trades


def main():
    root=Path('reports/looser_reversals'); root.mkdir(exist_ok=True)
    seal=root/'results.json'
    if seal.exists(): raise RuntimeError('Study sealed: do not retune this holdout')
    rows=json.loads(Path('data/looser_deriv_m5.json').read_text()); unique={int(r['epoch']):r for r in rows if int(r['epoch'])%300==0}
    raw=frame([[t,r['open'],r['high'],r['low'],r['close'],0] for t,r in sorted(unique.items())])
    # The final cached row may be the partial candle clipped at the original
    # request's end boundary. Time passing must never make that row "closed".
    cutoff=min(pd.Timestamp.now(tz='UTC').floor('5min'),raw.index[-1].floor('5min'))
    raw=raw.loc[raw.index+pd.Timedelta(minutes=5)<=cutoff]
    start=raw.index[500]; end=raw.index[-1]+pd.Timedelta(minutes=5)
    one=(start+(end-start)*.5).floor('5min'); two=(start+(end-start)*.75).floor('5min')
    results=[]
    for c in candidates():
        d=features(raw.loc[raw.index<two],c)
        tr,_=simulate(d,start,one); va,_=simulate(d,one,two)
        results.append(dict(candidate=c,train=tr,validate=va))
    chosen=max(results,key=lambda r:(min(r['train']['pf'],r['validate']['pf']),r['validate']['average_r']))
    (root/'frozen_selection.json').write_text(json.dumps({'plan':PLAN,'results':results,'chosen':chosen['candidate'],'bounds':[str(x) for x in [start,one,two,end]]},indent=2)+'\n')
    # Exactly one selected strategy sees its final evaluation. No retuning below.
    test,trades=simulate(features(raw,chosen['candidate']),two,end)
    output=dict(plan=PLAN,bounds=[str(x) for x in [start,one,two,end]],rows=len(raw),gaps=int((raw.index.to_series().diff().dropna()>pd.Timedelta(minutes=5)).sum()),
                data_hash=hashlib.sha256(Path('data/looser_deriv_m5.json').read_bytes()).hexdigest(),results=results,chosen=chosen['candidate'],final=test,
                qualified=False,qualification_note='Short exploratory sample cannot meet original multi-year and robustness requirements; no live promotion.')
    seal.write_text(json.dumps(output,indent=2)+'\n'); pd.DataFrame(trades).to_csv(root/'chosen_final_trades.csv',index=False)
    lines=['# Looser M5 reversal study','',f'Deriv public cryBTCUSD: {raw.index[0]} to {end}; {len(raw):,} M5 bars; {output["gaps"]} missing-data intervals.',
           f'Train: {start} to {one}; validation to {two}; final to {end}. Six fixed variants; no optimizing the two example timestamps. Only one selected candidate evaluated on final; the invalidated preliminary run and corrected rerun are disclosed below.',
           '', 'These are attempts to confirm a reversal near an already-observed recent extreme, not predictions of the eventual absolute high/low.',
           '', 'Rejection: 20-bar prior high/low, within 0.25/0.5 ATR; body >=20% of range, closing in the upper/lower 40%, with bullish/bearish close and previous-close confirmation. Each band tested with M15 EMA20 alignment or no trend filter. RSI: cross above 35/40 or below 65/60 with candle direction; no H1 gate.',
           '', 'Entry: next M5 open. Fixed 1.5 ATR stop, 2R target, 0.5% equity risk before costs, one position, 30-minute alert cooldown. Fees 0.10% + adverse slippage 0.05% per side; assumed $1.50 spread, not historical MT5 spread. SL first on ambiguity; adverse gaps. Open positions spanning missing data charged a stop; 500-bar warm-up after gaps. Split-end positions close.',
           '', '| Candidate | Split | Trades | Alerts | Win rate | Average R | PF | DD | Equity return |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    def line(name,split,r): return f"| {name} | {split} | {r['trades']} | {r['alerts']} | {r['win_rate']:.1%} | {r['average_r']:.3f} | {r['pf']:.3f} | {r['drawdown']:.1%} | {r['return_pct']:.1f}% |"
    for r in results:
        lines += [line(r['candidate']['id'],'train',r['train']),line(r['candidate']['id'],'validate',r['validate'])]
    lines += ['',f"Frozen selection: **{chosen['candidate']['id']}**, highest minimum train/validation PF; tie-break validation average R. Unselected final results withheld.",'', '| Candidate | Split | Trades | Alerts | Win rate | Average R | PF | DD | Equity return |','|---|---|---:|---:|---:|---:|---:|---:|---:|',line(chosen['candidate']['id'],'FINAL',test),
           '', '**No live-rule change or strategy promotion.** '+output['qualification_note'],
           'Quality-control disclosure: the preliminary run was invalidated because it included two off-grid partial API records and omitted the existing daily alert cap. The corrected run removes those records and enforces 10 alerts/day, with unchanged six candidate definitions, costs, risk, selection and split proportions. Preliminary results are retained in invalidated_pagination_run.json. The final period had therefore already been glimpsed; this corrected exploratory rerun is not a pristine holdout. Other alert types would reduce the available cap in actual operation.',
              'The original multi-year criteria cannot be established on this short M5 sample. Historical prices on previously discussed dates were already seen; this is exploratory rule evaluation, not a genuinely new future-market holdout. Fees/spread assumptions are not verified Deriv MT5 costs. Leverage, broker minimum lots, margin, financing and GitHub/phone delays are not modeled. Higher alert frequency does not imply better returns. Never force trades to meet a message quota.']
    (root/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'chosen':chosen['candidate'],'train':chosen['train'],'validate':chosen['validate'],'final':test,'live_changed':False},indent=2))


if __name__=='__main__': main()
