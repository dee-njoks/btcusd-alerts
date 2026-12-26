import {decide as strict, exitReason as strictExit} from './engine.mjs';
import {intraday} from './intraday.mjs';
export function exitReason(watch,tick,c,now,bars,daily) {
  return strictExit(watch,tick,c,now,bars,c.strategy==='intraday_experimental'?undefined:daily);
}
export function decide(bars,daily,tick,c,now,hourly) {
  return c.strategy==='intraday_experimental'?intraday(bars,daily,tick,c,now,hourly):strict(bars,daily,tick,c,now);
}
