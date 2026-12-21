import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from reversal_research import candidates,features,simulate,PLAN


class ReversalStudyTests(unittest.TestCase):
    def test_all_six_features_are_causal(self):
        idx=pd.date_range('2026-10-01',periods=1000,freq='5min',tz='UTC')
        price=100+np.sin(np.arange(1000)/15)+np.arange(1000)*.01
        raw=pd.DataFrame(dict(open=price-.1,high=price+1,low=price-1,close=price,volume=0),index=idx)
        self.assertEqual(len(candidates()),6)
        for c in candidates():
            full=features(raw,c); prefix=features(raw.iloc[:899],c)
            pd.testing.assert_frame_equal(full.iloc[:899],prefix)

    def test_daily_cap_is_enforced_without_changing_trade_filters(self):
        idx=pd.date_range('2026-10-01',periods=600,freq='5min',tz='UTC')
        d=pd.DataFrame(dict(open=100.,high=101.,low=99.,close=100.,atr=10.,direction=1),index=idx)
        with patch.dict(PLAN,{'daily_message_cap':1}):
            result,_=simulate(d,idx[1],idx[-1]+pd.Timedelta(minutes=5))
        self.assertEqual(result['alerts'],3)
        with patch.dict(PLAN,{'daily_message_cap':0}):
            result,_=simulate(d,idx[1],idx[-1]+pd.Timedelta(minutes=5))
        self.assertEqual(result['alerts'],0)
        self.assertEqual(result['trades'],0)


if __name__=='__main__': unittest.main()
