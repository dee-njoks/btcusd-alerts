"""Audit frozen research; never rerun a final-test strategy simulation."""
import argparse
import hashlib
import gzip
import io
import json
from pathlib import Path
import pandas as pd
from research import PLAN,ROOT,digest,render,dataset,pf


def audit(verify_data=False):
    p=json.loads(PLAN.read_text()); s=json.loads((ROOT/'screen.json').read_text()); f=json.loads((ROOT/'final.json').read_text())
    assert digest(p)==s['plan_hash'],'Research plan changed after freeze'
    assert hashlib.sha256(Path('research.py').read_bytes()).hexdigest()==s['code_hash'],'Research engine changed after freeze'
    assert s['chosen']==f['candidate'],'Final candidate differs from frozen choice'
    assert len(s['results'])==30 and len(s['robustness'])==2
    chosen=next(r for r in s['results'] if r['candidate']==s['chosen'])
    assert f['checks']['total_trades']==(sum(r['trades'] for r in [chosen['train'],chosen['validate'],f['test']])>=p['minimum_total_trades'])
    assert f['checks']['final_trades']==(f['test']['trades']>=p['minimum_final_trades'])
    for name,st in [('train',chosen['train']),('validate',chosen['validate']),('final',f['test'])]:
        assert f['checks'][name+'_pf']==(pf(st)>=p['minimum_profit_factor_each_split'])
    assert f['passed']==all(f['checks'].values())
    if verify_data:
        payload=gzip.decompress(Path('research_inputs/bitstamp_frozen.csv.gz').read_bytes())
        assert hashlib.sha256(payload).hexdigest()==s['data_hash'],'Frozen input data changed'
        raw=pd.read_csv(io.BytesIO(payload),index_col=0)
        assert len(raw)==s['rows'],'Frozen row count changed'
        index=pd.to_datetime(raw.index,utc=True)
        assert (index.to_series().diff().dropna()==pd.Timedelta(hours=1)).all(),'Frozen hourly gaps'
    experiment=json.loads(Path('experimental_strategy.json').read_text())
    assert experiment['enabled']==f['passed']
    assert not json.loads(Path('config.json').read_text())['enabled'],'Legacy RSI must remain disabled'
    print('Frozen plan, candidate and sealed final results verified; NO final simulation executed.')


def report():
    render()
    s=json.loads((ROOT/'screen.json').read_text()); f=json.loads((ROOT/'final.json').read_text())
    lines=['','## Qualification status for every candidate','',
           '| Candidate | Train PF >=1.3 | Validate PF >=1.3 | Train/validate DD <30% | Final | Qualification |',
           '|---|---|---|---|---|---|']
    for r in s['results']:
        tr=pf(r['train'])>=1.3; va=pf(r['validate'])>=1.3
        dd=max(r['train']['max_drawdown'],r['validate']['max_drawdown'])<.3
        selected=r['candidate']==s['chosen']
        final='Tested ONCE' if selected else 'WITHHELD'
        status=('PASS' if f['passed'] else 'FAIL') if selected else ('FAIL pre-test gates' if not(tr and va and dd) else 'Unqualified: not selected/final-tested')
        lines.append(f"| {r['candidate']['id']} | {'PASS' if tr else 'FAIL'} | {'PASS' if va else 'FAIL'} | {'PASS' if dd else 'FAIL'} | {final} | {status} |")
    chosen=next(r for r in s['results'] if r['candidate']==s['chosen'])
    total=chosen['train']['trades']+chosen['validate']['trades']+f['test']['trades']
    lines += ['',f"Chosen candidate total trades: **{total}** (minimum 100); final trades: **{f['test']['trades']}** (minimum 30).",
              'Exactly **32 distinct strategy configurations plus one buy-and-hold benchmark = 33 configurations**. Repeated split evaluations do not count as new parameter variants.',
              'Audit trail: preregistered engine/plan commit `a8cf831`; frozen selection committed in `a93e727` before final evaluation. No final-driven threshold or candidate changes followed.']
    lines += ['', 'Deployment note: the separately user-supplied MQL5 price-action prototype is outside this frozen research cohort. Its experimental paper-only alerts do not constitute a pass of these criteria or a new profitability result. Earlier RSI/research candidates remain disabled.']
    lines += ['', 'Reproducibility: the upstream download changed after this study. `research_inputs/bitstamp_frozen.csv.gz` preserves the exact original processed input, including repaired gaps, under the previously committed data hash. Audit checks that immutable snapshot; no final strategy simulation was repeated. Snapshot licence and attribution are in `research_inputs/README.md`.']
    with Path('research_report.md').open('a',encoding='utf-8') as stream: stream.write('\n'.join(lines)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--verify-data',action='store_true'); parser.add_argument('--report',action='store_true'); args=parser.parse_args()
    audit(args.verify_data)
    if args.report: report()
