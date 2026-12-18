import unittest
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research import catalog,features,simulate


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(Path('research_plan.json').read_text())
        idx=pd.date_range('2020-01-01',periods=1000,freq='h',tz='UTC')
        price=100+np.arange(1000)*.1+np.sin(np.arange(1000)/10)
        self.raw=pd.DataFrame(dict(open=price,high=price+1,low=price-1,close=price,volume=1),index=idx)

    def test_small_catalog_and_causal_indicators(self):
        self.assertEqual(len(catalog()),30)
        for c in catalog():
            a=features(self.raw,c,self.p)
            b=features(self.raw.iloc[:720],c,self.p)
            pd.testing.assert_frame_equal(a.loc[b.index],b)

    def test_sl_first_costs_and_next_open(self):
        idx=pd.date_range('2020-01-01',periods=4,freq='4h',tz='UTC')
        d=pd.DataFrame(dict(open=[100]*4,close=[100]*4,high=[101,120,101,101],low=[99,80,99,99],atr=[1]*4,side=[1,0,0,0]),index=idx)
        c=dict(hours=4,stop=2,family='donchian')
        st,tr=simulate(d,c,self.p,idx[1],idx[-1]+pd.Timedelta(hours=4))
        self.assertEqual(len(tr),1)
        self.assertEqual(tr[0]['entry'],str(idx[1]))
        self.assertEqual(tr[0]['reason'],'SL')
        self.assertAlmostEqual(tr[0]['r'],-1,places=8)
        self.assertAlmostEqual(tr[0]['equity_return_pct'],-1,places=8)

    def test_trailing_stop_effective_next_bar(self):
        idx=pd.date_range('2020-01-01',periods=4,freq='4h',tz='UTC')
        d=pd.DataFrame(dict(open=[100,100,110,110],close=[100,110,110,110],high=[101,111,111,111],low=[99,99,109,109],atr=[1]*4,side=[1,0,0,0]),index=idx)
        c=dict(hours=4,stop=2,family='ema')
        p={**self.p,'reward_risk':100}
        _,tr=simulate(d,c,p,idx[1],idx[-1]+pd.Timedelta(hours=4))
        self.assertNotEqual(tr[0]['exit'],str(idx[1]+pd.Timedelta(hours=4)))


if __name__=='__main__': unittest.main()
