import json
import os
from pathlib import Path
import tempfile
import uuid
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
import bot
import market
from backtest import simulate
from strategy import config, indicators, wilder


def candles(n=350):
    idx=pd.date_range('2025-01-01',periods=n,freq='h',tz='UTC')
    price=np.linspace(100,200,n)
    return pd.DataFrame({'open':price,'high':price+2,'low':price-2,'close':price,'volume':1},index=idx)


class StrategyTests(unittest.TestCase):
    def test_causal_indicators(self):
        c=config(); d=candles()
        a=indicators(d,c); b=indicators(d.iloc[:300],c)
        pd.testing.assert_frame_equal(a.iloc[:300],b)
        self.assertTrue(a.ema.iloc[:199].isna().all())
        self.assertAlmostEqual(a.ema.iloc[199],d.close.iloc[:200].mean())

    def test_wilder_seed(self):
        out=wilder(pd.Series([np.nan,1,2,3,4]),3)
        self.assertEqual(out.iloc[3],2)
        self.assertAlmostEqual(out.iloc[4],8/3)

    def test_exact_rsi_crosses(self):
        c=config(); d=candles(210)
        rsi=pd.Series(50.,index=d.index); rsi.iloc[-5:]=[34,38,39,40,41]
        # Indicator math tested separately; isolate exact crossing predicates here.
        with patch('strategy.wilder',side_effect=[rsi/(100-rsi),pd.Series(1.,index=d.index),pd.Series(4.,index=d.index)]):
            self.assertEqual(indicators(d,c).direction.iloc[-1],1)
        rsi.iloc[-2:]=[41,42]
        with patch('strategy.wilder',side_effect=[rsi/(100-rsi),pd.Series(1.,index=d.index),pd.Series(4.,index=d.index)]):
            self.assertEqual(indicators(d,c).direction.iloc[-1],0)
        d['close']=d.close[::-1].to_numpy()
        rsi.iloc[-5:]=[66,64,63,60,59]
        with patch('strategy.wilder',side_effect=[rsi/(100-rsi),pd.Series(1.,index=d.index),pd.Series(4.,index=d.index)]):
            self.assertEqual(indicators(d,c).direction.iloc[-1],-1)

    def test_stop_first_and_costs(self):
        c=config(); d=candles(4)
        d.loc[:,'open']=100.; d.loc[:,'close']=100.
        d.loc[:,'high']=110.; d.loc[:,'low']=90.
        enriched=d.assign(direction=[1,0,0,0],atr=2.,ema=90.,rsi=45.)
        with patch('backtest.indicators',return_value=enriched):
            stats,trades=simulate(d,c,d.index[1],d.index[-1]+pd.Timedelta(hours=1))
        self.assertEqual(trades[0]['reason'],'SL')
        self.assertEqual(trades[0]['exit_price'],97.)
        self.assertAlmostEqual(stats['average_r'],-1-(100+97)*.001/3)


class ReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.c=config_original.copy()
        self.c['enabled']=True
        self.folder=Path('tests') / '_runtime' / uuid.uuid4().hex
        self.folder.mkdir(parents=True)
        self.state=self.folder/'state.json'; self.outbox=self.folder/'outbox.json'
        self.patches=[patch('bot.STATE',self.state),patch('bot.OUTBOX',self.outbox),patch('bot.config',return_value=self.c)]
        for p in self.patches: p.start()
    def tearDown(self):
        for p in self.patches: p.stop()
        self.state.unlink(missing_ok=True); self.outbox.unlink(missing_ok=True)
        self.folder.rmdir()

    def test_reservation_prevents_second_send(self):
        # Isolate deduplication from wall-clock minute; expiry is tested separately.
        self.c['max_delay_minutes']=120
        d=candles(); now=pd.Timestamp.now(tz='UTC').floor('h')
        d.index=pd.date_range(end=now-pd.Timedelta(hours=1),periods=len(d),freq='h')
        enriched=d.assign(direction=1,atr=2.,ema=90.,rsi=45.)
        with patch('bot.live',return_value=(d,'test')),patch('bot.indicators',return_value=enriched):
            bot.plan(); self.assertTrue(self.outbox.exists())
            bot.plan(); self.assertFalse(self.outbox.exists())
        self.assertIn('last_signaled_close',json.loads(self.state.read_text()))

    def test_error_throttled(self):
        with patch('bot.live',side_effect=RuntimeError()):
            bot.plan(); self.assertTrue(self.outbox.exists())
            bot.plan(); self.assertFalse(self.outbox.exists())

    def test_no_retry_or_secret_in_send_error(self):
        self.outbox.write_text(json.dumps({'message':'test'}))
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'SECRET','TELEGRAM_CHAT_ID':'1'}),patch('bot.requests.post',side_effect=RuntimeError('SECRET')) as req:
            with self.assertRaisesRegex(RuntimeError,'delivery uncertain') as err:
                bot.send()
            self.assertNotIn('SECRET',str(err.exception)); self.assertEqual(req.call_count,1)

    def test_live_fallback_and_closed_only(self):
        now=pd.Timestamp('2025-01-15T14:07Z'); d=candles()
        d.index=pd.date_range(end=now.floor('h'),periods=len(d),freq='h')
        with patch('market.kraken',side_effect=RuntimeError()),patch('market.coinbase',return_value=d):
            result,source=market.live(self.c,now)
        self.assertEqual(source,'coinbase')
        self.assertEqual(result.index[-1],now.floor('h')-pd.Timedelta(hours=1))

    def test_stale_data_rejected(self):
        with patch('market.kraken',return_value=candles()),patch('market.coinbase',return_value=candles()),patch('market.bitstamp',return_value=candles()):
            with self.assertRaises(RuntimeError):
                market.live(self.c,pd.Timestamp('2026-01-01',tz='UTC'))

    def test_late_signal_not_sent(self):
        now=pd.Timestamp.now(tz='UTC')
        d=candles()
        d.index=pd.date_range(end=now-pd.Timedelta(hours=2),periods=len(d),freq='h')
        enriched=d.assign(direction=1,atr=2.,ema=90.,rsi=45.)
        with patch('bot.live',return_value=(d,'test')),patch('bot.indicators',return_value=enriched):
            bot.plan()
        self.assertFalse(self.outbox.exists())

    def test_disabled_bot_never_fetches(self):
        self.c['enabled']=False
        with patch('bot.live') as fetch:
            bot.plan()
            fetch.assert_not_called()

    def test_successful_delivery_attempt_once(self):
        self.outbox.write_text(json.dumps({'message':'test'}))
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'SECRET','TELEGRAM_CHAT_ID':'1'}),patch('bot.requests.post') as req:
            req.return_value.status_code=200
            req.return_value.json.return_value={'ok':True}
            bot.send(); bot.send()
            self.assertEqual(req.call_count,1)


config_original=config()
if __name__=='__main__': unittest.main()
