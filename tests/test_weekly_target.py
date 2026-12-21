import unittest
from weekly_target_audit import hurdle


class WeeklyTargetTests(unittest.TestCase):
    def test_target_hurdle_uses_compounding_and_losses(self):
        h=hurdle(); n=h['perfect_wins_needed']; w=h['wins_needed_out_of_70']
        self.assertGreaterEqual(1.01**n,1.5); self.assertLess(1.01**(n-1),1.5)
        self.assertGreaterEqual(1.01**w*.995**(70-w),1.5)
        self.assertLess(1.01**(w-1)*.995**(71-w),1.5)


if __name__=='__main__': unittest.main()
