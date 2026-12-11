import unittest
from gate_bench import score


class Criteria(unittest.TestCase):
    @staticmethod
    def row(n, d=100):
        return {"candidate": n, "old": d, "blood": 100}

    def test_margin_inclusive(self):
        self.assertTrue(score("count", [self.row(98)] * 15)[3])
        self.assertFalse(score("count", [self.row(99)] * 15)[3])

    def test_thirteen_not_twelve_wins(self):
        self.assertTrue(score("count", [self.row(80)] * 13 + [self.row(105)] * 2)[3])
        self.assertFalse(score("count", [self.row(80)] * 12 + [self.row(105)] * 3)[3])

    def test_improving_vs_blood_does_not_erase_guard_regression(self):
        self.assertFalse(score("list", [self.row(90, 86)] * 15)[3])
        self.assertTrue(score("low", [self.row(90, 86)] * 15)[3])

    def test_equal_time_is_not_a_win(self):
        self.assertFalse(score("high", [self.row(90)] * 12 + [self.row(100)] * 3)[3])


if __name__ == "__main__":
    unittest.main()
