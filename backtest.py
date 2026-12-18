"""Reproducible fixed-risk, overlapping-signal research; no broker connections."""
import hashlib
import json
from pathlib import Path
import ssl
from urllib.request import urlopen
import numpy as np
import pandas as pd
from strategy import config, indicators, resample, setup
from market import get_json, frame

URL = 'https://www.cryptodatadownload.com/cdd/Bitstamp_BTCUSD_1h.csv'
DATA = Path('data/Bitstamp_BTCUSD_1h.csv')


def history():
    DATA.parent.mkdir(exist_ok=True)
    if not DATA.exists():
        with urlopen(URL, timeout=90, context=ssl.create_default_context()) as r:
            DATA.write_bytes(r.read())
    d = pd.read_csv(DATA, skiprows=1)
    d['time'] = pd.to_datetime(d['unix'], unit='s', utc=True)
    d = d.rename(columns={'Volume BTC':'volume'}).set_index('time')
    d = d[['open','high','low','close','volume']].astype(float).sort_index()
    if d.index.has_duplicates:
        raise ValueError('Duplicate history timestamps')
    d = d.loc[d.index+pd.Timedelta(hours=1) <= pd.Timestamp.now(tz='UTC')]
    if not np.isfinite(d.to_numpy()).all():
        raise ValueError('Nonfinite history')
    if not ((d.high >= d[['open','low','close']].max(axis=1)) &
            (d.low <= d[['open','high','close']].min(axis=1)) & (d.low > 0)).all():
        raise ValueError('Invalid OHLC in history')
    return d


def simulate(raw, c, start, end):
    """Every signal is independently tradable; trades may overlap, as live alerts do.

    Signals at t's close are executed at t+1 open. Fixed signal-close SL/TP.
    Skip favorable gaps past threshold. Gap-through stops fill at worse open.
    Fees/slippage are deducted on each side; no same-candle look-ahead entry.
    """
    d = indicators(resample(raw, c['timeframe_hours']), c)
    times = d.index
    close_times = times + pd.Timedelta(hours=c['timeframe_hours'])
    equity_pnl = np.zeros(len(d))
    trades = []
    skipped = 0
    rate = c['cost_bps_per_side']/10000
    for i in np.flatnonzero(d.direction.to_numpy()):
        if not (start <= close_times[i] < end) or i+1 >= len(d):
            continue
        if times[i+1] != close_times[i]:
            skipped += 1
            continue
        s = setup(d.iloc[i], c)
        j = i+1
        entry = float(d.open.iloc[j])
        side = s['side']
        # Reject favorable overrun, or an adverse gap already beyond SL.
        if side*(entry-s['skip']) > 0 or side*(entry-s['sl']) <= 0:
            skipped += 1
            continue
        qty = c['example_balance']*c['risk_fraction']/s['distance']
        last_mark = entry
        equity_pnl[j] -= qty*entry*rate
        exit_price = None
        reason = None
        k = j
        while k < len(d) and times[k] < end:
            bar = d.iloc[k]
            stop = bar.low <= s['sl'] if side==1 else bar.high >= s['sl']
            target = bar.high >= s['tp'] if side==1 else bar.low <= s['tp']
            if stop:
                exit_price = min(bar.open,s['sl']) if side==1 else max(bar.open,s['sl'])
                reason = 'SL'  # pessimistic if both hit
            elif target:
                exit_price = s['tp']  # no favorable gap improvement
                reason = 'TP'
            elif k+1 == len(d) or times[k+1] >= end:
                exit_price = bar.close
                reason = 'period_end'
            mark = exit_price if exit_price is not None else bar.close
            equity_pnl[k] += side*qty*(mark-last_mark)
            last_mark = mark
            if exit_price is not None:
                equity_pnl[k] -= qty*exit_price*rate
                break
            k += 1
        if exit_price is None:
            raise RuntimeError('Unclosed trade at simulation boundary')
        net_r = (side*(exit_price-entry)-rate*(entry+exit_price))/s['distance']
        trades.append({'signal_close':close_times[i].isoformat(),'exit':close_times[k].isoformat(),
                       'direction':side,'entry':entry,'sl':s['sl'],'tp':s['tp'],
                       'exit_price':float(exit_price),'reason':reason,'r':float(net_r)})
    equity = c['example_balance'] + np.cumsum(equity_pnl)
    peak = np.maximum.accumulate(np.r_[c['example_balance'],equity])[1:]
    dd = float(np.max((peak-equity)/peak)) if len(peak) else 0
    rs = np.array([t['r'] for t in trades])
    wins = rs[rs>0].sum()
    losses = -rs[rs<0].sum()
    return {'trades':len(rs),'win_rate':float((rs>0).mean()) if len(rs) else 0,
            'average_r':float(rs.mean()) if len(rs) else 0,
            'profit_factor':float(wins/losses) if losses else None,
            'max_drawdown':dd,'net_r':float(rs.sum()),'skipped':skipped}, trades


def table_row(name, stats):
    pf = f"{stats['profit_factor']:.3f}" if stats['profit_factor'] is not None else 'undefined'
    return (f"| {name} | {stats['trades']} | {stats['win_rate']:.1%} | {stats['average_r']:.3f} | "
            f"{pf} | {stats['max_drawdown']:.2%} | {stats['net_r']:.2f} |")


def main():
    c = config()
    raw = history()
    end = raw.index[-1]+pd.Timedelta(hours=1)
    start = end-pd.DateOffset(years=c['history_years'])
    # 1,000 hours warm-up before the evaluation window; no scored warm-up trades.
    if raw.index[0] > start-pd.Timedelta(hours=1000):
        raise ValueError('Need at least two full years plus indicator warm-up')
    raw = raw.loc[raw.index >= start-pd.Timedelta(hours=1200)]
    gaps = int((raw.index.to_series().diff().dropna()!=pd.Timedelta(hours=1)).sum())
    repaired = 0
    if gaps:
        patchfile = Path('data/bitstamp_repairs.csv')
        if patchfile.exists():
            patch = pd.read_csv(patchfile, index_col=0, parse_dates=True)
            patch.index = pd.to_datetime(patch.index, utc=True)
        else:
            missing = pd.date_range(raw.index[0],raw.index[-1],freq='h').difference(raw.index)
            chunks=[]
            # Fetch contiguous missing ranges, never substitute another exchange.
            boundaries = np.flatnonzero(missing.to_series().diff().iloc[1:].to_numpy() != pd.Timedelta(hours=1)) + 1
            for group in np.split(missing, boundaries):
                if len(group):
                    data=get_json('https://www.bitstamp.net/api/v2/ohlc/btcusd/',
                                  {'step':3600,'limit':len(group),'start':int(group[0].timestamp())})
                    chunks += [[int(r['timestamp']),r['open'],r['high'],r['low'],r['close'],r['volume']] for r in data['data']['ohlc']]
            patch=frame(chunks)
            patch.to_csv(patchfile)
        patch=patch.loc[~patch.index.isin(raw.index)]
        repaired=len(patch)
        raw=pd.concat([raw,patch]).sort_index()
        if not (raw.index.to_series().diff().dropna()==pd.Timedelta(hours=1)).all():
            raise ValueError('Historical repair did not restore contiguous candles')
    mid = start+(end-start)/2
    input_hash = hashlib.sha256(raw.to_csv().encode()).hexdigest()
    # Tiny, prespecified grid. Training selection only; no test-driven retuning.
    variants = {'baseline':c,
                'RSI_30_40_70_60':{**c,'buy_extreme':30,'sell_extreme':70},
                'ATR_2':{**c,'atr_stop':2.0},
                '4H':{**c,'timeframe_hours':4}}
    training = {name:simulate(raw, cfg, start, mid)[0] for name,cfg in variants.items()}
    eligible = [n for n,s in training.items() if s['trades'] >= 20]
    chosen = max(eligible, key=lambda n:training[n]['average_r']) if eligible else 'baseline'
    full, trades = simulate(raw,c,start,end)
    held, _ = simulate(raw,variants[chosen],mid,end)
    baseline_test, _ = simulate(raw,c,mid,end)
    Path('reports').mkdir(exist_ok=True)
    pd.DataFrame(trades).to_csv('reports/baseline_trades.csv',index=False)
    summary = {'start':str(start),'end':str(end),'baseline':full,'training':training,
               'chosen':chosen,'chosen_holdout':held,'baseline_holdout':baseline_test}
    Path('reports/results.json').write_text(json.dumps(summary,indent=2)+'\n')
    header = '| Period / variant | Trades | Win rate | Avg net R | Profit factor | Max MTM drawdown | Net R |\n|---|---:|---:|---:|---:|---:|---:|'
    lines = ['# BTCUSD backtest report', '',
             f'Generated: {pd.Timestamp.now(tz="UTC").isoformat()}',
             f'Evaluation: {start} through {end} (exclusive). Training/test split: {mid}.',
             f'Source: [Bitstamp BTCUSD hourly via CryptoDataDownload]({URL}).',
             f'Raw-file SHA256: `{hashlib.sha256(DATA.read_bytes()).hexdigest()}`.',
             f'Processed hourly input SHA256 (includes repairs): `{input_hash}`.',
             f'Rows including warm-up: {len(raw):,}; original gaps: {gaps}; candles repaired from official Bitstamp API: {repaired}; remaining gaps: 0. Data is spot BTC/USD, not Deriv CFD quotes.',
             '', '## Baseline and years', '', header, table_row('Full baseline',full)]
    for year in range(start.year,end.year+1):
        a=max(start,pd.Timestamp(f'{year}-01-01',tz='UTC'))
        b=min(end,pd.Timestamp(f'{year+1}-01-01',tz='UTC'))
        if a < b:
            yearly,_=simulate(raw,c,a,b)
            lines.append(table_row(str(year),yearly))
    lines += ['', 'Yearly simulations close positions at each year boundary, so their totals can differ from the continuous full run.',
              '', '## Training-only variant selection', '', header]
    lines += [table_row(n,s) for n,s in training.items()]
    lines += ['', f'Chosen research candidate: **{chosen}**, highest training average net R among variants with at least 20 trades. '
              'Four candidates were specified before selection. Holdout was not used to tune thresholds.',
              '', header, table_row('Chosen candidate: untouched second half',held),
              table_row('Baseline: untouched second half',baseline_test), '']
    edge = full['average_r'] > 0 and baseline_test['average_r'] > 0
    lines += [('Baseline has positive historical net expectancy in both full and held-out samples; this is not proof of future profitability.' if edge else
               '**The baseline does not demonstrate a consistent edge after modeled costs. Do not describe it as profitable.**'),
              ('The chosen variant has positive holdout expectancy, but this single split is weak evidence and requires forward demo testing.' if held['average_r']>0 else
               '**The training-selected variant also fails to show positive holdout expectancy. No variant is promoted to live trading.**'),
              f'The config retains the requested baseline. Scheduled research alerts are {"enabled" if c["enabled"] else "disabled"}; no trades are placed. Test notifications remain available.',
              '', '## Execution, sizing and limitations', '',
              '- EMA200 uses SMA seed, then standard EMA. RSI14 and ATR14 use SMA-seeded Wilder smoothing. Signals use only closed bars; extremes are in the preceding five bars, excluding the crossover bar.',
              '- Entry on the next hourly open (a feasible proxy for the previous close); fixed SL/TP from the signal close. Favorable gaps beyond 0.3 ATR or gaps past SL are skipped. Same-bar ambiguity always hits SL first; stop gaps use the worse open.',
              f'- Costs: {c["cost_bps_per_side"]} basis points per side ({2*c["cost_bps_per_side"]} bps round trip) as a spread, fee and slippage proxy. Not a verified Deriv spread. No financing/swap costs; stress test costs before use.',
              '- Each signal is simulated independently, including overlapping positions, matching the alert stream. Fixed $10 nominal risk per trade on a $1,000 starting account; no compounding, leverage, margin constraints, or portfolio risk cap.',
              '- Average R and profit factor include both-side costs and period-end exits. Win means positive net result. R denominator is the original 1.5 ATR stop distance (variant-specific).',
              '- Drawdown uses aggregate hourly close mark-to-market equity, including costs and overlapping trades. Intrahour drawdown can be worse. Yearly results restart at $1,000.',
              '- Delayed manual fills, phone delivery failures, live spot-source differences, Deriv CFD basis/spread and discretionary skips are not reproduced. No backtest proves profitability.',
              '- 4H bars require four complete hourly bars. Each split closes open positions and begins flat; indicators use earlier data causally. A single chronological split does not establish statistical significance.',
              '', '## Reproduce', '', '`python backtest.py` downloads the file if absent and writes this report, results JSON and individual baseline trades. The download can change; use the recorded SHA256 to identify this run. Market data retains its provider licence (CC BY-NC-SA); it is not covered by the code MIT licence.']
    Path('reports/backtest.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
