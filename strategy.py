"""Benchmark-relative commodity futures research with staggered target updates."""

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def panels(raw, base):
    """Select the contract using the prior close. Use YYMM suffixes within one century."""
    dates = list(base.index)
    prior_date = raw.loc[raw.date < dates[0], "date"].max()
    if pd.isna(prior_date):
        raise ValueError(
            "Include the trading session preceding the first benchmark row."
        )
    history = {}
    quotes = {}
    for row in raw.itertuples(index=False):
        quotes[row.date, row.contract] = row
        history.setdefault((row.date, row.product), []).append(row)
    records = []
    for p in base.columns:
        old = None
        prev = prior_date
        for t in dates:
            pool = history.get((prev, p), [])
            if not pool:
                if old is not None or base.at[t, p] != 0:
                    raise ValueError(f"Missing prior quotes for {p} on {prev}")
                prev = t
                continue
            eligible = [r for r in pool if not old or r.contract >= old]
            main = min(
                eligible, key=lambda r: (-r.Openints, r.contract != old, r.contract)
            )
            c = main.contract
            farther = [
                r
                for r in eligible
                if r.contract > c
                and r.Volume > 0
                and (r.Openints > 0)
                and (r.ClosePrice > 0)
            ]
            carry = np.nan
            if farther and main.Volume > 0 and (main.ClosePrice > 0):
                far = min(farther, key=lambda r: (-r.Volume, r.contract))
                months = (
                    12 * (int(far.contract[-4:-2]) - int(c[-4:-2]))
                    + int(far.contract[-2:])
                    - int(c[-2:])
                )
                carry = np.log(main.ClosePrice / far.ClosePrice) * 12 / months
            prior = old or c
            q = quotes[t, c]
            op = quotes[t, prior].OpenPrice
            close = quotes[prev, prior].ClosePrice
            records.append(
                (
                    t,
                    p,
                    c,
                    carry,
                    main.Volume,
                    main.Openints,
                    op / close,
                    q.ClosePrice / q.OpenPrice,
                    c != prior,
                    q.Volume,
                    q.OpenPrice,
                    q.ClosePrice,
                    op,
                )
            )
            prev, old = (t, c)
    cols = "date product contract carry lag_volume lag_oi overnight intraday roll volume open close old_open".split()
    table = pd.DataFrame(records, columns=cols).set_index(["date", "product"])
    return {k: table[k].unstack().reindex_like(base) for k in table}


def features(p, b):
    """Rank pre-open signals. Carry is already lagged by contract selection."""
    r = (p["overnight"] * p["intraday"] - 1).shift(1)
    vol = r.rolling(60).std()
    logs = np.log1p(r)
    factors = {
        "carry": p["carry"].rolling(5, min_periods=3).median(),
        "trend": logs.rolling(60).sum() / vol,
        "skew": -r.rolling(60).skew(),
    }
    scores = {}
    for name, f in factors.items():
        rank = f.where(b > 0).rank(axis=1)
        scores[name] = (2 * (rank - 1).div(rank.count(axis=1) - 1, axis=0) - 1).fillna(
            0.0
        )
    return (scores, r)


def flex(b, z, r, period=20, assumed_ic=0.02, risk=3.0, penalty=0.0005, cap=3):
    """Optimize active risk, forecast and turnover against prior unfiltered targets."""
    weights = b.to_numpy().copy()
    for j in range(60, len(b)):
        base = b.iloc[j].to_numpy()
        if (j - 60) % period and np.array_equal(base, b.iloc[j - 1].values):
            weights[j] = weights[j - 1]
            continue
        active = base > 0
        ref = base[active]
        hist = r.iloc[j - 59 : j + 1, active]
        if hist.isna().any().any():
            continue
        sample = hist.cov().to_numpy() * period
        cov = 0.5 * sample + 0.5 * np.diag(np.diag(sample))
        rank = z.iloc[j].values[active]
        alpha = assumed_ic * np.sqrt(np.diag(cov)) * rank / max(rank.std(), 1e-08)
        lam = risk.iloc[j] if isinstance(risk, pd.Series) else risk
        prev = weights[j - 1, active]

        def loss(x):
            diff = x - ref
            return 10000.0 * (
                lam / 2 * diff @ cov @ diff
                - alpha @ diff
                + penalty * np.sqrt((x - prev) ** 2 + 1e-10).sum()
            )

        def grad(x):
            return 10000.0 * (
                lam * cov @ (x - ref)
                - alpha
                + penalty * (x - prev) / np.sqrt((x - prev) ** 2 + 1e-10)
            )

        sol = minimize(
            loss,
            ref,
            jac=grad,
            bounds=[(0, min(0.25, cap * v)) for v in ref],
            constraints={
                "type": "eq",
                "fun": lambda x: x.sum() - 1,
                "jac": lambda x: np.ones_like(x),
            },
            method="SLSQP",
            options={"ftol": 1e-08, "maxiter": 300},
        )
        if not sol.success:
            raise ValueError(sol.message)
        weights[j, active] = sol.x / max(1.0, sol.x.sum()) * (1 - 1e-14)
    return pd.DataFrame(weights, index=b.index, columns=b.columns)


def filter_weights(b, w, mask, lag):
    """Scale weak trends at each refresh and redistribute any excess above 25%."""
    arr = w.to_numpy().copy()
    x = b.to_numpy()
    for j in range(60 + lag, len(b)):
        if (j - 60 - lag) % 20 and np.array_equal(x[j], x[j - 1]):
            arr[j] = arr[j - 1]
            continue
        row = arr[j] * mask[j]
        row = row / row.sum()
        for _ in range(len(row)):
            if row.max() <= 0.25:
                break
            row = row.clip(max=0.25)
            free = x[j] * (row < 0.25)
            row += (1 - row.sum()) * free / free.sum()
        arr[j] = row
    return pd.DataFrame(arr, index=b.index, columns=b.columns)


def sleeves(b, r, config, lags, filters, assumed_ic=0.02):
    """Average staggered portfolios separately for each trend overlay."""
    z, lam = config
    result = {k: [] for k in filters}
    for lag in lags:
        risk = lam.iloc[lag:] if isinstance(lam, pd.Series) else lam
        w = flex(
            b.iloc[lag:], z.iloc[lag:], r.iloc[lag:], risk=risk, assumed_ic=assumed_ic
        )
        w = pd.concat([b.iloc[:lag], w])
        for name, mask in filters.items():
            result[name].append(filter_weights(b, w, mask, lag))
    return {k: sum(v) / len(v) for k, v in result.items()}


def filters(r):
    """Form lagged trend masks for sensitivity comparisons."""
    logret = np.log1p(r)
    masks = {
        str(n): 1 - 0.5 * logret.rolling(n).sum().lt(0).to_numpy()
        for n in (100, 120, 140)
    }
    masks["Off"] = np.ones(r.shape)
    return masks


def account(p, target, fee=0.0005, delay_zero=False):
    """Mark old positions overnight, trade at the open, then mark new positions."""
    on = p["overnight"].reindex_like(target).fillna(1).to_numpy()
    day = p["intraday"].reindex_like(target).fillna(1).to_numpy()
    roll = p["roll"].reindex_like(target).eq(True).to_numpy()
    zero = p["volume"].reindex_like(target).eq(0).to_numpy()
    pos = np.zeros(target.shape[1])
    nav = 1.0
    records = []
    for j, w in enumerate(target.to_numpy()):
        drift = pos * on[j]
        opening = nav + (drift - pos).sum()
        new = opening * w
        if delay_zero:
            assert not np.any(zero[j] & roll[j] & (pos > 0))
            new = np.where(zero[j], drift, new)
        trade = np.where(roll[j], drift + new, abs(new - drift))
        cost = fee * trade.sum()
        pos = new * day[j]
        end = opening + (pos - new).sum() - cost
        records.append(
            (end / nav - 1, end, opening, trade.sum() / opening, cost / opening)
        )
        nav = end
    return pd.DataFrame(
        records,
        index=target.index,
        columns=["ret", "nav", "opening", "turnover", "fee_rate"],
    )


def metrics(s, bench):
    """Compare net daily returns using 252 trading days per year."""
    a = s.ret - bench.ret

    def ann(v):
        return (1 + v).prod() ** (252 / len(v)) - 1

    ratio = np.r_[1.0, ((1 + s.ret) / (1 + bench.ret)).cumprod()]
    return pd.Series(
        dict(
            days=len(s),
            strategy=ann(s.ret),
            benchmark=ann(bench.ret),
            excess=ann(s.ret) - ann(bench.ret),
            TE=a.std() * np.sqrt(252),
            IR=a.mean() * np.sqrt(252) / a.std() if a.std() > 1e-12 else np.nan,
            active_MDD=(ratio / np.maximum.accumulate(ratio) - 1).min(),
            turnover=s.turnover.mean() * 252,
            fees=s.fee_rate.mean() * 252,
        )
    )


def run(raw, base, window="120", phase=0, fee=0.0005, assumed_ic=0.02, omit=()):
    """Return targets, enhanced account and reference account for one configuration."""
    if (
        not 0 <= phase < 5
        or not base.index.is_monotonic_increasing
        or not base.index.is_unique
    ):
        raise ValueError("Use a phase from 0 to 4 and strictly increasing dates.")
    if (
        not np.isfinite(base.values).all()
        or not np.allclose(base.sum(axis=1), 1, rtol=0, atol=1e-12)
        or not base.ge(0).all().all()
        or base.max().max() > 0.25
    ):
        raise ValueError(
            "Supply fully invested benchmark rows with weights in [0, 0.25]."
        )
    if raw.duplicated(["date", "contract"]).any():
        raise ValueError("Contract names must be unique within each date.")
    p = panels(raw, base)
    active = base.gt(0) | base.shift(fill_value=0).gt(0)
    for key in ["open", "old_open", "close", "overnight", "intraday"]:
        a = p[key].where(active, 1.0)
        if not np.isfinite(a.values).all() or a.le(0).any().any():
            raise ValueError(f"Invalid held or incoming quote: {key}")
    scores, r = features(p, base)
    if not set(omit) < set(scores):
        raise ValueError("Omit a proper subset of carry, trend and skew.")
    keep = [v for k, v in scores.items() if k not in omit]
    z = sum(keep) / len(keep)
    masks = {window: filters(r)[window]}
    weights = sleeves(base, r, (z, 3.0), range(phase, 20, 5), masks, assumed_ic)[window]
    return weights, account(p, weights, fee), account(p, base, fee)
