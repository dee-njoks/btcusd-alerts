"""Historical replay of the deployed paper rules; no orders or Telegram sends."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import ssl
import pandas as pd
from websockets.sync.client import connect
from deriv_public import URL,PublicClient
from market import frame
from price_action import config,decide


def data(date,end):
    path=Path(f'data/intraday_{date}_deriv_m5.json'); path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with connect(URL,ssl=ssl.create_default_context(),open_timeout=15) as ws:
            result=PublicClient(ws).request({'ticks_history':'cryBTCUSD','style':'candles','granularity':300,'count':1700,'end':str(int(end.timestamp()))})
        path.write_text(json.dumps(result))
    result=json.loads(path.read_text())
    d=frame([[int(r['epoch']),r['open'],r['high'],r['low'],r['close'],0] for r in result['candles']])
    if not (d.index.to_series().diff().dropna()==pd.Timedelta(minutes=5)).all(): raise ValueError('Historical candle gaps')
    return d,path


def stop_target(side,sl,tp,bar,spread):
    """Exit executable-side OHLC; conservative stop-first ambiguity and gaps."""
    offset=-side*spread/2
    low=bar.low+offset; high=bar.high+offset; opening=bar.open+offset
    stop=low<=sl if side==1 else high>=sl
    target=high>=tp if side==1 else low<=tp
    if stop: return (min(opening,sl) if side==1 else max(opening,sl)),'SL'
    if target: return tp,'TP'
    return None,None


def simulate(raw,start,end,c,spread,fee,slip,balance=1000):
    equity=balance; trades=[]; position=None; last_alert=None; counts=Counter(); alerts=[]; daily=Counter(); curve=[equity]
    fee_total=0.; slippage_total=0.; max_leverage=0.
    def close(rawexit,when,reason):
        nonlocal equity,position,fee_total,slippage_total
        p=position; side=p['side']; fill=rawexit*(1-side*slip)
        exit_fee=p['qty']*fill*fee
        equity+=side*p['qty']*(fill-p['fill'])-exit_fee
        fee_total+=exit_fee; slippage_total+=p['qty']*abs(fill-rawexit)
        pnl=equity-p['equity_before']
        trades.append(dict(entry_utc=p['time'].isoformat(),entry_eat=p['time'].tz_convert('Africa/Nairobi').strftime('%Y-%m-%d %H:%M'),
                           exit_bar_end_eat=when.tz_convert('Africa/Nairobi').strftime('%Y-%m-%d %H:%M'),
                           direction='BUY' if side==1 else 'SELL',pattern=p['name'],entry=p['fill'],quoted_entry=p['entry'],
                           sl=p['sl'],tp=p['tp'],exit=fill,quantity_btc=p['qty'],result=reason,pnl=pnl,r=pnl/p['risk']))
        position=None
    for when,bar in raw.loc[(raw.index>=start)&(raw.index<end)].iterrows():
        tick=dict(epoch=int(when.timestamp()),ask=float(bar.open+spread/2),bid=float(bar.open-spread/2),quote=float(bar.open),pip_size=3)
        s,reason=decide(raw,tick,c,when)
        counts[reason]+=1
        if reason in ('insufficient or stale M5 history','gaps in M5 history'): raise ValueError(reason)
        if s:
            counts['raw_setups']+=1
            if last_alert and (when-last_alert).total_seconds()<c['cooldown_minutes']*60:
                counts['cooldown_skips']+=1
            elif daily[when.strftime('%Y-%m-%d')]>=10:
                counts['cap_skips']+=1
            else:
                last_alert=when; daily[when.strftime('%Y-%m-%d')]+=1
                alerts.append(dict(time=when.isoformat(),direction=s['side'],pattern=s['name']))
                if position is not None:
                    counts['open_position_skips']+=1
                else:
                    distance=abs(s['entry']-s['sl']); qty=equity*c['risk_percent']/100/distance
                    fill=s['entry']*(1+s['side']*slip); charge=qty*fill*fee
                    position={**s,'fill':fill,'qty':qty,'time':when,'equity_before':equity,'risk':qty*distance}
                    max_leverage=max(max_leverage,qty*fill/equity)
                    equity-=charge; fee_total+=charge; slippage_total+=qty*abs(fill-s['entry'])
        if position:
            p=position
            rawexit,why=stop_target(p['side'],p['sl'],p['tp'],bar,spread)
            if rawexit is not None:
                close(rawexit,when+pd.Timedelta(minutes=5),why)
            else:
                mark=bar.close-p['side']*spread/2
                curve.append(equity+p['side']*p['qty']*(mark-p['fill']))
        curve.append(equity if position is None else curve[-1])
    if position:
        mid=float(raw.loc[end].open) if end in raw.index else float(raw.loc[raw.index<end].close.iloc[-1])
        close(mid-position['side']*spread/2,end,'07:00 EAT cutoff')
        curve.append(equity)
    peak=balance; dd=0.
    for value in curve:
        peak=max(peak,value); dd=max(dd,(peak-value)/peak)
    wins=sum(t['pnl']>0 for t in trades)
    result=dict(starting_balance=balance,ending_balance=equity,pnl=equity-balance,return_pct=(equity/balance-1)*100,
                trades=len(trades),wins=wins,losses=sum(t['pnl']<0 for t in trades),win_rate=wins/len(trades) if trades else 0,
                counts=dict(counts),eligible_alerts=len(alerts),assumed_spread_usd=spread,fee_per_side=fee,slippage_per_side=slip,
                modeled_fees=fee_total,modeled_slippage=slippage_total,max_notional_to_equity=max_leverage,max_close_mark_drawdown=dd,
                ledger=trades,alerts=alerts)
    return result


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--date',default='2026-12-20'); parser.add_argument('--spread',type=float,default=1.5); args=parser.parse_args()
    start=pd.Timestamp(args.date,tz='Africa/Nairobi').tz_convert('UTC'); end=start+pd.Timedelta(hours=7)
    if end>pd.Timestamp.now(tz='UTC'): raise ValueError('Requested session has not finished')
    raw,path=data(args.date,end); c=config()
    if start not in raw.index or raw.loc[(raw.index>=start)&(raw.index<end)].shape[0]!=84: raise ValueError('Need all 84 session candles')
    scenarios={
        f'No extra fees/slippage; modeled ${args.spread:.2f} spread':simulate(raw,start,end,c,args.spread,0,0),
        'Cost stress: 0.10% fee + 0.05% slippage per side':simulate(raw,start,end,c,args.spread,.001,.0005)}
    dest=Path('reports')/f'session_{args.date}'; dest.mkdir(exist_ok=True)
    output=dict(date_eat=args.date,start_utc=str(start),end_utc=str(end),strategy_config=c,data_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scenarios=scenarios)
    (dest/'results.json').write_text(json.dumps(output,indent=2)+'\n')
    lines=[f'# BTCUSD price-action replay: {args.date}, 00:00–07:00 EAT','',f'UTC window: {start} to {end}. Starting account balance $1,000; configured risk {c["risk_percent"]}% of current equity per entry before costs (initial risk $5).',
           '', '**Hypothetical public-feed replay, not actual Deriv MT5 account profit.** The module was enabled after this morning window; no historical trades are claimed to have been sent or placed.',
           '', 'Uses all 84 M5 bars and earlier H1/M15 warm-up. The same `price_action.decide` rules run at each next-bar open, using only earlier closed candles. The configured 60-minute alert cooldown applies. One manually held position at a time; alerts while a position is open consume alert cooldown but do not open another position. Only new session entries are modeled; the account starts flat.',
           '', f'Historical public candles are quote OHLC, not historical bid/ask. A constant **${args.spread:.2f} full spread is ASSUMED**, not measured for this session or verified for MT5. Entries use next open +/- half spread. Exits use the executable side, stop-first if both SL/TP touch, adverse open for gaps. Unclosed positions are flattened at 07:00 EAT. Intrabar exit times are unknown; the table labels the containing candle end.',
           '', '| Scenario | Trades | Wins / losses | Net P&L | Return | Ending balance |','|---|---:|---:|---:|---:|---:|']
    for name,r in scenarios.items():
        lines.append(f"| {name} | {r['trades']} | {r['wins']} / {r['losses']} | ${r['pnl']:.2f} | {r['return_pct']:.2f}% | ${r['ending_balance']:.2f} |")
    for name,r in scenarios.items():
        pd.DataFrame(r['ledger']).to_csv(dest/('low_cost_trades.csv' if r['fee_per_side']==0 else 'cost_stress_trades.csv'),index=False)
        lines += ['',f'## {name}', '',f"Eligible alerts: {r['eligible_alerts']}; raw setups: {r['counts'].get('raw_setups',0)}; skipped while position open: {r['counts'].get('open_position_skips',0)}. Modeled commission ${r['modeled_fees']:.2f}; slippage ${r['modeled_slippage']:.2f}. Peak notional/equity: {r['max_notional_to_equity']:.2f}x.",
                  '', '| Entry EAT | Direction | Pattern | Filled entry | SL | TP | Result | P&L |','|---|---|---|---:|---:|---:|---|---:|']
        for t in r['ledger']: lines.append(f"| {t['entry_eat']} | {t['direction']} | {t['pattern']} | {t['entry']:,.3f} | {t['sl']:,.3f} | {t['tp']:,.3f} | {t['result']} | ${t['pnl']:.2f} |")
    lines += ['', '## Limits', '',
              '- No parameter tuning was performed on this window. Historical bid/ask, actual commission, swaps, broker minimum lot, stop restrictions, leverage/margin eligibility and manual execution delays are unknown. A wider spread can suppress signals entirely via the 0.15 ATR filter. The cost stress is an assumption, not an assertion of Deriv charges.',
              '- Position quantities follow the existing 0.5% risk formula and may require leveraged CFD exposure. No historical margin check is possible without account/contract data. Fees, slippage and gaps can make losses exceed the nominal $5 initial risk.',
              '- This assumes every eligible fresh close was evaluated and the full daily message allowance was available. Actual GitHub delays, missed runs, earlier-day cooldown/positions and other alert types can change which entries occur. The seven-hour sample cannot establish profitability.',
              f'- Download SHA256: `{output["data_sha256"]}`. Cached raw download is in ignored `{path}`. The frozen earlier research study is unchanged; these are separate user-requested session results.']
    (dest/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({name:{k:v for k,v in r.items() if k not in ('ledger','alerts')} for name,r in scenarios.items()},indent=2))


if __name__=='__main__': main()
