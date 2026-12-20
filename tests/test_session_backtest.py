import unittest
from types import SimpleNamespace
from session_backtest import stop_target


class SessionTests(unittest.TestCase):
    def test_stop_first_and_gap_fill_executable_sides(self):
        both=SimpleNamespace(open=100,high=111,low=89)
        self.assertEqual(stop_target(1,95,110,both,2),(95,'SL'))
        self.assertEqual(stop_target(-1,105,90,both,2),(105,'SL'))
        gap=SimpleNamespace(open=90,high=92,low=88)
        self.assertEqual(stop_target(1,95,110,gap,2),(89,'SL'))


if __name__=='__main__': unittest.main()
