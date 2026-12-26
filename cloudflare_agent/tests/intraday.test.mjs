import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decide,exitReason} from '../src/strategy.mjs';
import {entryMessage} from '../src/engine.mjs';
import {validateConfig,plan,decisionSummary} from '../src/planner.mjs';
import {loadCurrent} from '../src/reliability.mjs';
const c=JSON.parse(readFileSync(new URL('../intraday-paper.json',import.meta.url)));
function fixture(bear=false) {
  const closed=Date.parse('2026-12-26T10:15:00Z')/1000,now=closed+5;
  const build=(step,slope,end)=>Array.from({length:200},(_,i)=>{const p=100+i*slope;return{epoch:end-(200-i)*step,open:p-.02,close:p,high:p+1,low:p-1};});
  let bars=build(900,.01,closed),hourly=build(3600,.5,Math.floor(closed/3600)*3600);
  const centre=bars.slice(-8,-2).reduce((s,x)=>s+x.close,0)/6+.05/6;
  Object.assign(bars.at(-2),{open:centre+.05,close:centre-.05,high:centre+.08,low:centre-.08});
  Object.assign(bars.at(-1),{open:centre-.1,close:centre+.1,high:centre+.13,low:centre-.13});
  const mirror=x=>({...x,open:500-x.open,close:500-x.close,high:500-x.low,low:500-x.high});
  if(bear){bars=bars.map(mirror);hourly=hourly.map(mirror);}
  const tick={bid:bars.at(-1).close-.005,ask:bars.at(-1).close+.005,epoch:now};
  return{bars,hourly,tick,now,closed};
}
test('experimental M15 produces both directions with H1 agreement and explicit paper label',()=>{
  validateConfig(c);
  for(const bear of [false,true]) {
    const f=fixture(bear),s=decide(f.bars,[],f.tick,c,f.now,f.hourly);
    assert.equal(s.side,bear?'SELL':'BUY');assert.equal(s.pattern,'engulf');
    assert.equal(s.rr,2);assert.ok(Math.abs(Math.abs(s.target-s.entry)/Math.abs(s.entry-s.stop)-2)<1e-10);
    assert.match(entryMessage(s,c),/PAPER ONLY/);
  }
});
test('forming M15 and H1 candles cannot change experimental decision',()=>{
  const f=fixture(),original=decide(f.bars,[],f.tick,c,f.now,f.hourly);
  const b={epoch:f.closed,open:1,high:999999,low:1,close:1};
  const h={...b,epoch:Math.floor(f.now/3600)*3600};
  assert.deepEqual(decide([...f.bars,b],[],f.tick,c,f.now,[...f.hourly,h]),original);
});
test('experimental model still rejects stale, expensive, expired or opposing-trend setups',()=>{
  const f=fixture(),bear=fixture(true);
  assert.equal(decide(f.bars,[],{...f.tick,epoch:f.now-61},c,f.now,f.hourly).side,'WAIT');
  assert.equal(decide(f.bars,[],{...f.tick,ask:f.tick.bid+10},c,f.now,f.hourly).reason,'spread exceeds limit');
  assert.match(decide(f.bars,[],f.tick,c,f.now+400,f.hourly).reason,/expired/);
  assert.equal(decide(f.bars,[],f.tick,c,f.now,bear.hourly).reason,'M15/H1 moving-average trends disagree');
});
test('M15 setup queues one paper message, preserves watch and does not repeat',()=>{
  const f=fixture(),state={};
  const first=plan(state,c,f.tick,f.now,f.bars,[],f.hourly);
  assert.equal(first.length,1);assert.equal(first[0].kind,'entry');assert.match(first[0].text,/PAPER ONLY/);
  assert.equal(state.watch.side,'BUY');assert.equal(state.budget.count,1);
  assert.deepEqual(plan(state,c,{...f.tick,epoch:f.now+60},f.now+60),[]);
  assert.equal(state.budget.count,1);
  assert.throws(()=>validateConfig({...c,paper_only:false}));
});
test('experimental data loader requires complete CLOSED H1 history',async()=>{
  const f=fixture(),daily=JSON.parse(readFileSync(new URL('./parity.generated.json',import.meta.url)))[0].daily;
  await assert.rejects(loadCurrent(async()=>({tick:f.tick,bars:f.bars,daily}),c,true,()=>f.now,async()=>{}),/Insufficient/);
  const data={tick:f.tick,bars:f.bars,daily,hourly:f.hourly};
  assert.equal((await loadCurrent(async()=>data,c,true,()=>f.now,async()=>{})).hourly.length,200);
});
test('experimental exit watch uses M15 evidence without requiring Daily confirmation',()=>{
  const f=fixture(),entry=f.tick.ask;
  const w={side:'BUY',entry,stop:entry-10,target:entry+20,opened:f.now-3600,closed:f.closed-900};
  assert.equal(exitReason(w,f.tick,c,f.now,f.bars,[]),null);
});
test('M15 diagnostics separate current-mode evaluations from legacy H1 rejections',()=>{
  const f=fixture(),state={evaluations:[{closed:f.closed-3600,side:'WAIT',reason:'old Daily veto',entry_delivery:'no_setup'}]};
  plan(state,c,f.tick,f.now,f.bars,[],f.hourly);
  const summary=decisionSummary(state,f.now,c);
  assert.equal(summary.evaluated_candles,1);assert.equal(summary.buy_candidates,1);
  assert.equal(summary.reasons['old Daily veto'],undefined);
});
