# Commodity Index Enhancement

How much should a commodity portfolio deviate from its benchmark when a signal looks strong but trading is expensive? This Python project implements a long-only futures strategy that trades off forecast returns, tracking risk and turnover. It compares the resulting portfolio with a daily rebalanced benchmark under the same execution rules.

The public version contains the strategy engine and a deterministic synthetic market. The original market data and historical research outputs are excluded. The demo tests mechanics and makes no claim about investment performance.

## Run locally

Tested with Python 3.13. From the repository root, run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
python -m unittest -v
```

[demo.py](demo.py) generates 20 fictional commodities with four maturities each. It runs the same prices through two portfolios, one with a 120-session trend overlay and one without. No downloads are needed after installing dependencies.

## From contracts to target weights

1. **Select contracts before the open.** Use prior closing open interest, retain the incumbent on ties and never roll backward. Mark overnight returns on the old contract and intraday returns on the new one.
2. **Rank the current constituents.** Carry uses the five-day median annualized log spread between the main contract and a liquid deferred maturity. Trend divides 60-day cumulative log returns by daily volatility. Negative skewness uses the same 60 sessions of simple returns. Map each cross-sectional rank to [−1, 1], assign missing observations zero and average the three scores.
3. **Size active positions.** Estimate 60-day covariance, halve off-diagonal entries and scale to 20 sessions. Multiply the standardized composite by each commodity's forecast volatility and an assumed signal strength of 0.02.
4. **Stagger updates.** Four sleeves refresh every 20 sessions with five-session offsets after a 60-session warm-up. A benchmark change also refreshes active sleeves. The optional overlay halves weights with negative trailing returns, normalizes and redistributes excess above 25%.
5. **Trade at the open.** Restore the average target daily. Charge 5 basis points per unit of traded notional, including both legs of a roll. Mark the final position at the close.

### Why the same ranks can lead to different portfolios

Let $b$ be benchmark weights, $u$ the sleeve's previous unfiltered target and $a=w-b$ the active allocation. The optimizer maximizes

$$
\\alpha^\\top a - \\frac{3}{2}a^\\top\\Sigma a - 0.0005\\sum_i\\sqrt{(w_i-u_i)^2+10^{-10}}.
$$

Weights sum to one and satisfy $0 \\le w_i \\le \\min(0.25,3b_i)$ during optimization. The three-times-benchmark limit applies before the overlay. The final portfolio retains the 25% cap. The turnover penalty is a decision aid. Actual fees use drifted holdings and contract-level roll trades.

## Research experiments

```python
from demo import sample
from strategy import run, metrics

raw, benchmark = sample()
for omitted in [(), ("carry",), ("trend",), ("skew",)]:
    weights, portfolio, reference = run(raw, benchmark, omit=omitted)
    print(omitted, metrics(portfolio, reference).round(4).to_dict())
```

Vary `phase` from 0 to 4 to test start-date sensitivity. Set `window` to `"Off"`, `"100"`, `"120"` or `"140"`. Changing `fee` changes execution costs for both accounts while holding the optimization penalty fixed.

| Output | Interpretation |
| --- | --- |
| strategy, benchmark, excess | Two compound annual returns and their difference |
| TE, IR | Annualized volatility of daily return differences and annualized arithmetic active return divided by TE |
| active_MDD | Worst drawdown in the strategy-to-benchmark wealth ratio |
| turnover, fees | Annualized two-sided traded notional and cost relative to pre-trade equity |

## Using other data

[run](strategy.py) accepts a long table with columns `date`, `product`, `contract`, `OpenPrice`, `ClosePrice`, `Volume`, and `Openints`. Supply positive prices, unique contract names with a stable product prefix and sortable YYMM suffix, and a complete session calendar including one preceding session. Keep outgoing quotes on rollover dates. The benchmark is a floating-point DataFrame indexed by trading date with product columns and point-in-time weights. Use zero outside membership.

The simulation permits fractional positions and assumes fills at quoted opens. It excludes collateral interest, margin calls, slippage, impact and execution queues. Synthetic prices have no calibrated predictive relationship with the factors. A proper empirical study would require licensed history and independent out-of-sample evaluation.

[Tests](test_strategy.py) cover contract direction, cost on both roll legs, pre-open timing, missing history, warm-up and portfolio constraints.
