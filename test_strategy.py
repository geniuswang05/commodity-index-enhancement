import unittest

import numpy as np

from demo import sample
from strategy import account, panels, run


class StrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.base = sample(days=166)
        cls.weights, cls.book, cls.ref = run(cls.raw, cls.base)

    def test_limits_and_warmup(self):
        w = self.weights
        self.assertTrue(w.ge(0).all().all() and w.le(0.25).all().all())
        np.testing.assert_allclose(w.sum(axis=1), 1)
        np.testing.assert_allclose(w.iloc[:60], self.base.iloc[:60])
        self.assertGreater(abs(w - self.base).max().max(), 0.001)
        np.testing.assert_allclose(self.book.fee_rate, self.book.turnover * 0.0005)

    def test_no_future_data(self):
        raw = self.raw.copy()
        t = self.base.index[140]
        raw.loc[
            (raw.date >= t) & (raw["product"] == self.weights.loc[t].idxmax()),
            ["ClosePrice", "Volume", "Openints"],
        ] *= 5
        w, book, _ = run(raw, self.base)
        np.testing.assert_allclose(w.loc[:t], self.weights.loc[:t])
        self.assertNotAlmostEqual(book.at[t, "ret"], self.book.at[t, "ret"])

    def test_roll_costs_and_no_price_jump(self):
        raw, base = sample(days=2)
        raw["OpenPrice"] = raw["ClosePrice"] = np.where(
            raw.contract.str.endswith("1912"), 100.0, 150.0
        )
        raw.loc[
            (raw.date == base.index[0]) & raw.contract.str.endswith("2006"), "Openints"
        ] = (10**6)
        p = panels(raw, base)
        self.assertTrue(p["roll"].iloc[1].all())
        book = account(p, base)
        self.assertAlmostEqual(book.ret.iloc[0], -0.0005)
        self.assertAlmostEqual(book.nav.iloc[1], 1 - 0.0005 - 0.0005 * (1 + 0.9995))

    def test_contract_never_rolls_back(self):
        raw, base = sample(days=3)
        raw.loc[
            (raw.date == base.index[0]) & raw.contract.str.endswith("2006"), "Openints"
        ] = (10**6)
        raw.loc[
            (raw.date == base.index[1]) & raw.contract.str.endswith("1912"), "Openints"
        ] = (10**7)
        self.assertTrue(
            panels(raw, base)["contract"].iloc[-1].str.endswith("2006").all()
        )

    def test_missing_history(self):
        with self.assertRaises(ValueError):
            run(self.raw[self.raw.date >= self.base.index[0]], self.base)


if __name__ == "__main__":
    unittest.main()
