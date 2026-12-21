"""Audit a weekly return objective; no strategy search, live changes or messages."""
import json
import math
from pathlib import Path
import pandas as pd
from market import frame
from reversal_research import features,simulate


def hurdle(risk=.005,target_r=2,weekly_trades=70,target=.5):
    wins=next(n for n in range(10000) if (1+risk*target_r)**n>=1+target)
    required=next((n for n in range(weekly_trades+1) if (1+risk*target_r)**n*(1-risk)**(weekly_trades-n)>=1+target),None)
    return dict(perfect_wins_needed=wins,wins_needed_out_of_70=required,
                win_rate_needed=required/weekly_trades if required is not None else None)


def main():
    study=json.loads(Path('reports/looser_reversals/results.json').read_text())
    rows=json.loads(Path('data/looser_deriv_m5.json').read_text())
    unique={int(r['epoch']):r for r in rows if int(r['epoch'])%300==0}
    raw=frame([[t,r['open'],r['high'],r['low'],r['close'],0] for t,r in sorted(unique.items())])
    start,_,_,end=[pd.Timestamp(x) for x in study['bounds']]
    raw=raw.loc[raw.index+pd.Timedelta(minutes=5)<=end]
    c=study['chosen']; d=features(raw,c); weeks=[]; cursor=start
    while cursor+pd.Timedelta(days=7)<=end:
        finish=cursor+pd.Timedelta(days=7)
        result,_=simulate(d,cursor,finish)
        weeks.append(dict(start_eat=str(cursor.tz_convert('Africa/Nairobi')),end_eat=str(finish.tz_convert('Africa/Nairobi')),
                          **result,target_met=bool(result['return_pct']>=50)))
        cursor=finish
    result=dict(target_balance=1500,starting_balance=1000,days=7,risk_fraction=.005,
                assumptions=study['plan'],candidate=c,weeks=weeks,hurdle_before_costs=hurdle(),
                achieved_in_any_week=any(w['target_met'] for w in weeks),
                note='Frozen previously selected candidate only; no optimization, no risk increase, no live changes. Most weeks overlap training/validation and later prices were already studied. This is descriptive exploratory evidence, not unseen validation.')
    path=Path('reports/weekly_target'); path.mkdir(exist_ok=True)
    (path/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# $1,000 to $1,500 in one week: objective audit','',result['note'],
           '', 'Each complete, consecutive 7-day block starts flat with $1,000 and the existing 0.5% equity risk per trade. Same selected rules, stops, target, fees, slippage, spread, daily cap and gap handling as the looser-rule study. Weeks are not cherry-picked; the final incomplete block is excluded.',
           '', '| Start EAT | End EAT | Trades | Ending balance | Return | PF | 50% target met? |', '|---|---|---:|---:|---:|---:|---|']
    for w in weeks: lines.append(f"| {w['start_eat']} | {w['end_eat']} | {w['trades']} | ${w['ending_balance']:.2f} | {w['return_pct']:.2f}% | {w['pf']:.3f} | {'YES' if w['target_met'] else 'NO'} |")
    h=result['hurdle_before_costs']
    lines += ['',f"Before any costs, 0.5% risk with a 2R winner grows the balance by 1% per full winner. In the all-winning case, **{h['perfect_wins_needed']} full wins with no losses** would reach 50%. With the theoretical maximum of 70 trade alerts in seven days, at least **{h['wins_needed_out_of_70']} wins ({h['win_rate_needed']:.1%})** are needed if every other trade loses exactly 1R; no particular winning streak is required in that case. Costs/gaps raise the hurdle; custom alerts consume some of the same ten-per-day message allowance.",
              '', 'No reliable 50%-per-week system has been established. The target is not a guarantee or a reason to increase leverage/risk. These historical costs are modeled, not verified Deriv MT5 charges; financing, margin, contract limits and GitHub delays remain unmodeled. No bot settings were changed and no orders were placed.']
    (path/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'complete_weeks':len(weeks),'best_return_pct':max(w['return_pct'] for w in weeks),
                      'worst_return_pct':min(w['return_pct'] for w in weeks),'target_met':result['achieved_in_any_week'],**h},indent=2))


if __name__=='__main__': main()
