"""Generate deterministic correctness fixtures, not backtest/parameter tuning."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'cloudflare_agent/reference'))
from book_signal_agent.engine import decide,patterns,context,pivots,exit_reason

c=json.loads((root/'cloudflare_agent/config.json').read_text())
rng=np.random.default_rng(5291)
out=[]
def frame(values,index):
    opens=np.r_[values[0],values[:-1]]
    return pd.DataFrame({'open':opens,'high':np.maximum(opens,values)+rng.uniform(.1,2,len(values)),
                         'low':np.minimum(opens,values)-rng.uniform(.1,2,len(values)),'close':values},index=index)
def records(d):
    return [dict(epoch=int(t.timestamp()),**r.to_dict()) for t,r in d.iterrows()]

for i in range(32):
    n=400; t=np.arange(n); sign=1 if i%2==0 else -1
    values=300+sign*.07*t+5*np.sin(t/5+i*.4)+rng.normal(0,.3,n)
    d=frame(values,pd.date_range('2026-01-01',periods=n,freq='h',tz='UTC'))
    if i%4<2:
        close=float(d.close.iloc[-8:-2].mean())+sign*.05/6
        d.iloc[-2]=[close+sign*.05,close+.08,close-.08,close-sign*.05]
        d.iloc[-1]=[close-sign*.1,close+.13,close-.13,close+sign*.1]
    now=d.index[-1]+pd.Timedelta(hours=1,seconds=5)
    day_index=pd.date_range(now.floor('D')-pd.Timedelta(days=n),periods=n,freq='D',tz='UTC')
    for phase in np.arange(0,6,.5):
        dv=300+sign*.5*t+3*np.sin(t/4+phase)
        dv=dv-dv[-1]+float(d.close.iloc[-1])-sign
        daily=pd.DataFrame({'open':dv-sign*.05,'high':dv+.2,'low':dv-.2,'close':dv},index=day_index)
        if context(daily,c)[0]==sign: break
    tick={'bid':float(d.close.iloc[-1]-.01),'ask':float(d.close.iloc[-1]+.01),'epoch':now.timestamp()}
    s=decide(d,daily,tick,c,now)
    con,hs,ls=context(d,c)
    w={'side':'BUY' if sign==1 else 'SELL','entry':float(d.close.iloc[-1]),'stop':100 if sign==1 else 600,'target':600 if sign==1 else 100,
       'opened':(now-pd.Timedelta(days=1)).isoformat(),'closed':(now-pd.Timedelta(days=1)).isoformat()}
    ex=exit_reason(w,tick,c,now,d,daily)
    watch={**w,'opened':pd.Timestamp(w['opened']).timestamp(),'closed':pd.Timestamp(w['closed']).timestamp()}
    expected={'side':s.side,'closed':s.closed.timestamp()}
    if s.side!='WAIT':
        expected.update({k:getattr(s,k) for k in ('entry','stop','target','rr','pattern','skip_level')})
    out.append(dict(bars=records(d),daily=records(daily),tick=tick,now=now.timestamp(),expected=expected,
                    patterns=patterns(d),context=con,highs=[{'at':int(d.index.get_loc(idx)),'value':float(v)} for idx,v in hs.dropna().items()],
                    lows=[{'at':int(d.index.get_loc(idx)),'value':float(v)} for idx,v in ls.dropna().items()],watch=watch,exit_reason=ex))

target=root/'cloudflare_agent/tests/parity.generated.json'
target.write_text(json.dumps(out))
print('Generated',len(out),'Python comparison fixtures; BUY/SELL:',sum(x['expected']['side']!='WAIT' for x in out))
