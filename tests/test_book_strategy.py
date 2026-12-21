import unittest
import numpy as np
import pandas as pd
from book_strategy import settings,pin_flags,engulf_flags,cash_plan,features


class BookTests(unittest.TestCase):
    def test_pattern_geometry(self):
        d=pd.DataFrame(dict(open=[103,103,100,103],high=[104,104,105,104],low=[90,102,99,98],close=[104,102.5,104,99]))
        buy,sell=pin_flags(d,settings()); self.assertTrue(buy.iloc[0])
        bullish,bearish=engulf_flags(d); self.assertTrue(bullish.iloc[2]); self.assertFalse(bearish.iloc[3])

    def test_requested_cash_risk_and_target_include_assumed_costs(self):
        c=settings(); fee=c['fee_per_side']; slip=c['slippage_per_side']
        for side,stop in [(1,49000),(-1,51000)]:
            p=cash_plan(side,50000,stop,c,1)
            def pnl(raw):
                out=raw*(1-side*slip)
                return p['qty']*(side*(out-p['entry'])-fee*(p['entry']+out))
            self.assertAlmostEqual(pnl(stop),-.1,places=9)
            self.assertAlmostEqual(pnl(p['tp']),1,places=9)

    def test_daily_weekly_context_has_no_future_bar_leak(self):
        idx=pd.date_range('2024-01-01',periods=5000,freq='h',tz='UTC'); price=50000+np.arange(5000)+np.sin(np.arange(5000))
        d=pd.DataFrame(dict(open=price,high=price+10,low=price-10,close=price+1,volume=0),index=idx)
        for hours in (1,4):
            for pattern in ('pin','engulf'):
                full=features(d,hours,pattern,settings()); prefix=features(d.iloc[:4703],hours,pattern,settings())
                pd.testing.assert_frame_equal(full.loc[prefix.index],prefix)


if __name__=='__main__': unittest.main()
