# Nanhua Commodity Index Enhancement

A long-only futures strategy that tilts the weights of 20 index constituents using carry, risk-adjusted trend and negative skewness. From June 3, 2019 through December 31, 2024, the strategy returned **16.39% annualized** after fees, compared with **9.94%** for the replicated benchmark.

[Research report](CTA_Strategy_Report.pdf) · [Strategy notebook](CTA_Notebooks/Q3_Index_Enhancement.ipynb) · [Daily returns](CTA_Notebooks/outputs/Q3/daily_nav.csv)

![Growth of one unit of capital after fees. The enhanced portfolio ends at 2.265 and the replicated benchmark at 1.666.](CTA_Notebooks/outputs/Q3/figures/01_net_asset_value.png)

## Performance

| Net of fees · 1,357 trading days | Enhanced | Replicated benchmark |
| --- | ---: | ---: |
| Cumulative return | 126.47% | 66.61% |
| Annualized return | 16.39% | 9.94% |
| Annualized volatility | 18.67% | 16.48% |
| Sharpe ratio | **0.907** | **0.658** |
| Maximum drawdown | −23.61% | −22.21% |

The annualized return spread was **6.45 percentage points**, with **6.28% tracking error**, a **0.969 information ratio** and a **−6.84% maximum relative drawdown**. Sharpe uses a zero cash rate. The information ratio uses daily arithmetic active returns, while the annualized return spread compares compound growth rates.

![Rolling 252-day Sharpe ratios and risk-adjusted performance](CTA_Notebooks/outputs/Q3/figures/08_sharpe.png)

## Factor diagnostics

Each trading day, the model ranks the current constituents and averages the three scores. The table compares pre-open scores with subsequent 20-session open-to-open returns across 1,257 signal dates. IC uses Pearson correlation and Rank IC uses Spearman correlation.

| Signal | Mean IC | Mean Rank IC | Rank ICIR | Positive Rank IC |
| --- | ---: | ---: | ---: | ---: |
| Carry | 0.0419 | 0.0505 | 0.171 | 60.2% |
| Risk-adjusted trend | 0.0037 | 0.0083 | 0.028 | 51.5% |
| Negative skewness | 0.0839 | 0.0781 | 0.306 | 63.6% |
| **Equal-weight composite** | **0.0709** | **0.0729** | **0.259** | **62.2%** |

![Rolling 60-session mean Rank IC by signal](CTA_Notebooks/outputs/Q3/figures/06_rolling_ic.png)

**Stability matters.** Composite Rank IC fell from 0.216 in 2020 to −0.007 in 2024. Excluding 2020 from the daily return series reduced the annualized return spread to 2.55 percentage points. The signal windows overlap, so Rank ICIR is unannualized. Parameter comparisons share the same sample, with no independent holdout.

## Reproduce the backtest

Use Python 3.13 and install the dependencies with `python -m pip install -r requirements.txt`. Open the original notebooks in a Jupyter-compatible editor and run them in order, keeping [Data](Data/) alongside [CTA_Notebooks](CTA_Notebooks/).

1. [Continuous futures](CTA_Notebooks/Q1_Main_Contracts.ipynb) selects contracts by prior closing open interest and links the old and new contracts at the roll open.
2. [Index replication](CTA_Notebooks/Q2_Index_Replication.ipynb) measures tracking error against the reference index and constructs the after-fee benchmark.
3. [Portfolio enhancement](CTA_Notebooks/Q3_Index_Enhancement.ipynb) optimizes active weights with covariance and turnover penalties. Four staggered sleeves refresh every 20 sessions, five sessions apart. A 120-session trend filter reduces exposure to weak constituents.

Both portfolios restore target weights at the open and pay 5 basis points per traded side, including both legs of a roll. The simulation assumes fractional positions and fills at quoted opens, without slippage or market impact.

[Annual results](CTA_Notebooks/outputs/Q3/annual_metrics.csv) · [Factor statistics](CTA_Notebooks/outputs/Q3/factor_ic.csv) · [Stress tests](CTA_Notebooks/outputs/Q3/stress.csv) · [Contract weights](CTA_Notebooks/outputs/Q3/contract_weights.csv)
