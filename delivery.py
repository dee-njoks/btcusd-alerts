"""Global UTC-day reservation budget. State must be persisted BEFORE delivery."""
import json
from pathlib import Path
import pandas as pd


def reserve(state,messages,cap,now):
    day=now.strftime('%Y-%m-%d')
    budget=state.setdefault('delivery',{})
    if budget.get('day')!=day:
        budget.update(day=day,reserved_count=0)
    available=max(0,cap-int(budget.get('reserved_count',0)))
    accepted=messages[:available]
    budget['reserved_count']+=len(accepted)
    return accepted


def write(state,messages,state_path,outbox_path):
    Path(state_path).write_text(json.dumps(state,indent=2)+'\n')
    if messages:
        Path(outbox_path).write_text(json.dumps({'messages':messages,'reserved_day':state['delivery']['day']})+'\n')
