# Rates Module: Treasury Yield Curve Analysis

*Part of the [Market Risk Engine](README.md).*

**What does a parallel-shift stress test miss?**

Most bond stress tests, including the ±100 bp rate shock my student-managed fund uses, assume every
maturity moves by the same amount. Real curves rarely do. This module models how the U.S. Treasury
curve actually moves, then stress-tests simple Treasury portfolios under realistic curve shocks and
compares the results with a parallel shift.

Built in Python with daily FRED data for 11 maturities (1M–30Y), March 2006 to December 2026
(5,204 trading days).

## Key findings

- **Three shapes drive the curve.** Level, slope and curvature explain **92.0%** of daily moves in
  Treasury yields. Level alone explains **66.0%**.
- **Nelson-Siegel fits the curve closely,** with an average error of **10.5 bp**. Its level and slope
  factors track the 30Y yield and the 10Y–3M spread almost perfectly (correlations of 0.99 and 1.00).
- **A "level" move isn't parallel.** In real data, when rates rise across the curve, the 5–7Y belly
  moves about 185 bp while the 1M moves only 42 bp. So two portfolios with the same duration (6.9)
  get hit differently: under a 2σ level shock, the 7–10Y bullet loses **11.5%** and the barbell
  **9.2%**. A ±100 bp parallel test shows them losing nearly the same (6.6% vs 6.3%).
- **Curvature separates them too.** In a 2σ "belly up" move, the barbell gains 3.0% and the bullet
  1.4%. A parallel shift can't show this at all.
- **Parallel shocks misjudge real episodes, most of all at the short end.** Replaying the 2022 hiking
  cycle on today's curve, a parallel shift matched to the 10Y's +269 bp move understated the 1–3Y
  portfolio's loss by **1.84 pts** (−6.71% actual vs −4.88%). The front end rose much more than the
  10Y as the curve inverted by 107 bp. In the 2023 bear steepener the error went the other way: the
  parallel shift overstated the short portfolio's loss by 1.26 pts.

## Charts

| | |
|---|---|
| ![](outputs/figures/1_curve_snapshots.png) | ![](outputs/figures/3_pca_loadings.png) |

![](outputs/figures/2_nelson_siegel_factors.png)
![](outputs/figures/4_stress_pnl.png)
![](outputs/figures/5_parallel_vs_actual.png)

## Method

**1. Data.** Daily constant-maturity Treasury yields for 11 maturities (1M–30Y) from FRED, starting
March 2006, the first month with a full curve after the 30Y was reissued.

**2. Nelson-Siegel.** Each day's curve is fitted with three factors (level, slope, curvature). Following
Diebold & Li (2006), λ is fixed at 0.0609 per month, which turns each day's fit into a simple linear
regression.

**3. PCA.** Principal component analysis on daily yield changes (in bp) finds the shapes the curve moves
in most often, without assuming them in advance. The first three components line up with the
Nelson-Siegel factors (correlations of 0.83, 0.78 and 0.83 on daily changes).

**4. Stress tests.** Four Treasury portfolios are priced at par off the latest curve and fully repriced
(including convexity) under each scenario:

| Portfolio | Proxy for | Effective duration |
|---|---|---|
| Short 1–3Y | SHY | 1.9 |
| Intermediate 7–10Y | IEF | 6.9 |
| Long 20–30Y | TLT | 13.7 |
| Barbell (58% short / 42% long) | — | 6.9, matched to the intermediate |

Scenarios:
- **Parallel ±100 bp:** the standard rate shock
- **PCA shocks:** a 2-standard-deviation, one-year move in level, slope and curvature
- **Historical replays:** the actual curve change during the 2008 crisis, the COVID crash, the 2022
  hiking cycle and the 2023 bear steepener, applied to today's curve and compared with a parallel shift
  equal to the 10Y's move

## Results

### Stress P&L (% of value)

| Scenario | Short 1–3Y | 7–10Y bullet | Long 20–30Y | Barbell |
|---|---|---|---|---|
| Parallel +100 bp | −1.85 | −6.60 | −12.43 | −6.34 |
| Parallel −100 bp | +1.90 | +7.18 | +15.14 | +7.51 |
| Level up (PC1 +2σ) | −2.61 | −11.46 | −18.03 | −9.15 |
| Level down (PC1 −2σ) | +2.72 | +13.29 | +24.33 | +11.88 |
| Steepener (PC2 +2σ) | +0.39 | −2.03 | −5.44 | −2.08 |
| Flattener (PC2 −2σ) | −0.38 | +2.09 | +5.91 | +2.28 |
| Belly up (PC3 +2σ) | −1.03 | +1.37 | +8.56 | +3.03 |
| Belly down (PC3 −2σ) | +1.04 | −1.35 | −7.62 | −2.63 |

### Historical replays: actual curve move vs parallel shift (miss in pts)

| Episode | 10Y move | 2s10s change | Short 1–3Y | 7–10Y | Long 20–30Y | Barbell |
|---|---|---|---|---|---|---|
| 2008 crisis (Sep–Dec 2008) | −149 bp | −2 bp | +0.01 | −0.14 | −0.20 | −0.08 |
| COVID crash (Feb–Mar 2020) | −102 bp | +2 bp | +0.04 | −0.28 | −0.24 | −0.08 |
| 2022 hiking cycle | +269 bp | −107 bp | **−1.84** | −0.39 | **+1.47** | −0.43 |
| 2023 bear steepener | +101 bp | +75 bp | **+1.26** | +0.27 | −0.84 | +0.37 |

Parallel shifts work fine when the curve moves roughly in parallel (2008, 2020) and break down when it
twists (2022, 2023).

## Run it

From the project folder:

```bash
python3 run_yield_curve.py            # downloads data from FRED on the first run, then uses the cache
python3 run_yield_curve.py --refresh  # pull the latest data
```

If the FRED download times out (some networks block scripts), open
[this link](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS1MO,DGS3MO,DGS6MO,DGS1,DGS2,DGS3,DGS5,DGS7,DGS10,DGS20,DGS30)
in a browser and save the file as `data/treasury_yields.csv`.

Results are saved to `outputs/`: charts in `figures/`, CSV tables, and `summary.md` with every number above.

## Module structure

```
run_yield_curve.py           main script
src/rates/data.py            FRED download and cleaning
src/rates/nelson_siegel.py   curve fitting
src/rates/pca.py             principal components of daily changes
src/rates/stress.py          bond pricing, portfolios and scenarios
src/rates/plots.py           charts
```

## Limitations

- Portfolios are made of plain Treasury bullets, not real ETF holdings. They have similar durations but
  no credit or roll-down effects.
- Shocks are instantaneous, so they ignore carry over the horizon.
- PCA shocks are scaled from daily volatility (√252), which assumes daily changes are independent.
- Constant-maturity yields are interpolated by the Treasury and are close to, but not the same as, the
  yields on traded bonds.
