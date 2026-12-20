"""Reserve -> persist state in Git -> send once. Never submits trades."""
import argparse
import json
import logging
import os
from pathlib import Path
import sys
import time
import requests
import pandas as pd
from market import live
from strategy import config, indicators, setup
from delivery import reserve,write

STATE = Path('state.json')
OUTBOX = Path('outbox.json')


def message(row, c, source):
    s = setup(row, c)
    risk = c['example_balance'] * c['risk_fraction']
    qty = risk / s['distance']
    closed = row.name + pd.Timedelta(hours=c['timeframe_hours'])
    relation = 'above' if s['side'] == 1 else 'below'
    return (f"BTCUSD {'BUY' if s['side']==1 else 'SELL'} | {c['timeframe_hours']}H\n"
            f"Entry: {s['entry']:,.2f}\nSL: {s['sl']:,.2f}\nTP: {s['tp']:,.2f}\n"
            f"R:R 1:{c['reward_risk']:g}\nSkip if price has already passed {relation}: {s['skip']:,.2f}\n"
            f"Signal candle closed: {closed:%Y-%m-%d %H:%M} UTC\n"
            f"Suggested position size for {c['risk_fraction']:.0%} risk:\n"
            f"${c['example_balance']:,.0f} example: {qty:.6f} BTC (${risk:.2f} risk before costs)\n"
            f"Formula: balance x risk fraction / |entry - SL|\n"
            f"MT5 lots = BTC quantity / broker BTC-per-lot; check contract specs.\n"
            f"Source: {source} spot, NOT Deriv quotes. Check live price/spread; manual trade only.\n"
            f"Expires: {closed + pd.Timedelta(minutes=c['max_delay_minutes']):%H:%M} UTC")


def plan(test=False):
    OUTBOX.unlink(missing_ok=True)
    c = config()
    if test:
        from custom_alerts import load_config
        cap=load_config()['max_messages_per_day']
        state=json.loads(STATE.read_text()) if STATE.exists() else {}
        now=pd.Timestamp.now(tz='UTC')
        messages=reserve(state,['TEST ONLY — BTCUSD alert bot connected. No trade or real signal.'],cap,now,'test')
        write(state,messages,STATE,OUTBOX)
        return
    if not c['enabled']:
        logging.info('Signals disabled in config; no market or Telegram request')
        return
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    now = pd.Timestamp.now(tz='UTC')
    text = None
    try:
        d, source = live(c, now)
        row = indicators(d, c).iloc[-1]
        closed = row.name + pd.Timedelta(hours=c['timeframe_hours'])
        key = closed.isoformat()
        previous = state.get('last_evaluated_close')
        if previous and pd.Timestamp(previous) >= closed:
            logging.info('Candle already evaluated: %s', key)
            return
        state['last_evaluated_close'] = key
        state['last_source'] = source
        logging.info('Candle %s source=%s direction=%s', key, source, row.direction)
        if (now-closed).total_seconds() > c['max_delay_minutes']*60:
            logging.warning('Delayed run: expired signal suppressed')
        elif row.direction:
            text = message(row, c, source)
            state['last_signaled_close'] = key
    except Exception as e:
        logging.error('Data unavailable (%s)', type(e).__name__)
        last = state.get('last_error_notice')
        if not last or (now-pd.Timestamp(last)).total_seconds() >= c['error_cooldown_hours']*3600:
            text = 'BTCUSD data error: all sources failed or returned stale/incomplete data. No signal this run.'
            state['last_error_notice'] = now.isoformat()
    from custom_alerts import load_config
    cap=load_config()['max_messages_per_day']
    messages=reserve(state,[text] if text else [],cap,now,'legacy')
    write(state,messages,STATE,OUTBOX)


def send():
    if not OUTBOX.exists():
        logging.info('No notification queued')
        return
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    chat = os.environ.get('TELEGRAM_CHAT_ID')
    if not token or not chat:
        raise RuntimeError('Telegram environment variables missing')
    # Never log exceptions from requests: URLs contain the token. Never retry
    # ambiguous send failures (Telegram has no client idempotency key).
    queued=json.loads(OUTBOX.read_text())
    OUTBOX.unlink(missing_ok=True)
    messages=queued.get('messages',[queued['message']] if 'message' in queued else [])
    for body in messages:
        if queued.get('reserved_day') and queued['reserved_day']!=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d'):
            logging.warning('Reservation day expired; remaining messages dropped'); return
        if isinstance(body,dict):
            if pd.Timestamp.now(tz='UTC')>pd.Timestamp(body['expires_at']):
                logging.warning('Paper setup expired before send; dropped'); continue
            body=body['body']
        try:
            r = requests.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':body},timeout=25)
            ok = r.status_code == 200 and r.json().get('ok') is True
        except Exception:
            ok = False
        if not ok:
            raise RuntimeError('Telegram send failed or delivery uncertain; not retried to avoid duplicates')
        logging.info('Telegram accepted notification (phone delivery not guaranteed)')


if __name__ == '__main__':
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(level=logging.INFO, format='%(asctime)s UTC %(levelname)s %(message)s')
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['plan','test','send','custom','auto'])
    args = parser.parse_args()
    try:
        if args.mode=='auto':
            from runtime import plan as auto_plan
            auto_plan(STATE,OUTBOX)
        elif args.mode=='custom':
            from custom_alerts import plan as custom_plan
            custom_plan(STATE,OUTBOX)
        elif args.mode=='send': send()
        else: plan(test=args.mode == 'test')
    except Exception as e:
        logging.error('%s', str(e))
        sys.exit(1)
