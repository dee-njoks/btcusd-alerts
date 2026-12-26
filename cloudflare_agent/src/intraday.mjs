// Separately defined experimental model. Not a literal implementation of the whole book.
import {validate, fresh, patterns, pivots, seconds} from './engine.mjs';
const average = a => a.reduce((s,x) => s+x,0) / a.length;
export function maDirection(d,c) {
  const fast = average(d.slice(-c.sma_fast).map(x => x.close)), slow = average(d.slice(-c.sma_slow).map(x => x.close)), close = d.at(-1).close;
  return fast > slow && close > slow ? 1 : fast < slow && close < slow ? -1 : 0;
}
export function intraday(bars,daily,tick,c,now,hourly) {
  const step = seconds(c), closed = Math.floor(now/step)*step;
  const d = bars.filter(x=>x.epoch+step<=closed), h = (hourly??[]).filter(x=>x.epoch+3600<=now);
  validate(d,step); validate(h,3600);
  const actual = d.at(-1).epoch+step, wait = reason=>({side:'WAIT',reason,closed:actual});
  if(actual!==closed || h.at(-1).epoch+3600!==Math.floor(now/3600)*3600) return wait('latest closed candle is missing');
  if(now-closed>c.maximum_signal_age_seconds) return wait('entry window expired; no historical replay');
  if(!fresh(tick,c,now)) return wait('quote stale or invalid');
  const watching=c.strategy==='pattern_watch',higher=maDirection(h,c);
  let direction=maDirection(d,c),found;
  if(watching) {
    found=patterns(d).filter(([name])=>c.patterns.includes(name));
    if(!found.length)return wait('no closed-candle pattern to watch');
    if(new Set(found.map(x=>x[1])).size!==1)return wait('conflicting closed-candle patterns');
    direction=found[0][1];
  } else {
    if(!direction||direction!==higher)return wait('M15/H1 moving-average trends disagree');
    found=patterns(d).filter(([name,side])=>c.patterns.includes(name)&&side===direction);
    if(!found.length)return wait('no closed-candle pattern with the intraday trend');
  }
  const ranges = d.slice(-c.atr_period).map((x,j)=>{
    const prev=d[d.length-c.atr_period+j-1].close;
    return Math.max(x.high-x.low,Math.abs(x.high-prev),Math.abs(x.low-prev));
  });
  const atr=average(ranges), bar=d.at(-1), spread=tick.ask-tick.bid;
  if(atr<=0 || spread>c.maximum_spread_atr*atr) return wait('spread exceeds limit');
  const entry=direction===1?tick.ask:tick.bid;
  if(Math.abs(entry-bar.close)>c.maximum_entry_move_atr*atr) return wait('price moved too far from signal close');
  const tolerance=c.level_tolerance_atr*atr, levels=pivots(d,c.pivot_left,c.pivot_right);
  const touches=[c.sma_fast,c.sma_slow].filter(p=>{
    const v=average(d.slice(-p).map(x=>x.close)); return bar.low-tolerance<=v&&v<=bar.high+tolerance;
  }).map(p=>'SMA'+p);
  const touched=(direction===1?levels.lows:levels.highs).some(x=>Math.abs((direction===1?bar.low:bar.high)-x.value)<=tolerance);
  if(!touches.length&&!touched) return wait('pattern is away from intraday levels');
  const pattern=found[0][0], edgeBar=pattern==='inside_breakout'?d.at(-3):bar;
  const edge=direction===1?edgeBar.low:edgeBar.high;
  const rawStop=edge-direction*c.stop_buffer_atr*atr, rawRisk=direction*(entry-rawStop);
  if(rawRisk<=spread) return wait('stop passed or too close');
  const risk=Math.max(rawRisk,c.minimum_stop_atr*atr), stop=entry-direction*risk, target=entry+direction*c.minimum_reward_risk*risk;
  return {side:direction===1?'BUY':'SELL',reason:watching?'paper pattern at an intraday level':'intraday trend + level + closed pattern',closed,pattern,entry,stop,target,rr:c.minimum_reward_risk,
    context:'H1 '+(higher===1?'up':higher===-1?'down':'mixed')+(watching?' (context only)':'')+'; Daily is informational',confluence:[...touches,...(touched?['confirmed intraday level']:[])].join(', '),
    expires:closed+c.maximum_signal_age_seconds,skip_level:bar.close+direction*c.maximum_entry_move_atr*atr};
}
