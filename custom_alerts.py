"""Scheduled observations only. No buy/sell recommendations, credentials or orders."""
import hashlib
import json
import logging
from pathlib import Path
import re
import numpy as np
import pandas as pd
import yaml
from market import bitstamp,coinbase,kraken,get_json,frame
from strategy import wilder
from delivery import reserve,write


def load_config(path='alerts.yml'):
    c=yaml.safe_load(Path(path).read_text(encoding='utf-8'))
    if not isinstance(c,dict) or not isinstance(c.get('enabled'),bool):
        raise ValueError('alerts.yml: enabled must be true or false')
    cap=c.get('max_messages_per_day')
    if type(cap) is not int or not 0<=cap<=100:
        raise ValueError('max_messages_per_day must be an integer from 0 to 100')
    if not isinstance(c.get('error_cooldown_hours'),(int,float)) or not np.isfinite(c['error_cooldown_hours']) or c['error_cooldown_hours']<6:
        raise ValueError('error_cooldown_hours must be at least 6')
    ids=set()
    for kind in ('price_levels','volatility','breakout_watch'):
        if not isinstance(c.get(kind),list): raise ValueError(f'{kind} must be a list')
        for a in c[kind]:
            if not isinstance(a,dict) or not isinstance(a.get('enabled'),bool): raise ValueError('Each alert needs enabled: true/false')
            key=a.get('id')
            if not isinstance(key,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,60}',key) or key in ids:
                raise ValueError('Alert IDs must be unique letters/numbers/hyphens/underscores')
            ids.add(key)
            if not isinstance(a.get('cooldown_minutes'),(int,float)) or not np.isfinite(a['cooldown_minutes']) or a['cooldown_minutes']<0:
                raise ValueError('Each alert needs a nonnegative cooldown_minutes')
            if kind=='price_levels':
                if a.get('direction') not in ('above','below') or not isinstance(a.get('repeat'),bool): raise ValueError('Invalid price alert direction/repeat')
                if not isinstance(a.get('price'),(int,float)) or not np.isfinite(a['price']) or a['price']<=0: raise ValueError('Price must be positive')
            if kind=='volatility' and (a.get('metric') not in ('atr_1h','range_24h') or not isinstance(a.get('multiplier'),(int,float)) or not np.isfinite(a['multiplier']) or a['multiplier']<=0): raise ValueError('Invalid volatility metric/multiplier')
            if kind=='breakout_watch' and (a.get('period') not in ('day','week') or a.get('direction') not in ('above','below','both')): raise ValueError('Invalid breakout period/direction')
    summary=c.get('daily_summary',{})
    if not isinstance(summary.get('enabled'),bool) or not re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]',str(summary.get('time_utc'))): raise ValueError('Invalid daily summary time_utc/enabled')
    if not isinstance(summary.get('grace_minutes'),(int,float)) or not 0<summary['grace_minutes']<=1440 or not isinstance(summary.get('cooldown_minutes'),(int,float)) or not np.isfinite(summary['cooldown_minutes']) or summary['cooldown_minutes']<0: raise ValueError('Invalid summary grace/cooldown')
    review=c.get('volume_review',{'enabled':False})
    if not isinstance(review.get('enabled'),bool): raise ValueError('volume_review.enabled must be true/false')
    if review['enabled']:
        if type(review.get('after_days')) is not int or not 1<=review['after_days']<=13: raise ValueError('volume_review.after_days must be 1 to 13')
    return c


def snapshot(now):
    for source in ('bitstamp','coinbase','kraken'):
        try:
            if source=='bitstamp':
                data=get_json('https://www.bitstamp.net/api/v2/ohlc/btcusd/',{'step':3600,'limit':1000,'exclude_current_candle':'true'})
                d=frame([[int(r['timestamp']),r['open'],r['high'],r['low'],r['close'],r['volume']] for r in data['data']['ohlc']])
                quote=get_json('https://www.bitstamp.net/api/v2/ticker/btcusd/')
                price=float(quote['last']); quote_time=pd.to_datetime(int(quote['timestamp']),unit='s',utc=True)
            elif source=='coinbase':
                d=coinbase(1)
                quote=get_json('https://api.exchange.coinbase.com/products/BTC-USD/ticker')
                price=float(quote['price']); quote_time=pd.Timestamp(quote['time'])
            else:
                d=kraken(1)
                quote=get_json('https://api.kraken.com/0/public/Trades',{'pair':'XBTUSD','count':1})
                if quote['error']: raise ValueError('Kraken trades error')
                trades=next(v for k,v in quote['result'].items() if k!='last')
                price=float(trades[-1][0]); quote_time=pd.to_datetime(float(trades[-1][2]),unit='s',utc=True)
            d=d.loc[d.index+pd.Timedelta(hours=1)<=now]
            if not np.isfinite(price) or price<=0 or abs((now-quote_time).total_seconds())>300:
                raise ValueError('Quote older than five minutes or invalid')
            if len(d)<336 or d.index[-1]+pd.Timedelta(hours=1)!=now.floor('h'):
                raise ValueError('Insufficient or stale candles')
            if not (d.index.to_series().diff().dropna()==pd.Timedelta(hours=1)).all(): raise ValueError('Gaps in candles')
            return dict(price=price,bars=d,source=source,quote_time=quote_time)
        except Exception as e:
            logging.warning('Custom data source %s failed (%s)',source,type(e).__name__)
    raise RuntimeError('All public quote/candle sources unavailable')


def levels(d,now):
    midnight=now.floor('D'); monday=midnight-pd.Timedelta(days=midnight.weekday())
    out={}
    for kind,end,hours in [('day',midnight,24),('week',monday,168)]:
        window=d.loc[(d.index>=end-pd.Timedelta(hours=hours))&(d.index<end)]
        if len(window)==hours:
            out[kind]=dict(high=float(window.high.max()),low=float(window.low.min()),key=end.isoformat())
    return out


def volatility(d):
    prev=d.close.shift()
    tr=pd.concat([d.high-d.low,(d.high-prev).abs(),(d.low-prev).abs()],axis=1).max(axis=1)
    atr=wilder(tr,14)
    ranges=d.high.rolling(24).max()-d.low.rolling(24).min()
    out={}
    for name,values in [('atr_1h',atr),('range_24h',ranges)]:
        baseline=values.shift().rolling(720,min_periods=720).mean().iloc[-1]
        if np.isfinite(baseline) and baseline>0:
            out[name]=float(values.iloc[-1]/baseline)
    return out


def alert_state(state,key,definition):
    fingerprint=hashlib.sha256(json.dumps(definition,sort_keys=True).encode()).hexdigest()[:16]
    saved=state.setdefault('custom_alerts',{}).setdefault(key,{})
    if saved.get('definition')!=fingerprint:
        saved.clear(); saved['definition']=fingerprint
    return saved


def ready(saved,now,minutes):
    last=saved.get('last_reserved')
    return not last or (now-pd.Timestamp(last)).total_seconds()>=minutes*60


def evaluate(c,state,snap,now):
    price=snap['price']; d=snap['bars']; source=snap['source']
    suffix=f"\n{source} spot | {snap['quote_time']:%Y-%m-%d %H:%M} UTC"
    candidates=[]; all_levels=levels(d,now)
    reserve(state,[],c['max_messages_per_day'],now)  # record zero-message days too
    prior=state.get('custom_snapshot')
    # Venue switches and gaps >45 min rebaseline: never invent a crossing across
    # different venue prices or a prolonged outage.
    comparable=prior and prior['source']==source and 0<(now-pd.Timestamp(prior['at'])).total_seconds()<=45*60
    previous=prior['price'] if comparable else None

    def add(saved,body,cooldown,extra=None,category='other'):
        if ready(saved,now,cooldown): candidates.append((saved,body+suffix,extra or {},category))

    for a in c['price_levels']:
        if not a['enabled']: continue
        saved=alert_state(state,'price:'+a['id'],{k:a[k] for k in ('price','direction','repeat')})
        side=1 if a['direction']=='above' else -1
        crossed=previous is not None and side*(previous-a['price'])<=0 and side*(price-a['price'])>0
        if saved.get('observed') and crossed and (a['repeat'] or not saved.get('fired')):
            add(saved,f"BTCUSD crossed {a['direction']} {a['price']:,.0f} (price now {price:,.0f}).",a['cooldown_minutes'],{'fired':True},'price')
        saved['observed']=True
    ratios=volatility(d)
    for a in c['volatility']:
        if not a['enabled']: continue
        saved=alert_state(state,'vol:'+a['id'],{k:a[k] for k in ('metric','multiplier')})
        if a['metric'] not in ratios:
            logging.warning('Volatility %s skipped: full 30-day baseline unavailable',a['metric']); continue
        ratio=ratios[a['metric']]; active=ratio>a['multiplier']
        # An initially active condition is a valid warning. Venue switches/outages
        # rebaseline silently rather than inventing a new event.
        if (comparable or prior is None) and active and not saved.get('active',False):
            label='1H ATR' if a['metric']=='atr_1h' else '24H range'
            add(saved,f"BTCUSD big move: {label} is {ratio:.2f}x its prior 30-day average (threshold {a['multiplier']:g}x).",a['cooldown_minutes'],category='volatility')
        saved['active']=active
    for a in c['breakout_watch']:
        if not a['enabled'] or a['period'] not in all_levels: continue
        level=all_levels[a['period']]
        for direction in ('above','below'):
            if a['direction'] not in (direction,'both'): continue
            side=1 if direction=='above' else -1; key='high' if side==1 else 'low'
            saved=alert_state(state,f"breakout:{a['id']}:{direction}",{'period':a['period'],'direction':direction})
            if saved.get('period') and previous is not None and side*(previous-level[key])<=0 and side*(price-level[key])>0:
                add(saved,f"BTCUSD broke {direction} previous {a['period']}'s {key} {level[key]:,.0f} (price now {price:,.0f}).",a['cooldown_minutes'],category='breakout')
            saved['period']=level['key']
    a=c['daily_summary']
    if a['enabled']:
        saved=alert_state(state,'daily-summary',{'time_utc':a['time_utc']})
        hh,mm=map(int,a['time_utc'].split(':')); scheduled=now.floor('D')+pd.Timedelta(hours=hh,minutes=mm)
        if now<scheduled: scheduled-=pd.Timedelta(days=1)
        summary_day=scheduled.strftime('%Y-%m-%d')
        if saved.get('day')!=summary_day and scheduled<=now<scheduled+pd.Timedelta(minutes=a['grace_minutes']):
            prior24=d.loc[d.index+pd.Timedelta(hours=1)<=now-pd.Timedelta(hours=24)]
            change=(price/prior24.close.iloc[-1]-1)*100 if len(prior24) else float('nan')
            keytext='; '.join(f"prev {k}: H {v['high']:,.0f} / L {v['low']:,.0f}" for k,v in all_levels.items())
            add(saved,f"BTCUSD daily: {price:,.0f} | approx 24H {change:+.2f}%\n{keytext}",a['cooldown_minutes'],{'day':summary_day},'summary')
    review=c.get('volume_review',{'enabled':False})
    review_start=pd.Timestamp(state['delivery']['monitoring_started'])
    if review['enabled'] and now>=review_start+pd.Timedelta(days=review['after_days']):
        saved=alert_state(state,'volume-review',{'after_days':review['after_days']})
        if not saved.get('reviewed'):
            history={day:r for day,r in state['delivery']['history'].items() if day>=review_start.strftime('%Y-%m-%d')}
            counts={}
            for record in history.values():
                for category,count in record['categories'].items():
                    if category!='pre_monitor': counts[category]=counts.get(category,0)+count
            daily=[r['total']-r['categories'].get('pre_monitor',0) for r in history.values()]
            body=(f"BTCUSD first-week volume: {sum(counts.values())} reserved messages across {len(history)} UTC dates (edge dates partial).\n"
                  f"Price {counts.get('price',0)} | Volatility {counts.get('volatility',0)} | Breakout {counts.get('breakout',0)} | Paper setups {counts.get('price_action',0)}\n"
                  f"Peak daily {max(daily,default=0)} / cap {c['max_messages_per_day']}. Counts include failed/uncertain delivery attempts.\n"
                  'If too frequent, raise multipliers/cooldowns in alerts.yml. No settings changed.')
            add(saved,body,0,{'reviewed':True},'review')
    accepted=[]
    for saved,body,extra,category in candidates:
        if reserve(state,[body],c['max_messages_per_day'],now,category):
            saved.update(extra); saved['last_reserved']=now.isoformat(); accepted.append(body)
        else: logging.info('Daily message cap reached; event dropped')
    state['custom_snapshot']={'source':source,'price':price,'at':now.isoformat()}
    return accepted


def plan(state_path='state.json',outbox_path='outbox.json',now=None):
    Path(outbox_path).unlink(missing_ok=True)
    c=load_config(); now=now if now is not None else pd.Timestamp.now(tz='UTC')
    state=json.loads(Path(state_path).read_text()) if Path(state_path).exists() else {}
    if not c['enabled']:
        logging.info('Custom alerts globally disabled'); return
    try:
        snap=snapshot(now)
        messages=evaluate(c,state,snap,now)
        logging.info('Custom checks: source=%s price=%.2f messages=%d',snap['source'],snap['price'],len(messages))
    except Exception as e:
        logging.error('Custom data/evaluation failed (%s)',type(e).__name__)
        last=state.get('data_error_reserved',state.get('custom_error_reserved'))
        messages=[]
        if not last or (now-pd.Timestamp(last)).total_seconds()>=c['error_cooldown_hours']*3600:
            messages=reserve(state,[f'BTCUSD data error: checks skipped. Sources unavailable: Bitstamp/Coinbase/Kraken.\n{now:%Y-%m-%d %H:%M} UTC'],c['max_messages_per_day'],now,'data_error')
            if messages: state['data_error_reserved']=now.isoformat()
    write(state,messages,state_path,outbox_path)
