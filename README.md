# Nanhua Commodity Index Enhancement

I use a long-only futures portfolio to tilt the weights of 20 index constituents using carry, risk-adjusted trend and negative skewness. From June 3, 2019 through December 31, 2024, the strategy returned **16.39% annualized** after fees, compared with **9.94%** for the replicated benchmark.

[Portfolio research](notebooks/portfolio_enhancement.ipynb) · [Benchmark replication](notebooks/benchmark_replication.ipynb) · [Daily returns](results/portfolio/daily_nav.csv)

![Growth of one unit of capital after fees. The enhanced portfolio ends at 2.265 and the replicated benchmark at 1.666.](results/portfolio/figures/net_asset_value.svg)

## Performance

| Net of fees · 1,357 trading days | Enhanced | Replicated benchmark |
| --- | ---: | ---: |
| Cumulative return | 126.47% | 66.61% |
| Annualized return | 16.39% | 9.94% |
| Annualized volatility | 18.67% | 16.48% |
| Sharpe ratio | **0.907** | **0.658** |
| Maximum drawdown | −23.61% | −22.21% |

The annualized return spread was **6.45 percentage points**, with **6.28% tracking error**, a **0.969 information ratio** and a **−6.84% maximum relative drawdown**. Sharpe uses a zero cash rate. The information ratio uses daily arithmetic active returns, while the annualized return spread compares compound growth rates.

![Rolling 252-day Sharpe ratios and risk-adjusted performance](results/portfolio/figures/08_sharpe.png)

## Factor diagnostics

Each trading day, the model ranks the current constituents and averages the three scores. The table compares pre-open scores with subsequent 20-session open-to-open returns across 1,257 signal dates. IC uses Pearson correlation and Rank IC uses Spearman correlation.

| Signal | Mean IC | Mean Rank IC | Rank ICIR | Positive Rank IC |
| --- | ---: | ---: | ---: | ---: |
| Carry | 0.0419 | 0.0505 | 0.171 | 60.2% |
| Risk-adjusted trend | 0.0037 | 0.0083 | 0.028 | 51.5% |
| Negative skewness | 0.0839 | 0.0781 | 0.306 | 63.6% |
| **Equal-weight composite** | **0.0709** | **0.0729** | **0.259** | **62.2%** |

![Rolling 60-session mean Rank IC by signal](results/portfolio/figures/06_rolling_ic.png)

**Stability matters.** Composite Rank IC fell from 0.216 in 2020 to −0.007 in 2024. Excluding 2020 from the daily return series reduced the annualized return spread to 2.55 percentage points. The signal windows overlap, so Rank ICIR is unannualized. Parameter comparisons share the same sample, with no independent holdout.

## Portfolio construction

I select the main contract using prior closing open interest and combine three cross-sectional ranks with equal weights. The optimizer trades off expected active returns against covariance risk and turnover. Each constituent has a 25% cap.

Four sleeves each refresh every 20 sessions, staggered five sessions apart. A 120-session trend filter halves allocations to weak constituents before normalization. Across five rebalance offsets, the filter adds just 9 basis points of average annualized return and reduces average information ratio from 1.005 to 0.905.

Both portfolios restore target weights at the open and pay 5 basis points per traded side, including both legs of a roll. The simulation assumes fractional positions and fills at quoted opens, without slippage or market impact.

## Explore the research

| Notebook | Research question | Supporting results |
| --- | --- | --- |
| [Portfolio enhancement](notebooks/portfolio_enhancement.ipynb) | Which signals improve performance after constraints and costs? | [Factor ablations](results/portfolio/ablation_mean.csv) · [Stress tests](results/portfolio/stress.csv) |
| [Benchmark replication](notebooks/benchmark_replication.ipynb) | How much tracking error can alternative roll schedules explain? | [Tracking chart](results/benchmark/tracking.png) · [Roll comparison](results/benchmark/diagnostics/roll_te.csv) |

## Reproduce the backtest

Use Python 3.13 and install dependencies with `python -m pip install -r requirements.txt`. Open either notebook in a Jupyter-compatible editor and run all cells. Each reads the included [market data](Data/) independently and generates tables and charts under [results](results/). Use the repository root or the notebooks folder as the working directory. The README wealth chart is a static rendering of the daily returns file.

[Annual results](results/portfolio/annual_metrics.csv) · [Factor statistics](results/portfolio/factor_ic.csv) · [Stress tests](results/portfolio/stress.csv) · [Contract weights](results/portfolio/contract_weights.csv)
