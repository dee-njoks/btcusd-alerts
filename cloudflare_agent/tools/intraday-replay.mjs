// One fixed paper candidate; no parameter search and no claim of an out-of-sample edge.
import {readFileSync,writeFileSync} from 'node:fs';
import {kraken} from '../src/kraken.mjs';
import {decide} from '../src/strategy.mjs';
import {iso,seconds} from '../src/engine.mjs';
const watching=process.argv[2]==='pattern-watch';
const c=JSON.parse(readFileSync(new URL(watching?'../pattern-watch.json':'../intraday-paper.json',import.meta.url)));
const step=seconds(c);
const data=await kraken(c,true), bars=data.bars.filter(x=>x.epoch+step<=Date.now()/1000);
const reasons={},candidates=[],trades=[];let position=null,equity=100,peak=100,drawdown=0,lastEntry=-Infinity;
const fee=.001,slip=.0005;
const quotedSpreadFraction=(data.tick.ask-data.tick.bid)/((data.tick.ask+data.tick.bid)/2);
for(let i=100;i<bars.length;i++) {
  const bar=bars[i];
  if(position) {
    const p=position,stop=p.side==='BUY'?bar.low<=p.stop:bar.high>=p.stop,target=p.side==='BUY'?bar.high>=p.target:bar.low<=p.target;
    const timed=bar.epoch-p.opened>=c.exit_watch_max_hours*3600;
    if(stop||target||timed) {
      const direction=p.side==='BUY'?1:-1;
      const stopFill=p.side==='BUY'?Math.min(p.stop,bar.open):Math.max(p.stop,bar.open);
      const exit=(stop?stopFill:target?p.target:bar.close)*(1-direction*slip);
      const r=(direction*(exit-p.entry)-fee*(p.entry+exit))/p.distance;
      equity+=p.quantity*p.distance*r;peak=Math.max(peak,equity);drawdown=Math.max(drawdown,(peak-equity)/peak);
      trades.push({side:p.side,opened:iso(p.opened),closed:iso(bar.epoch+step),r,exit_reason:stop?'SL':target?'TP':'time',equity});position=null;
    }
  }
  if(i===bars.length-1)break;
  const closed=bar.epoch+step, next=bars[i+1], now=closed+1;
  const tick={bid:next.open*(1-quotedSpreadFraction/2),ask:next.open*(1+quotedSpreadFraction/2),epoch:now};
  const signal=decide(bars.slice(0,i+1),data.daily,tick,c,now,data.hourly);
  reasons[signal.reason]=(reasons[signal.reason]??0)+1;
  if(signal.side==='WAIT')continue;
  candidates.push({closed:iso(closed),side:signal.side,pattern:signal.pattern});
  if(position||now-lastEntry<c.cooldown_minutes*60)continue;
  const direction=signal.side==='BUY'?1:-1,fill=signal.entry*(1+direction*slip);
  if(direction*(fill-signal.skip_level)>0 || direction*(signal.target-fill)<=0)continue;
  const distance=Math.abs(fill-signal.stop),quantity=Math.min(equity*.01/distance,equity/fill);
  position={side:signal.side,entry:fill,stop:signal.stop,target:signal.target,distance,quantity,opened:next.epoch};lastEntry=now;
}
const wins=trades.filter(x=>x.r>0),gains=trades.reduce((s,x)=>s+Math.max(0,x.r),0),losses=-trades.reduce((s,x)=>s+Math.min(0,x.r),0);
const report={generated_at:new Date().toISOString(),strategy:c.strategy,variants_tested:1,period:{first:iso(bars[100].epoch),last:iso(bars.at(-1).epoch+step)},candles_evaluated:bars.length-101,
  methodology:'Short retrospective diagnostic only. Next-open quotes use the current observed spread fraction as a proxy for unavailable historical quotes; fills add 0.05% slippage per side and 0.1% fee per side. Up to 1% equity planned risk with a 1x notional cap. SL first if both touched. One position. Exits model SL/TP/time; live reversal advisories are not modeled. Short-side simulation omits borrow/CFD funding and broker minimum lots. No train/validation/holdout selection; no evidence of profitability.',
  quoted_spread_fraction:quotedSpreadFraction,
  candidate_count:candidates.length,reasons,completed_trades:trades.length,open_trade:position?{side:position.side,opened:iso(position.opened)}:null,
  win_rate:trades.length?wins.length/trades.length:null,average_r:trades.length?trades.reduce((s,x)=>s+x.r,0)/trades.length:null,profit_factor:losses?gains/losses:null,
  ending_balance_realized:equity,max_realized_drawdown:drawdown,latest_candidates:candidates.slice(-12),trades};
writeFileSync(new URL(watching?'../pattern-watch-replay.json':'../intraday-replay.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({...report,trades:undefined},null,2));
