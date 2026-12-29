"""Self-contained synthetic contract panel. No files or remote data required."""

import numpy as np
import pandas as pd
from strategy import metrics, run


def sample(seed=17, days=260):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2019-05-31", periods=days + 1)
    symbols = [f"F{i:02d}" for i in range(20)]
    base = pd.DataFrame(1 / 20, index=dates[1:], columns=symbols)
    market = rng.normal(0, 0.005, len(dates))
    bars = []
    for i, symbol in enumerate(symbols):
        spot = 100 * np.exp(np.cumsum(market + rng.normal(0, 0.012, len(dates))))
        slope = rng.normal(0, 0.009, len(dates)).cumsum() / 20
        for j, month in enumerate(["1912", "2006", "2012", "2106"]):
            close = spot * np.exp(j * slope)
            interest = 100 + 5000 * np.exp(
                -(((np.arange(len(dates)) - j * 95 - i) / 48) ** 2)
            )
            bars.append(
                pd.DataFrame(
                    dict(
                        date=dates,
                        product=symbol,
                        contract=symbol + month,
                        OpenPrice=close * np.exp(rng.normal(0, 0.006, len(dates))),
                        ClosePrice=close,
                        Volume=rng.integers(10, 5000, len(dates)),
                        Openints=interest.round(),
                    )
                )
            )
    return pd.concat(bars, ignore_index=True), base


if __name__ == "__main__":
    raw, base = sample()
    for window in ["Off", "120"]:
        weights, portfolio, benchmark = run(raw, base, window=window)
        print(f"Synthetic data | trend filter: {window}")
        print(metrics(portfolio, benchmark).round(5).to_string())
