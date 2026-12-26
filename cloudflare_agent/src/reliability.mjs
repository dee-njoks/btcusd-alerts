import {fresh, seconds, validate} from './engine.mjs';

export function safeReason(error) {
  const allowed = ['Stale or invalid quote','Public WebSocket upgrade failed','Public socket closed','Public market timeout','Public market request failed','Boundary crossed while downloading','Missing executable BTCUSD quote','Insufficient candles','Gaps or unaligned candles','Invalid OHLC','Newly closed candle unavailable','New candle requires history','Missing candles','Public REST connection failed','Public REST request failed','Unexpected public BTCUSD response','Public REST rate limited','Public REST cooldown'];
  return allowed.includes(error?.message) || /^Public WebSocket upgrade failed \(HTTP \d{3}\)$/.test(error?.message ?? '') ? error.message : 'Public data evaluation failed';
}

export async function loadCurrent(load, c, history, now = () => Date.now() / 1000, sleep = ms => new Promise(resolve => setTimeout(resolve, ms))) {
  for (let attempt = 1; attempt <= c.data_attempts; attempt++) {
    try {
      const result = await load(c, history);
      const checked = now();
      if (!fresh(result.tick, c, checked)) throw new Error('Stale or invalid quote');
      if (history) {
        if (!Array.isArray(result.bars) || !Array.isArray(result.daily)) throw new Error('New candle requires history');
        const step = seconds(c), closed = Math.floor(checked / step) * step;
        const bars = result.bars.filter(x => x.epoch + step <= closed);
        validate(bars, step); validate(result.daily.filter(x => x.epoch + 86400 <= checked), 86400);
        if (bars.at(-1).epoch + step !== closed) throw new Error('Newly closed candle unavailable');
        if(['intraday_experimental','pattern_watch'].includes(c.strategy)) {
          const h=(result.hourly??[]).filter(x=>x.epoch+3600<=checked); validate(h,3600);
          if(h.at(-1).epoch+3600!==Math.floor(checked/3600)*3600) throw new Error('Newly closed candle unavailable');
        }
      }
      return result;
    } catch (error) {
      // Respect provider Retry-After. Long cooldowns are handled by the next scheduled run.
      const delay = Math.max(c.data_retry_delay_ms, (error.retryAfterSeconds ?? 0) * 1000);
      if (attempt === c.data_attempts || delay > 5000) throw error;
      await sleep(delay);
    }
  }
}
