"""Fixed, page-traceable book adaptation study. No execution or live promotion."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import pandas as pd
from book_strategy import settings,features,simulate

ROOT=Path('reports/book_study')


def data():
    payload=gzip.decompress(Path('research_inputs/bitstamp_frozen.csv.gz').read_bytes())
    recorded=json.loads(Path('reports/research/screen.json').read_text())['data_hash']
    assert hashlib.sha256(payload).hexdigest()==recorded
    raw=pd.read_csv(io.BytesIO(payload),index_col=0); raw.index=pd.to_datetime(raw.index,utc=True)
    start=(raw.index[0]+pd.Timedelta(weeks=26)).ceil('D'); end=(raw.index[-1]+pd.Timedelta(hours=1)).floor('D')
    a=(start+(end-start)*.5).floor('D'); b=(start+(end-start)*.75).floor('D')
    return raw,[start,a,b,end]


def fingerprint():
    return hashlib.sha256(Path('book_strategy.py').read_bytes()+Path('book_strategy.json').read_bytes()).hexdigest()


def screen():
    ROOT.mkdir(parents=True,exist_ok=True)
    if (ROOT/'final.json').exists(): raise ValueError('Sealed study; no rescreening')
    raw,bounds=data(); start,a,b,end=bounds; c=settings(); results=[]
    for hours in (1,4):
        for pattern in ('pin','engulf'):
            d=features(raw.loc[raw.index<b],hours,pattern,c)
            for target in (.2,1.):
                tr,_=simulate(d,hours,start,a,c,target); va,_=simulate(d,hours,a,b,c,target)
                results.append(dict(id=f'{hours}H_{pattern}_net{target}',hours=hours,pattern=pattern,target=target,train=tr,validate=va))
    pool=[r for r in results if r['target']==c['requested_net_target_usd']]
    selected=max(pool,key=lambda r:(min(r['train']['pf'] or 0,r['validate']['pf'] or 0),r['validate']['trades']))
    (ROOT/'screen.json').write_text(json.dumps(dict(config=c,fingerprint=fingerprint(),bounds=[str(t) for t in bounds],results=results,selected=selected['id']),indent=2)+'\n')
    print('Frozen selected requested-target candidate:',selected['id'])


def final():
    if (ROOT/'final.json').exists(): raise ValueError('Final already evaluated; no repeat')
    s=json.loads((ROOT/'screen.json').read_text()); assert s['fingerprint']==fingerprint(),'Study changed after selection'
    r=next(r for r in s['results'] if r['id']==s['selected']); raw,bounds=data(); c=settings()
    result,trades=simulate(features(raw,r['hours'],r['pattern'],c),r['hours'],bounds[2],bounds[3],c,r['target'])
    # Always unpromoted: no actual MT5 contract or minimum-volume verification,
    # and historical periods were previously seen during other exploratory work.
    (ROOT/'final.json').write_text(json.dumps(dict(selected=s['selected'],metrics=result,live_enabled=False,
        note='Exploratory adaptation, not validated executable MT5 returns; fractional BTC sizing only; no live promotion.'),indent=2)+'\n')
    pd.DataFrame(trades).to_csv(ROOT/'final_trades.csv',index=False)
    lines=['# Candlestick-book adaptation: research only','',
           'Source: user-provided The Candlestick Trading Bible. PDF pages below refer to the attached 108-page scan, not the printed footer numbers. No book text or images are redistributed.',
           '', '## Book-to-code mapping', '',
           '- PDF 49: H1/H4/Daily context and higher-timeframe confirmation; the text discourages noisy M5 pin/engulf scalping. H1 entries use closed Daily context; H4 uses closed Daily and Weekly context.',
           '- PDF 57–65: pin-bar rejection with the trend at support/resistance or moving averages; next-open entry approximates entry after close. Stops are outside the wick.',
           '- PDF 72–76: opposite-color body engulfing; pullback to 8/21 SIMPLE moving averages, not EMA. Trade in the established trend.',
           '- PDF 83 and 99–101: require worthwhile reward/risk and a protective stop; the book does not prescribe $1 winners, ten-cent stops, guaranteed turning points or a low loss count.',
           '', '## Explicit implementation assumptions (not verbatim book formulas)', '',
           '- Trend proxy: SMA8 above/below SMA21 with SMA21 rising/falling over three bars. Higher-timeframe values become available only at their close. This is a mechanical approximation of discretionary market structure.',
           '- Pin tail >= two-thirds of range and >=2x body; body <=one-third. Engulfing requires opposite colors and complete body coverage; wick coverage is not required.',
           '- Level proxy: candle touches SMA8/21 or prior 20-bar high/low within 0.25 ATR14. Stop buffer is 0.1 ATR outside the pattern. Known 60-bar high/low approximates next resistance/support; skip if insufficient room for the target. No future swing pivots.',
           '- $0.10 planned NET risk determines fractional BTC quantity from structure and modeled costs. $0.20 (2R reference) and $1.00 (requested 10R) targets are solved net of the same costs. Never squeeze the price stop solely to create a ten-cent stop.',
           '- Cost assumptions: 0.10% fee and 0.05% adverse slippage each side, $1.50 full spread. Not verified historical MT5 costs. Entry next open; SL first on ambiguous bars, worse open on stop gaps; open positions close at split end.',
           '- One position at a time; pause until next EAT day after two consecutive losses, three losing trades, or $0.30 accumulated realized losses. Gaps can exceed limits. Daily UTC alert cap 10. No broker minimum-lot, margin or stop-distance verification; micro quantities may be untradeable.',
           '', f'Data: immutable Bitstamp hourly snapshot, aggregated to complete bars. Scored bounds: {s["bounds"]}. 50/25/25 chronological split; 26-week context warm-up. Eight fixed configurations. Only the selected $1-target candidate sees final results; unselected final results withheld. These historical periods were seen in previous studies, so this is not a genuinely new future-market holdout.',
           '', '| Candidate | Split | Trades | Win rate | PF | Net P&L | Ending $1,000 | Target-room skips |','|---|---|---:|---:|---:|---:|---:|---:|']
    def row(name,split,m):
        pf=f'{m["pf"]:.3f}' if m['pf'] is not None else 'undefined'
        return f"| {name} | {split} | {m['trades']} | {m['win_rate']:.1%} | {pf} | ${m['pnl']:.2f} | ${m['ending_balance']:.2f} | {m['target_room_skips']} |"
    for entry in s['results']:
        for split in ('train','validate'): lines.append(row(entry['id'],split,entry[split]))
    lines += [row(s['selected'],'FINAL',result),'',
              'Selection: highest minimum train/validation PF among requested $1-target candidates; tie-break validation trade count. Undefined PF is ranked as zero, not evidence of infinite profitability.',
              '', '**Not enabled for live execution or Telegram trade entries.** No automatic trades were placed. The old book-independent paper module has not been silently replaced. This prototype has not established executability at a ten-cent loss cap or profitability. Inside-bar and false-breakout chapters are outside this first adaptation. Claims of profitability in the book are not empirical validation of this bot.']
    (ROOT/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(selected=s['selected'],final=result),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('phase',choices=['screen','final']); args=parser.parse_args()
    screen() if args.phase=='screen' else final()
