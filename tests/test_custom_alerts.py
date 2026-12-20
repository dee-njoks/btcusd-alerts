import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid
import numpy as np
import pandas as pd
from custom_alerts import load_config,evaluate,volatility,levels,plan
from delivery import reserve


class CustomTests(unittest.TestCase):
    def setUp(self):
        self.c=load_config()
        self.c['price_levels']=[]
        self.c['volatility']=[]; self.c['breakout_watch']=[]
        self.now=pd.Timestamp('2026-12-18T12:07Z')
        idx=pd.date_range(end=self.now.floor('h')-pd.Timedelta(hours=1),periods=1000,freq='h')
        self.d=pd.DataFrame(dict(open=100.,high=101.,low=99.,close=100.,volume=1.),index=idx)
        self.state={}

    def check(self,price,minute=0,source='bitstamp'):
        now=self.now+pd.Timedelta(minutes=minute)
        return evaluate(self.c,self.state,dict(price=price,bars=self.d,source=source,quote_time=now),now)

    def price_alert(self,repeat=False,cooldown=60):
        self.c['price_levels']=[dict(id='x',enabled=True,direction='above',price=105,repeat=repeat,cooldown_minutes=cooldown)]

    def test_one_shot_and_initial_baseline(self):
        self.price_alert()
        self.assertEqual(self.check(104),[])
        self.assertEqual(len(self.check(106,15)),1)
        self.assertEqual(self.check(107,30),[])
        self.check(104,45)
        self.assertEqual(self.check(106,60),[])

    def test_repeating_crossings_cooldown_and_no_deferred_spam(self):
        self.price_alert(True)
        self.check(104)
        self.assertEqual(len(self.check(106,15)),1)
        self.check(104,30)
        self.assertEqual(self.check(106,45),[])
        self.assertEqual(self.check(107,80),[])
        self.check(104,90)
        self.assertEqual(len(self.check(106,105)),1)

    def test_source_switch_and_outage_do_not_create_crossings(self):
        self.price_alert(True,0); self.check(104)
        self.assertEqual(self.check(106,15,'kraken'),[])
        self.check(104,30,'kraken')
        self.assertEqual(self.check(106,90,'kraken'),[])

    def test_new_level_seeds_even_with_existing_global_snapshot(self):
        self.check(104); self.price_alert()
        self.assertEqual(self.check(106,15),[])

    def test_cap_includes_errors_and_tests_and_resets_at_utc_midnight(self):
        self.assertEqual(len(reserve(self.state,['m']*15,10,self.now)),10)
        self.assertEqual(reserve(self.state,['error','test'],10,self.now),[])
        self.assertEqual(len(reserve(self.state,['m'],10,self.now+pd.Timedelta(days=1))),1)

    def test_cap_applies_across_alert_types(self):
        self.c['max_messages_per_day']=1
        self.c['price_levels']=[dict(id=x,enabled=True,direction='above',price=p,repeat=True,cooldown_minutes=0) for x,p in [('a',104),('b',105)]]
        self.check(103)
        self.assertEqual(len(self.check(106,15)),1)
        self.assertEqual(self.state['delivery']['reserved_count'],1)

    def test_baselines_exclude_latest_spike_and_need_full_30_days(self):
        d=self.d.copy(); d.iloc[-1,d.columns.get_loc('high')]=119
        result=volatility(d)
        self.assertAlmostEqual(result['atr_1h'],(2+18/14)/2)
        self.assertAlmostEqual(result['range_24h'],10)
        self.assertNotIn('range_24h',volatility(d.iloc[-720:]))

    def test_volatility_edge_rearm(self):
        self.c['volatility']=[dict(id='v',enabled=True,metric='atr_1h',multiplier=2,cooldown_minutes=0)]
        with patch('custom_alerts.volatility',side_effect=[{'atr_1h':1},{'atr_1h':3},{'atr_1h':3},{'atr_1h':1},{'atr_1h':3}]):
            self.assertEqual(self.check(100),[])
            self.assertEqual(len(self.check(100,15)),1)
            self.assertEqual(self.check(100,30),[])
            self.assertEqual(self.check(100,45),[])
            self.assertEqual(len(self.check(100,60)),1)

    def test_breakout_previous_complete_day_and_week(self):
        self.c['breakout_watch']=[dict(id='b',enabled=True,period='day',direction='both',cooldown_minutes=0)]
        self.assertEqual(levels(self.d,self.now)['day']['high'],101)
        self.check(100)
        self.assertEqual(len(self.check(102,15)),1)
        self.assertEqual(self.check(103,30),[])
        self.assertEqual(len(self.check(98,45)),1)

    def test_summary_once_and_within_grace(self):
        self.c['daily_summary']['enabled']=True
        self.c['daily_summary']['time_utc']='12:00'
        self.assertEqual(len(self.check(100)),1)
        self.assertEqual(self.check(100,15),[])

    def test_error_six_hour_throttle_and_global_off(self):
        folder=Path('tests/_runtime')/uuid.uuid4().hex; folder.mkdir(parents=True)
        state=folder/'state.json'; out=folder/'outbox.json'
        try:
            with patch('custom_alerts.load_config',return_value=self.c),patch('custom_alerts.snapshot',side_effect=RuntimeError()):
                plan(state,out,self.now); self.assertTrue(out.exists())
                plan(state,out,self.now+pd.Timedelta(hours=5)); self.assertFalse(out.exists())
                plan(state,out,self.now+pd.Timedelta(hours=6)); self.assertTrue(out.exists())
            self.c['enabled']=False
            with patch('custom_alerts.load_config',return_value=self.c),patch('custom_alerts.snapshot') as fetch:
                plan(state,out,self.now); fetch.assert_not_called()
        finally:
            state.unlink(missing_ok=True); out.unlink(missing_ok=True); folder.rmdir()

    def test_summary_grace_can_span_midnight(self):
        self.c['daily_summary']['enabled']=True
        self.c['daily_summary']['time_utc']='23:50'
        self.now=pd.Timestamp('2026-12-19T00:07Z')
        self.assertEqual(len(self.check(100)),1)
        self.assertEqual(self.state['custom_alerts']['daily-summary']['day'],'2026-12-18')
        self.assertEqual(self.check(100,15),[])

    def test_volume_review_once_after_seven_days_and_budgeted(self):
        self.check(100)
        reserve(self.state,['observation'],10,self.now,'price')
        self.assertEqual(self.check(100,6*1440),[])
        messages=self.check(100,7*1440)
        self.assertEqual(len(messages),1)
        self.assertIn('Price 1',messages[0])
        self.assertEqual(self.check(100,7*1440+15),[])
        self.assertEqual(self.state['delivery']['reserved_count'],1)

    def test_daily_history_retains_zero_days_and_pre_monitor_counts(self):
        state={'delivery':{'day':'2026-12-17','reserved_count':3}}
        reserve(state,[],10,self.now)
        history=state['delivery']['history']
        self.assertEqual(history['2026-12-17']['categories']['pre_monitor'],3)
        self.assertEqual(history['2026-12-18']['total'],0)


if __name__=='__main__': unittest.main()
