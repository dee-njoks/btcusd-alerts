"""Global UTC-day reservation budget. State must be persisted BEFORE delivery."""
import json
from pathlib import Path
import pandas as pd


def reserve(state,messages,cap,now,category='other'):
    day=now.strftime('%Y-%m-%d')
    budget=state.setdefault('delivery',{})
    budget.setdefault('monitoring_started',now.isoformat())
    history=budget.setdefault('history',{})
    # Seed earlier same-day notifications separately so the review can distinguish
    # messages accepted before monitoring from new observation alerts.
    if budget.get('day') and budget['day'] not in history:
        previous=int(budget.get('reserved_count',0))
        history[budget['day']]={'total':previous,'categories':{'pre_monitor':previous}}
    if budget.get('day')!=day:
        budget.update(day=day,reserved_count=0)
    record=history.setdefault(day,{'total':0,'categories':{}})
    available=max(0,cap-int(budget.get('reserved_count',0)))
    accepted=messages[:available]
    budget['reserved_count']+=len(accepted)
    record['total']=budget['reserved_count']
    if accepted:
        record['categories'][category]=record['categories'].get(category,0)+len(accepted)
    for old in sorted(history)[:-14]: del history[old]
    return accepted


def write(state,messages,state_path,outbox_path):
    Path(state_path).write_text(json.dumps(state,indent=2)+'\n')
    if messages:
        Path(outbox_path).write_text(json.dumps({'messages':messages,'reserved_day':state['delivery']['day']})+'\n')
