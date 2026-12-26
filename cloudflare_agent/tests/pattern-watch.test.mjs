import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decide} from '../src/strategy.mjs';
import {entryMessage} from '../src/engine.mjs';
import {plan,validateConfig,reserve} from '../src/planner.mjs';
const c=JSON.parse(readFileSync(new URL('../pattern-watch.json',import.meta.url)));
function sample(sell=false) {
  const closed=Date.parse('2026-12-26T12:15:00Z')/1000,now=closed+5;
  let bars=Array.from({length:200},(_,i)=>{const p=100+i*.01;return {epoch:closed-(200-i)*300,open:p-.02,close:p,high:p+1,low:p-1};});
  const p=bars.slice(-8,-2).reduce((s,x)=>s+x.close,0)/6+.05/6;
  Object.assign(bars.at(-2),{open:p+.05,close:p-.05,high:p+.08,low:p-.08});
  Object.assign(bars.at(-1),{open:p-.1,close:p+.1,high:p+.13,low:p-.13});
  let hourly=Array.from({length:200},(_,i)=>{const v=122-i*.1;return {epoch:Math.floor(closed/3600)*3600-(200-i)*3600,open:v+.02,close:v,high:v+1,low:v-1};});
  const mirror=x=>({...x,open:300-x.open,close:300-x.close,high:300-x.low,low:300-x.high});
  if(sell){bars=bars.map(mirror);hourly=hourly.map(mirror);}
  return {bars,hourly,closed,now,tick:{bid:bars.at(-1).close-.005,ask:bars.at(-1).close+.005,epoch:now}};
}
test('M5 watch reports a real directional pattern even with opposing H1 context, explicitly as observation',()=>{
  validateConfig(c);
  for(const sell of [false,true]) {
    const f=sample(sell),s=decide(f.bars,[],f.tick,c,f.now,f.hourly);
    assert.equal(s.side,sell?'SELL':'BUY');assert.equal(s.pattern,'engulf');
    const text=entryMessage(s,c);assert.match(text,/PAPER PATTERN WATCH ONLY/);assert.match(text,/Hypothetical entry/);assert.match(text,/not a confirmed trade recommendation/);
    assert.match(s.context,/context only/);
  }
});
test('M5 watch cannot fabricate a pattern, use forming bars or replay an expired observation',()=>{
  const f=sample(),s=decide(f.bars,[],f.tick,c,f.now,f.hourly);
  assert.deepEqual(decide([...f.bars,{epoch:f.closed,open:1,high:9999,low:1,close:1}],[],f.tick,c,f.now,f.hourly),s);
  assert.match(decide(f.bars,[],f.tick,c,f.now+130,f.hourly).reason,/expired/);
  assert.equal(decide(f.bars.slice(0,-2),[],f.tick,c,f.now,f.hourly).side,'WAIT');
  assert.throws(()=>validateConfig({...c,paper_only:false}));
});
test('M5 watch uses the shared budget, dedup and live-quote guards',()=>{
  const f=sample(),state={};
  assert.equal(plan(state,c,f.tick,f.now,f.bars,[],f.hourly).length,1);
  assert.deepEqual(plan(state,c,{...f.tick,epoch:f.now+60},f.now+60),[]);assert.equal(state.budget.count,1);
  assert.equal(decide(f.bars,[],{...f.tick,epoch:f.now-61},c,f.now,f.hourly).side,'WAIT');
  assert.equal(decide(f.bars,[],{...f.tick,ask:f.tick.bid+10},c,f.now,f.hourly).side,'WAIT');
});
test('a separate paper setup exit is not muted by the previous setup exit, but duplicates remain suppressed',()=>{
  const state={},f=sample();
  assert.ok(reserve(state,'exit:one','exit','level reached',f.now,c));
  assert.ok(reserve(state,'exit:two','exit','level reached',f.now+60,c));
  assert.equal(reserve(state,'exit:two','exit','level reached',f.now+61,c),null);
  assert.equal(state.budget.count,2);
});
