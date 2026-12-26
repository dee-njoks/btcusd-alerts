import {decide as strict, exitReason} from './engine.mjs';
import {intraday} from './intraday.mjs';
export {exitReason};
export function decide(bars,daily,tick,c,now,hourly) {
  return c.strategy==='intraday_experimental'?intraday(bars,daily,tick,c,now,hourly):strict(bars,daily,tick,c,now);
}
