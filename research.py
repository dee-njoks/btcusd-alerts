"""Preregistered causal strategy screen and single-candidate locked final test."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from backtest import history
from market import frame,get_json
from strategy import wilder,resample

PLAN=Path('research_plan.json')
ROOT=Path('reports/research')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def catalog():
    out=[]
    for h in (4,24):
        for n in (20,40,55):
            out.append(dict(family='donchian',hours=h,n=n,stop=2.0))
        for fast,slow in ((20,50),(50,200)):
            for stop in (2.,3.):
                out.append(dict(family='ema',hours=h,fast=fast,slow=slow,stop=stop))
        for n in (10,20):
            for threshold in (.02,.04):
                out.append(dict(family='momentum',hours=h,n=n,threshold=threshold,stop=2.0))
        for lookback in (120,252):
            for stop in (2.,3.):
                out.append(dict(family='squeeze',hours=h,n=20,lookback=lookback,quantile=.2,stop=stop))
    for i,c in enumerate(out):
        c['id']=f'{c["family"]}_{c["hours"]}H_{i+1:02d}'
    return out


def dataset(plan):
    d=history()
    d=d.loc[d.index+pd.Timedelta(hours=1)<=pd.Timestamp(plan['data_cutoff_utc'])]
    missing=pd.date_range(d.index[0],d.index[-1],freq='h').difference(d.index)
    repair=Path('data/research_repairs.csv')
    if repair.exists():
        patch=pd.read_csv(repair,index_col=0,parse_dates=True)
        patch.index=pd.to_datetime(patch.index,utc=True)
    else:
        chunks=[]
        boundaries=np.flatnonzero(missing.to_series().diff().iloc[1:].to_numpy()!=pd.Timedelta(hours=1))+1
        for group in np.split(missing,boundaries):
            for pos in range(0,len(group),1000):
                part=group[pos:pos+1000]
                if not len(part): continue
                data=get_json('https://www.bitstamp.net/api/v2/ohlc/btcusd/',
                              {'step':3600,'limit':len(part),'start':int(part[0].timestamp())})
                chunks += [[int(r['timestamp']),r['open'],r['high'],r['low'],r['close'],r['volume']] for r in data['data']['ohlc']]
        patch=frame(chunks) if chunks else d.iloc[:0]
        patch.to_csv(repair)
    d=pd.concat([d,patch.loc[patch.index.isin(missing)]]).sort_index()
    if d.index.has_duplicates or not (d.index.to_series().diff().dropna()==pd.Timedelta(hours=1)).all():
        raise ValueError('History must be contiguous and unique after same-exchange repairs')
    # All scored intervals start/end at UTC midnight; incomplete resampled bars removed.
    start=d.index[0].ceil('D'); end=(d.index[-1]+pd.Timedelta(hours=1)).floor('D')
    span=end-start
    split1=(start+span*.5).floor('D'); split2=(start+span*.75).floor('D')
    return d, [start,split1,split2,end]


def features(raw,c,plan):
    d=resample(raw,c['hours']).copy()
    close=d.close; prev=close.shift()
    tr=pd.concat([d.high-d.low,(d.high-prev).abs(),(d.low-prev).abs()],axis=1).max(axis=1)
    d['atr']=wilder(tr,plan['atr_period'])
    side=pd.Series(0,index=d.index)
    if c['family']=='donchian':
        high=d.high.shift().rolling(c['n']).max(); low=d.low.shift().rolling(c['n']).min()
        side.loc[(close>high)&(close.shift()<=high.shift())]=1
        side.loc[(close<low)&(close.shift()>=low.shift())]=-1
    elif c['family']=='ema':
        fast=close.ewm(span=c['fast'],adjust=False,min_periods=c['fast']).mean()
        slow=close.ewm(span=c['slow'],adjust=False,min_periods=c['slow']).mean()
        side.loc[(fast>slow)&(fast.shift()<=slow.shift())]=1
        side.loc[(fast<slow)&(fast.shift()>=slow.shift())]=-1
    elif c['family']=='momentum':
        roc=close/close.shift(c['n'])-1; threshold=c['threshold']
        side.loc[(roc>threshold)&(roc.shift()<=threshold)]=1
        side.loc[(roc< -threshold)&(roc.shift()>= -threshold)]=-1
    elif c['family']=='squeeze':
        mid=close.rolling(c['n']).mean(); sd=close.rolling(c['n']).std(ddof=0)
        upper=mid+2*sd; lower=mid-2*sd; width=(upper-lower)/mid
        tight=width.shift()<=width.rolling(c['lookback']).quantile(c['quantile']).shift()
        side.loc[tight&(close>upper.shift())&(close.shift()<=upper.shift())]=1
        side.loc[tight&(close<lower.shift())&(close.shift()>=lower.shift())]=-1
    else: raise ValueError('Unknown family')
    d['side']=side.where(d.atr>0,0)
    return d


def stats(trades,equity,initial):
    r=np.array([t['r'] for t in trades],dtype=float)
    pnl=np.array([t['pnl'] for t in trades],dtype=float)
    e=np.r_[initial,np.array(equity,dtype=float)]
    peak=np.maximum.accumulate(e)
    losses=-pnl[pnl<0].sum()
    return dict(trades=len(r),win_rate=float((r>0).mean()) if len(r) else 0.,
                average_r=float(r.mean()) if len(r) else 0.,
                profit_factor=float(pnl[pnl>0].sum()/losses) if losses else None,
                max_drawdown=float(np.max((peak-e)/peak)),
                return_pct=float((e[-1]/initial-1)*100),net_r=float(r.sum()))


def simulate(d,c,plan,start,end,return_curve=False):
    idx=d.index
    o,h,l,cl,at,signals=[d[k].to_numpy() for k in ('open','high','low','close','atr','side')]
    hours=c['hours']; fee=plan['fee_per_side']; slip=plan['slippage_per_side']
    equity=plan['initial_equity']; curve=[]; trades=[]; position=None
    valid=np.flatnonzero((idx>=start)&(idx+pd.Timedelta(hours=hours)<=end))
    for j in valid:
        # Enter only at next open, after the prior bar's signal was observable.
        if position is None and j>0 and idx[j-1]+pd.Timedelta(hours=hours)==idx[j] and idx[j]>=start and signals[j-1]:
            side=int(signals[j-1]); distance=c['stop']*at[j-1]
            sl=cl[j-1]-side*distance; tp=cl[j-1]+side*plan['reward_risk']*distance
            entry=o[j]*(1+side*slip)
            stopfill=sl*(1-side*slip)
            unitrisk=side*(entry-stopfill)+fee*(entry+stopfill)
            if side*(entry-sl)>0 and side*(tp-entry)>0 and unitrisk>0 and equity>0:
                qty=min(equity*plan['risk_fraction']/unitrisk,equity*plan['max_gross_leverage']/entry)
                risk=qty*unitrisk
                position=dict(side=side,entry=entry,sl=sl,tp=tp,qty=qty,risk=risk,
                              entry_fee=qty*entry*fee,entry_time=idx[j],initial_equity=equity)
                equity-=position['entry_fee']
        if position is None:
            curve.append(equity); continue
        p=position; side=p['side']; qty=p['qty']
        stop=l[j]<=p['sl'] if side==1 else h[j]>=p['sl']
        target=h[j]>=p['tp'] if side==1 else l[j]<=p['tp']
        rawexit=None; reason=None
        if stop:
            rawexit=min(o[j],p['sl']) if side==1 else max(o[j],p['sl']); reason='SL'
        elif target:
            rawexit=p['tp']; reason='TP'
        elif j==valid[-1]:
            rawexit=cl[j]; reason='split_end'
        # Worst observed intrabar equity: stop limits loss unless gapped; if both
        # touched, stop wins. Ignore post-exit extremes that cannot affect position.
        adverse=(min(o[j],p['sl']) if side==1 else max(o[j],p['sl'])) if stop else (l[j] if side==1 else h[j])
        curve.append(equity+side*qty*(adverse-p['entry'])-qty*adverse*fee)
        if rawexit is not None:
            fill=rawexit*(1-side*slip)
            equity+=side*qty*(fill-p['entry'])-qty*fill*fee
            pnl=equity-p['initial_equity']
            trades.append(dict(entry=str(p['entry_time']),exit=str(idx[j]+pd.Timedelta(hours=hours)),
                               side=side,pnl=float(pnl),r=float(pnl/p['risk']),equity_return_pct=float(pnl/p['initial_equity']*100),reason=reason))
            position=None
        else:
            if c['family']=='ema':
                newstop=cl[j]-side*c['stop']*at[j]
                # Ratchet after close only. Updated stop becomes active next bar.
                p['sl']=max(p['sl'],newstop) if side==1 else min(p['sl'],newstop)
        mark=equity if position is None else equity+side*qty*(cl[j]-p['entry'])
        curve.append(mark)
    result=(stats(trades,curve,plan['initial_equity']),trades)
    return (*result,curve) if return_curve else result


def years(trades):
    out={}
    for t in trades: out.setdefault(t['entry'][:4],[]).append(t)
    return {y:dict(trades=len(ts),win_rate=sum(t['r']>0 for t in ts)/len(ts),
                   average_r=float(np.mean([t['r'] for t in ts])),net_r=float(sum(t['r'] for t in ts)),
                   compounded_return_pct=float((np.prod([1+t['equity_return_pct']/100 for t in ts])-1)*100)) for y,ts in out.items()}


def pf(s): return s['profit_factor'] if s['profit_factor'] is not None else 0.


def nudge(c,factor):
    out=c.copy()
    for k in ('n','fast','slow','lookback'):
        if k in out: out[k]=max(2,round(out[k]*factor))
    for k in ('stop','threshold','quantile'):
        if k in out: out[k]*=factor
    return out


def benchmark(raw,plan,start,end):
    d=raw.loc[(raw.index>=start)&(raw.index+pd.Timedelta(hours=1)<=end)]
    fee=plan['fee_per_side']; slip=plan['slippage_per_side']; initial=plan['initial_equity']
    entry=float(d.open.iloc[0])*(1+slip)
    qty=initial/(entry*(1+fee))
    equity=qty*d.close.to_numpy()*(1-fee)*(1-slip)
    r=(equity[-1]-initial)/initial
    trade=dict(r=float(r),pnl=float(equity[-1]-initial))
    return stats([trade],equity,initial)


def screen():
    ROOT.mkdir(parents=True,exist_ok=True)
    if (ROOT/'final.json').exists():
        raise RuntimeError('Final test is already sealed; screening may not be rerun for this experiment')
    plan=json.loads(PLAN.read_text()); raw,bounds=dataset(plan)
    start,a,b,end=bounds
    results=[]
    for c in catalog():
        d=features(raw.loc[raw.index<b],c,plan)  # never build final-test indicators during screening
        train,t1=simulate(d,c,plan,start,a); validate,t2=simulate(d,c,plan,a,b)
        results.append(dict(candidate=c,train=train,validate=validate,years=years(t1+t2)))
    chosen=max(results,key=lambda r:(min(pf(r['train']),pf(r['validate'])),r['validate']['average_r'],r['candidate']['id']))
    robustness=[]
    for f in plan['robustness_factors']:
        c=nudge(chosen['candidate'],f); d=features(raw.loc[raw.index<b],c,plan)
        tr,_=simulate(d,c,plan,start,a); va,_=simulate(d,c,plan,a,b)
        ok=all(pf(s)>=plan['robustness_minimum_pf'] and s['average_r']>0 and
               s['average_r'] >= base['average_r']*(1-plan['robustness_max_average_r_drop']) and
               s['max_drawdown']<plan['maximum_drawdown'] for s,base in [(tr,chosen['train']),(va,chosen['validate'])])
        robustness.append(dict(factor=f,candidate=c,train=tr,validate=va,passed=ok))
    chosen_data=features(raw.loc[raw.index<b],chosen['candidate'],plan)
    _,_,train_curve=simulate(chosen_data,chosen['candidate'],plan,start,a,True)
    _,_,validate_curve=simulate(chosen_data,chosen['candidate'],plan,a,b,True)
    result=dict(plan_hash=digest(plan),code_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),data_hash=hashlib.sha256(raw.to_csv().encode()).hexdigest(),
                chosen_curves={'train':train_curve,'validate':validate_curve},
                bounds=[str(x) for x in bounds],rows=len(raw),results=results,chosen=chosen['candidate'],robustness=robustness)
    (ROOT/'screen.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Screen frozen. Chosen solely on TRAIN/VALIDATE:',chosen['candidate'])
    print('Base variants:',len(results),'robustness variants:',len(robustness))


def final():
    path=ROOT/'final.json'
    if path.exists():
        print('Final already sealed; rendering saved results, NOT evaluating again')
        render(); return
    plan=json.loads(PLAN.read_text()); screen=json.loads((ROOT/'screen.json').read_text())
    raw,bounds=dataset(plan)
    if digest(plan)!=screen['plan_hash'] or hashlib.sha256(raw.to_csv().encode()).hexdigest()!=screen['data_hash'] or hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=screen['code_hash']:
        raise ValueError('Frozen data or research plan changed')
    start,a,b,end=bounds; c=screen['chosen']; d=features(raw,c,plan)
    # The ONLY final strategy simulation for this experiment.
    test,trades,test_curve=simulate(d,c,plan,b,end,True)
    chosen=next(r for r in screen['results'] if r['candidate']==c)
    # Earlier splits reuse frozen summaries. Yearly final results derive from this
    # single trade ledger, not additional final-year backtests or parameter sweeps.
    yr={k:dict(v) for k,v in chosen['years'].items()}
    for y,v in years(trades).items():
        if y not in yr: yr[y]=v
        else:
            old=yr[y]; n=old['trades']+v['trades']
            yr[y]=dict(trades=n,win_rate=(old['win_rate']*old['trades']+v['win_rate']*v['trades'])/n,
                       average_r=(old['net_r']+v['net_r'])/n,net_r=old['net_r']+v['net_r'],
                       compounded_return_pct=((1+old['compounded_return_pct']/100)*(1+v['compounded_return_pct']/100)-1)*100)
    last_complete=end.year-1
    available=list(range(max(start.year+1,last_complete-3),last_complete+1))
    positives=sum(yr.get(str(y),{}).get('average_r',0)>0 for y in available)
    combined=[plan['initial_equity']]; base=plan['initial_equity']
    for curve in [screen['chosen_curves']['train'],screen['chosen_curves']['validate'],test_curve]:
        combined.extend([base*x/plan['initial_equity'] for x in curve])
        base=combined[-1]
    combined=np.array(combined); peak=np.maximum.accumulate(combined)
    total_dd=float(np.max((peak-combined)/peak))
    checks=dict(total_trades=chosen['train']['trades']+chosen['validate']['trades']+test['trades']>=plan['minimum_total_trades'],
                final_trades=test['trades']>=plan['minimum_final_trades'],
                train_pf=pf(chosen['train'])>=plan['minimum_profit_factor_each_split'],validate_pf=pf(chosen['validate'])>=plan['minimum_profit_factor_each_split'],final_pf=pf(test)>=plan['minimum_profit_factor_each_split'],
                positive_years=positives>=min(plan['positive_years_required'],len(available)),
                drawdown=total_dd<plan['maximum_drawdown'] and all(s['max_drawdown']<plan['maximum_drawdown'] for s in [chosen['train'],chosen['validate'],test]),
                robustness=all(r['passed'] for r in screen['robustness']))
    # Combined return and conservative concatenated-reset normalized equity DD
    # are explicitly reported as split statistics, not a fictitious full-history run.
    result=dict(candidate=c,test=test,test_years=years(trades),years=yr,year_window=available,combined_drawdown=total_dd,
                checks=checks,passed=all(checks.values()),benchmark={name:benchmark(raw,plan,x,y) for name,x,y in [('train',start,a),('validate',a,b),('final',b,end)]})
    path.write_text(json.dumps(result,indent=2)+'\n')
    pd.DataFrame(trades).to_csv(ROOT/'chosen_final_trades.csv',index=False)
    Path('experimental_strategy.json').write_text(json.dumps({'enabled':result['passed'],'candidate':c if result['passed'] else None,
                                                            'label':'EXPERIMENTAL: paper-trade first','reason':'Passed all preregistered checks' if result['passed'] else 'No candidate qualified; buy/sell alerts disabled'},indent=2)+'\n')
    render()
    print('Final sealed. ALL pass criteria:',result['passed'])


def metric_row(name,split,s):
    return f"| {name} | {split} | {s['trades']} | {s['win_rate']:.1%} | {s['average_r']:.3f} | {pf(s):.3f} | {s['max_drawdown']:.1%} | {s['return_pct']:.1f}% |"


def render():
    s=json.loads((ROOT/'screen.json').read_text()); f=json.loads((ROOT/'final.json').read_text()); p=json.loads(PLAN.read_text())
    lines=['# BTCUSD preregistered strategy research','',f"Data: {s['bounds'][0]} to {s['bounds'][-1]} exclusive; {s['rows']:,} contiguous hourly bars including partial edges.",
           'Bitstamp BTCUSD spot via CryptoDataDownload, missing bars repaired from official Bitstamp API. Full 4H/Daily UTC bars only; incomplete edge bars discarded.',
           f"Split boundaries: TRAIN ends {s['bounds'][1]}; VALIDATE ends {s['bounds'][2]}; FINAL TEST ends {s['bounds'][3]}. About 50/25/25 by elapsed time, rounded to midnight UTC.",
           f"Processed data SHA256: `{s['data_hash']}`. Preregistered plan SHA256: `{s['plan_hash']}`.",
           '',f"**Base variants: {len(s['results'])} (Donchian 6, EMA 8, momentum 8, squeeze 8). Two additional robustness variants for the chosen candidate: total {len(s['results'])+2} distinct strategy configurations.** One buy-and-hold benchmark, evaluated on each split. No 1H sweep.",
           '', '**Final-test discipline:** only the single frozen candidate is simulated on final data, once. All unselected final results are WITHHELD. Reporting final-test numbers for every candidate would violate the requested untouched holdout. Yearly final numbers are aggregates of that one chosen trade ledger.',
           '', '## Definitions fixed before research', '',
           '- Donchian: close crossing beyond the previous N-bar high/low, N=20/40/55. EMA: 20/50 or 50/200 crosses, ATR stop 2/3; trailing stop ratchets only after close, effective next bar. Momentum: N=10/20 rate-of-change crossing +/-2%/4%. Squeeze: 20-bar bands (2 population SD), previous width in lowest 20% of previous 120/252 widths, close crossing prior band; ATR stop 2/3.',
           '- All candidates use ATR14 initial SL and 2:1 initial target; non-EMA candidates use fixed stops. Both long and short; one position at a time; no same-open reentry after exit. Closed-bar signal, next-open fill. Stop-first when SL and TP both touch; gaps through SL fill at worse open. No bar-close trailing look-ahead.',
           '- Costs per side: 0.10% fee plus 0.05% adverse fill slippage. Equity risk budget 1% including modeled stop costs, capped at 1x gross exposure. Smaller exposure can result; BTC spot short availability/CFD financing is not modeled. Cost/risk assumptions are configurable in research_plan.json.',
           '- R = net P&L / initial position monetary risk including modeled stop costs. Return compounds actual trade equity; drawdown includes adverse intrabar marks and closing marks. Splits restart at $1,000 and force close at boundary. For the chosen candidate, curves are rescaled and concatenated across flat split boundaries; BOTH combined and each split maximum drawdown must be <30%. This differs from uninterrupted positions across boundaries.',
           '- Parameters nudged jointly -20%/+20%, rounded integer periods. Robustness: PF >=1, positive average R, no more than 50% average-R decline, DD <30%, on BOTH train and validation. No final-test nudge sweep.',
           f"- Positive-year gate: at least 3 of the last 4 COMPLETE calendar years ({f['year_window']}); missing/no-trade years count as not positive. Years aggregate by entry year; split boundary trades are force-closed. Every displayed per-year value is restricted to data available to that candidate.",
           '', '## Every candidate: train and validation', '',
           '| Candidate | Split | Trades | Win rate | Average R | PF | Max DD | Equity return |','|---|---|---:|---:|---:|---:|---:|---:|']
    for r in s['results']:
        for split in ('train','validate'): lines.append(metric_row(r['candidate']['id'],split,r[split]))
        lines.append(f"| {r['candidate']['id']} | final | WITHHELD | — | — | — | — | — |")
    lines += ['', '## Parameters and yearly results (train/validate only for unselected candidates)', '',
              '| Candidate | Parameters | Year | Trades | Win rate | Avg R | Net R | Compounded trade return |','|---|---|---|---:|---:|---:|---:|---:|']
    for r in s['results']:
        for year,v in sorted(r['years'].items()):
            lines.append(f"| {r['candidate']['id']} | `{json.dumps(r['candidate'],sort_keys=True)}` | {year} | {v['trades']} | {v['win_rate']:.1%} | {v['average_r']:.3f} | {v['net_r']:.2f} | {v['compounded_return_pct']:.1f}% |")
    chosen=next(r for r in s['results'] if r['candidate']==f['candidate'])
    lines += ['', '## Frozen candidate and final test', '',f"Chosen: **{f['candidate']['id']}**, using only the highest minimum train/validate PF (tie-break: validation average R then ID). This is a ranking rule, not proof of an edge.",
              '', '| Candidate | Split | Trades | Win rate | Average R | PF | Max DD | Equity return |','|---|---|---:|---:|---:|---:|---:|---:|',metric_row(f['candidate']['id'],'final ONCE',f['test']),
              '', '| Criterion | Pass? |','|---|---|']
    lines += [f"| {k} | {'PASS' if v else 'FAIL'} |" for k,v in f['checks'].items()]
    lines += ['',f"Combined drawdown with flat split boundaries: {f['combined_drawdown']:.1%}."]
    lines += ['', '| Nudge | Split | Trades | Win rate | Average R | PF | Max DD | Equity return |','|---|---|---:|---:|---:|---:|---:|---:|']
    for r in s['robustness']:
        for split in ('train','validate'): lines.append(metric_row(str(r['factor']),split,r[split]))
    lines += ['', '## Chosen candidate: all available years', '', '| Year | Trades | Win rate | Average R | Net R | Equity return |','|---|---:|---:|---:|---:|---:|']
    for year,v in sorted(f['years'].items()): lines.append(f"| {year} | {v['trades']} | {v['win_rate']:.1%} | {v['average_r']:.3f} | {v['net_r']:.2f} | {v['compounded_return_pct']:.1f}% |")
    lines += ['', '## Buy-and-hold comparison', '', '| Split | Strategy return | Buy-and-hold return | Buy-and-hold max DD | Winner on return |','|---|---:|---:|---:|---|']
    for split,st in [('train',chosen['train']),('validate',chosen['validate']),('final',f['test'])]:
        bh=f['benchmark'][split]
        lines.append(f"| {split} | {st['return_pct']:.1f}% | {bh['return_pct']:.1f}% | {bh['max_drawdown']:.1%} | {'Buy-and-hold' if bh['return_pct']>st['return_pct'] else 'Strategy'} |")
    lines += ['', 'Buy-and-hold invests all starting equity, with entry/exit costs and no stop; candidate exposure is risk-sized and often below 100%. Benchmark R uses initial capital rather than an unavailable stop risk, so it is not comparable to strategy trade R; its one-trade PF/win rate are not evidence of repeatability.',
              '', '**'+('One candidate passed every preregistered requirement. Experimental paper-first alerts may be enabled.' if f['passed'] else 'NO strategy qualified. No buy/sell strategy alerts are enabled. The RSI pullback remains preserved but disabled.')+'**',
              '', '## Limitations and reproducibility', '',
              'This is one venue and one chronological split. Nonselected candidates are not proven failures on final data; they remain unqualified because they were not selected/tested there. Small samples and selection bias remain. No spread history, funding, swap, taxes, short borrow, liquidations, missed cloud runs or discretionary manual executions are modeled. Public spot prices differ from Deriv CFDs. Portfolio leverage is conservatively capped, but gaps can exceed the planned 1% risk.',
              '', 'Run `python research.py screen`, commit reports/research/screen.json, then run `python research.py final` ONCE. A sealed final.json is reused for rendering; the program refuses to rescreen this experiment. To audit, inspect the data/code/plan hashes and frozen selection commit. Historical data is not redistributed; CryptoDataDownload retains its CC BY-NC-SA data licence.']
    Path('research_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('phase',choices=['screen','final','render']); args=parser.parse_args()
    {'screen':screen,'final':final,'render':render}[args.phase]()
