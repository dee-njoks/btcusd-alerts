import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock,patch
import uuid
import numpy as np
import pandas as pd
import bot
from deriv_public import PublicClient,fetch
from price_action import Bar,config,bias,decide
from runtime import plan,wait_for_close
from verify_price_action_parity import fixtures


def example():
    now=pd.Timestamp('2026-12-20T12:05:05Z')
    idx=pd.date_range(end=now.floor('5min'),periods=1500,freq='5min')
    price=np.linspace(95,100,len(idx))
    raw=pd.DataFrame(dict(open=price,high=price+1,low=price-1,close=price,volume=0),index=idx)
    b=fixtures()[0][0]
    for i in range(1,23): raw.iloc[-1-i,:4]=list(b[i])
    tick=dict(ask=102.91,bid=102.9,quote=102.905,epoch=int(now.timestamp()),pip_size=3,symbol='cryBTCUSD')
    return raw,tick,now


class PriceActionTests(unittest.TestCase):
    def test_uploaded_golden_patterns_both_directions(self):
        self.assertEqual(len(fixtures()),14)

    def test_higher_timeframe_bias(self):
        for side in (1,-1,0):
            close=100+side*np.arange(101)
            self.assertEqual(bias(pd.DataFrame({'close':close})),side)

    def test_breakout_prices_and_no_forming_candle_lookahead(self):
        raw,q,now=example(); c=config()
        result,why=decide(raw,q,c,now)
        self.assertEqual(why,'setup'); self.assertEqual(result['side'],1); self.assertEqual(result['kind'],1)
        self.assertLess(result['sl'],result['entry']); self.assertGreater(result['tp'],result['entry'])
        self.assertAlmostEqual((result['tp']-result['entry'])/(result['entry']-result['sl']),2,places=2)
        raw.iloc[-1,:4]=[999,1000,998,999]
        future=raw.iloc[[-1]].copy(); future.index+=pd.Timedelta(minutes=5)
        second,_=decide(pd.concat([raw,future]),q,c,now)
        self.assertEqual(result,second)

    def test_short_mirrors_long(self):
        raw,q,now=example(); c=config()
        original=raw.copy()
        raw['open']=200-original.open; raw['close']=200-original.close
        raw['high']=200-original.low; raw['low']=200-original.high
        q.update(ask=97.1,bid=97.09,quote=97.095)
        result,why=decide(raw,q,c,now)
        self.assertEqual(why,'setup'); self.assertEqual(result['side'],-1)
        self.assertGreater(result['sl'],result['entry']); self.assertLess(result['tp'],result['entry'])

    def test_freshness_spread_chase_and_missing_bar_fail_closed(self):
        raw,q,now=example(); c=config()
        result,why=decide(raw,q,c,now+pd.Timedelta(seconds=31)); self.assertIsNone(result)
        bad={**q,'ask':104}; result,why=decide(raw,bad,c,now); self.assertIsNone(result); self.assertIn('spread',why)
        bad={**q,'ask':105.01,'bid':105}; result,why=decide(raw,bad,c,now); self.assertIsNone(result); self.assertEqual(why,'price moved')
        result,why=decide(raw.drop(raw.index[-10]),q,c,now); self.assertIsNone(result); self.assertIn('gaps',why)

    def test_public_client_rejects_any_account_or_trading_payload(self):
        ws=Mock(); client=PublicClient(ws)
        for payload in ({'authorize':'not-a-real-token'},{'buy':'contract'},{'sell':'contract'},{'mt5_login':'1'},{'ticks':'cryBTCUSD','authorize':'x'}):
            with self.assertRaises(ValueError): client.request(payload)
        ws.send.assert_not_called()

    def test_bounded_wait_hits_next_boundary_without_real_sleep(self):
        now=[pd.Timestamp('2026-12-20T12:05:20Z')]
        def sleep(n): now[0]+=pd.Timedelta(seconds=n)
        wait_for_close(config(),clock=lambda:now[0],sleep=sleep)
        self.assertEqual(now[0],pd.Timestamp('2026-12-20T12:10:03Z'))

    def test_runtime_reserves_once_and_cap_prevents_network_wait(self):
        raw,q,now=example(); folder=Path('tests/_runtime')/uuid.uuid4().hex; folder.mkdir(parents=True)
        state=folder/'state.json'; out=folder/'outbox.json'
        state.write_text(json.dumps({'last_custom_check':now.isoformat()}))
        try:
            p=config(); p['enabled']=True
            with patch('runtime.pa_config',return_value=p),patch('runtime.fetch',return_value=(raw,q)):
                plan(state,out,wait=False,clock=lambda:now)
                self.assertEqual(len(json.loads(out.read_text())['messages']),1)
                plan(state,out,wait=False,clock=lambda:now)
                self.assertFalse(out.exists())
                self.assertEqual(json.loads(state.read_text())['delivery']['reserved_count'],1)
            from custom_alerts import load_config
            c=load_config(); c['max_messages_per_day']=0
            with patch('runtime.load_config',return_value=c),patch('runtime.fetch') as fetch,patch('runtime.wait_for_close') as wait:
                plan(state,out,clock=lambda:now)
                fetch.assert_not_called(); wait.assert_not_called()
        finally:
            state.unlink(missing_ok=True); out.unlink(missing_ok=True); folder.rmdir()

    def test_expired_setup_dropped_at_delivery(self):
        folder=Path('tests/_runtime')/uuid.uuid4().hex; folder.mkdir(parents=True); out=folder/'outbox.json'
        out.write_text(json.dumps({'messages':[{'body':'synthetic test','expires_at':'2000-01-01T00:00Z'}]}))
        try:
            with patch('bot.OUTBOX',out),patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'FAKE','TELEGRAM_CHAT_ID':'1'}),patch('bot.requests.post') as send:
                bot.send(); send.assert_not_called()
        finally:
            out.unlink(missing_ok=True); folder.rmdir()

    def test_fetch_refetches_history_if_boundary_crossed(self):
        ws=Mock(); ticks=iter([1199,1200,1202,1203]); requests=[]; pending=[]
        def send(text):
            r=json.loads(text); requests.append(r)
            if 'active_symbols' in r:
                result={'active_symbols':[dict(underlying_symbol='cryBTCUSD',underlying_symbol_name='BTC/USD',exchange_is_open=1,is_trading_suspended=0)]}
            elif 'ticks_history' in r:
                result={'candles':[dict(epoch=i*300,open=100,high=101,low=99,close=100) for i in range(3)]}
            else:
                result={'tick':dict(symbol='cryBTCUSD',epoch=next(ticks),bid=100,ask=100.1,quote=100.05,pip_size=3)}
            pending.append(json.dumps({**result,'req_id':r['req_id']}))
        ws.send.side_effect=send; ws.recv.side_effect=lambda **kw:pending.pop(0)
        connection=Mock(); connection.__enter__=Mock(return_value=ws); connection.__exit__=Mock(return_value=False)
        with patch('deriv_public.connect',return_value=connection):
            bars,tick=fetch()
        self.assertEqual(tick['epoch'],1203)
        self.assertEqual(sum('ticks_history' in r for r in requests),2)

    def test_invalid_paper_config_does_not_disable_custom_delivery(self):
        _,_,now=example(); folder=Path('tests/_runtime')/uuid.uuid4().hex; folder.mkdir(parents=True)
        state=folder/'state.json'; out=folder/'outbox.json'
        def custom(*args):
            state.write_text(json.dumps({'delivery':{'day':now.strftime('%Y-%m-%d'),'reserved_count':1}}))
            out.write_text(json.dumps({'messages':['custom observation']}))
        try:
            with patch('runtime.custom_plan',side_effect=custom),patch('runtime.pa_config',side_effect=ValueError('invalid config')),patch('runtime.fetch') as fetch:
                plan(state,out,clock=lambda:now)
                fetch.assert_not_called()
            self.assertEqual(json.loads(out.read_text())['messages'],['custom observation'])
        finally:
            state.unlink(missing_ok=True); out.unlink(missing_ok=True); folder.rmdir()


if __name__=='__main__': unittest.main()
