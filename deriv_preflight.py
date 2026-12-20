"""Live public-feed health check. No state writes, Telegram sends or orders."""
import pandas as pd
from deriv_public import fetch
from price_action import aggregate,bias,config,decide


def main():
    raw,tick=fetch(); now=pd.Timestamp.now(tz='UTC'); c=config()
    qtime=pd.to_datetime(int(tick['epoch']),unit='s',utc=True)
    assert abs((now-qtime).total_seconds())<=c['max_quote_age_seconds'],'Stale public quote'
    assert 0<float(tick['bid'])<=float(tick['ask']),'Invalid public bid/ask'
    closed=raw.loc[raw.index+pd.Timedelta(minutes=5)<=qtime.floor('5min')]
    assert len(closed)>=1224,'Insufficient M5 history'
    assert closed.index[-1]+pd.Timedelta(minutes=5)==qtime.floor('5min'),'Stale history'
    assert (closed.index.to_series().diff().dropna()==pd.Timedelta(minutes=5)).all(),'Gapped history'
    h1=aggregate(closed,60); m15=aggregate(closed,15)
    print('Deriv PUBLIC cryBTCUSD connected; closed M5/H1/M15 bars:',len(closed),len(h1),len(m15))
    print('H1/M15 EMA bias:',bias(h1),bias(m15))
    print('Current diagnostic:',decide(raw,tick,c,now)[1],'; no messages, no account connection, no orders')


if __name__=='__main__': main()
