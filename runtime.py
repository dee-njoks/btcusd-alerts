"""Bounded free-cloud checks: paper M5 setups + existing custom observations."""
import json
import logging
from pathlib import Path
import time
import pandas as pd
from custom_alerts import load_config,plan as custom_plan
from delivery import reserve,write
from deriv_public import fetch
from price_action import config as pa_config,decide,message


def wait_for_close(c,clock=lambda:pd.Timestamp.now(tz='UTC'),sleep=time.sleep):
    now=clock(); boundary=now.floor('5min')
    age=(now-boundary).total_seconds()
    target=boundary+pd.Timedelta(seconds=3) if age<=8 else boundary+pd.Timedelta(minutes=5,seconds=3)
    delay=max(0,(target-now).total_seconds())
    if delay>c['max_wait_seconds']: raise RuntimeError('Next close exceeds bounded wait')
    deadline=time.monotonic()+c['max_wait_seconds']
    logging.info('Deriv paper check targets M5 close %s UTC; bounded wait %.1fs',target,delay)
    while clock()<target:
        if time.monotonic()>deadline: raise RuntimeError('Bounded wait expired after a clock change')
        sleep(min(15,max(0,(target-clock()).total_seconds())))


def plan(state_path='state.json',outbox_path='outbox.json',wait=True,clock=lambda:pd.Timestamp.now(tz='UTC')):
    out=Path(outbox_path); out.unlink(missing_ok=True)
    c=load_config(); now=clock()
    state=json.loads(Path(state_path).read_text()) if Path(state_path).exists() else {}
    if not c['enabled']:
        logging.info('All alerts globally disabled'); return
    queued=[]
    checked=state.get('last_custom_check')
    if not checked or (now-pd.Timestamp(checked)).total_seconds()>=900:
        custom_plan(state_path,outbox_path,now)
        state=json.loads(Path(state_path).read_text())
        state['last_custom_check']=now.isoformat()
        if out.exists(): queued=json.loads(out.read_text()).get('messages',[])
    reserve(state,[],c['max_messages_per_day'],now)
    try:
        p=pa_config()
    except Exception as e:
        logging.error('Paper module configuration invalid (%s); custom observations continue',type(e).__name__)
        write(state,queued,state_path,outbox_path)
        return
    if p['enabled'] and state['delivery']['reserved_count']<c['max_messages_per_day']:
        if wait: wait_for_close(p,clock=clock)
        now=clock()
        if state['delivery']['day']!=now.strftime('%Y-%m-%d'):
            queued=[]  # old-day reservations may not consume new-day allowance
        reserve(state,[],c['max_messages_per_day'],now)
        pa=state.setdefault('price_action',{})
        try:
            bars,tick=fetch(p['symbol'])
            now=clock()
            close=pd.to_datetime(int(tick['epoch']),unit='s',utc=True).floor('5min')
            previous=pa.get('last_evaluated_close')
            if previous and pd.Timestamp(previous)>=close:
                logging.info('Deriv M5 candle already evaluated: %s',close)
            else:
                setup,reason=decide(bars,tick,p,now)
                pa['last_evaluated_close']=close.isoformat(); pa['decision']=reason
                logging.info('Deriv PUBLIC BTCUSD M5 close=%s decision=%s',close,reason)
                prior=pa.get('last_signal_close')
                cooled=not prior or (close-pd.Timestamp(prior)).total_seconds()>=p['cooldown_minutes']*60
                if setup and cooled:
                    body=message(setup,p)
                    if reserve(state,[body],c['max_messages_per_day'],now,'price_action'):
                        queued.append({'body':body,'expires_at':setup['expires'].isoformat()})
                        pa['last_signal_close']=close.isoformat()
                elif setup:
                    logging.info('Paper setup suppressed by cooldown')
        except Exception as e:
            logging.error('Deriv public data/decision unavailable (%s)',type(e).__name__)
            last=state.get('data_error_reserved')
            if not last or (now-pd.Timestamp(last)).total_seconds()>=max(6,p['error_cooldown_hours'])*3600:
                body=f'BTCUSD paper check skipped: Deriv public data unavailable. No setup.\n{now:%Y-%m-%d %H:%M} UTC'
                accepted=reserve(state,[body],c['max_messages_per_day'],now,'data_error')
                queued.extend(accepted)
                if accepted: state['data_error_reserved']=now.isoformat()
    elif p['enabled']:
        logging.info('Daily cap reached; no M5 wait or signal requests')
    write(state,queued,state_path,outbox_path)
