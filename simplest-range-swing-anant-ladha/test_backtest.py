"""Hand-made 2-day example: day 1 sets range high 110; day 2 spikes to 111, red candle, breaks its low -> SHORT,
SL at the setup high 111, TP at 1:2. Checks the engine does exactly what RULES.md says."""
import unittest

import backtest as B

D = 86400
T0 = 20000 * D - B.IST          # IST midnight of day 20000


def bar(k, o, h, l, c, day=0):
    return (T0 + day * D + k * 900, o, h, l, c)


class T(unittest.TestCase):
    def test_short_at_range_high(self):
        bars = [bar(k, 100, 110 if k == 10 else 101, 90 if k == 20 else 99, 100) for k in range(96)]   # day 0: H110 L90
        d2 = [bar(0, 105, 106, 104, 105, 1), bar(1, 108, 111, 107, 110, 1),          # touch 110, high 111
              bar(2, 110, 110.5, 108, 108.5, 1),                                       # red signal candle, low 108
              bar(3, 108.6, 108.8, 107.5, 107.6, 1)]                                   # breaks 108 -> short @108
        d2 += [bar(k, 107, 107.2, 101, 101.5, 1) for k in range(4, 6)]                 # falls to TP 108-2*3=102
        d2 += [bar(k, 101, 101.5, 100.5, 101, 1) for k in range(6, 96)]
        bars += d2
        lv = B.levels_for_days(bars, 5)
        tr = B.run(bars, lv, 2.0, "break")
        self.assertEqual(len(tr), 1)
        t = tr[0]
        self.assertEqual((t["side"], t["level"], t["entry"], t["sl"], t["why"]), ("SHORT", "range", 108.0, 111.0, "TP"))
        self.assertAlmostEqual(t["tp"], 102.0)
        self.assertAlmostEqual(t["r_gross"], 2.0)
        self.assertLess(t["r_net"], 2.0)


if __name__ == "__main__":
    unittest.main()
