# Market Risk Engine

**How much could our fund lose on a bad day, and can we trust that number?**

I lead the FICC & Macro team at a student-managed investment fund benchmarked to an 80/20 VTI/BND
portfolio. This project builds the risk engine a market risk desk would run on that
book. It forecasts 1-day Value-at-Risk (VaR) and Expected Shortfall (ES) every day from 2008 to 2026
with four models, backtests each one against what actually happened, breaks risk down by sector, and
stress-tests today's holdings against past crises.

Built in Python with daily data for 12 ETFs, June 2007 to December 2026 (4,919 trading days).

## Key findings

- **Only one of four VaR models passes the backtest, and only partly.** A 99% VaR should be breached on
  about 1% of days (46 of 4,649). Filtered historical simulation (GARCH) breached 50 times and never
  entered the Basel red zone. The normal-distribution model breached **102** times and historical
  simulation **72**, so both understate risk.
- **Passing the breach count is not the same as being right.** GARCH VaR jumped to 15% in 2008 and
  17.6% in March 2020, well above the worst actual day (−9.6% on Mar 16, 2020). Its breaches still
  cluster (Christoffersen test p = 0.002): it reacts fast to a shock but then overshoots.
- **Info Tech is 12% of the fund but 32% of its risk today.** Industrials are 14% of the money and 22%
  of the risk. Cash is 25% of the fund and carries none of it.
- **The 25% cash cushion barely helped in the two worst crashes.** Replayed on today's holdings, the GFC
  costs the fund **34.4%** vs 36.7% for the benchmark, and COVID costs **28.2%** vs 28.3%.
  Utilities (23% of the fund) fell 35% in COVID. The fund only clearly beat the benchmark in 2022
  (−11.0% vs −23.2%), when bonds fell too and energy rallied.
- **A crisis costs several times VaR.** Today's 10-day 99% VaR is **7.5%**. A GFC-style crisis
  would cost about 4.6 times that.
- **Beta-based "what-if" shocks understate crisis losses.** Using 3-year betas, a 20% drop in US stocks
  costs the fund 10.7%, about two-thirds of the benchmark's loss. In real crashes the fund lost about as
  much as the benchmark, because correlations rise when markets panic.

## Charts

![](outputs/risk/figures/1_crisis_var_vs_losses.png)
![](outputs/risk/figures/2_exceedances_by_method.png)
![](outputs/risk/figures/3_weight_vs_risk.png)
![](outputs/risk/figures/4_stress_tests.png)

## Portfolios

**Student Fund (sector level).** The fund's sector weights, with each sector represented by its SPDR
sector ETF, the fund's own ETF positions used directly, and cash represented by T-bills.

| Holding | Proxy | Weight |
|---|---|---|
| Cash & equivalents | BIL | 25.1% |
| Utilities (ETF position) | XLU | 22.7% |
| Industrials (stocks + ETF position) | XLI | 13.6% |
| Information Technology | XLK | 11.5% |
| Financials | XLF | 11.1% |
| Energy | XLE | 5.1% |
| Healthcare | XLV | 4.1% |
| Consumer Staples | XLP | 2.0% |
| International equity (ETF position) | VEU | 1.8% |
| Real Estate | VNQ | 1.6% |
| US total market (ETF position) | VTI | 1.4% |

**Benchmark.** 80% VTI / 20% BND, the fund's official benchmark.

Both are held at constant weights. Prices are adjusted closes (dividends included) from Yahoo Finance.

## Method

**1. VaR and ES models.** Every forecast for day *t* uses only data up to *t−1*, so the backtest has no
look-ahead.

| Model | How it works |
|---|---|
| Historical simulation | The last 250 days of actual portfolio returns (the Basel minimum window) |
| Parametric normal | Normal distribution with an EWMA covariance matrix (RiskMetrics, λ = 0.94) |
| Monte Carlo Student-t | 20,000 simulated fat-tailed (t, 5 d.f.) returns with the EWMA covariance |
| Filtered historical (FHS) | Past GARCH(1,1)-standardized shocks rescaled to today's GARCH volatility |

GARCH is fitted by quasi-maximum likelihood with variance targeting and re-estimated monthly on a
rolling 1,000-day window.

**2. Backtests** (mid-2008 to Dec 2026, the same 4,649 days for every model):

- **Kupiec test:** is the breach rate consistent with 1%?
- **Christoffersen test:** are breaches independent, or do they cluster?
- **Basel traffic light:** breaches in every rolling 250-day window (green 0–4, yellow 5–9, red 10+)
- **ES check:** average loss ÷ ES on days the 97.5% VaR is breached (about 1.0 means ES was the right size)

**3. Risk decomposition.** Euler (component) contributions, *cᵢ = wᵢ(Σw)ᵢ / σₚ*, which add up exactly
to portfolio volatility. They're computed with the full-sample covariance and with today's EWMA
covariance.

**4. Stress tests** on today's holdings:

- **Historical replays:** each ETF's actual return over a past crisis window (GFC, 2011 downgrade, Q4
  2018, COVID, 2022 rates, March 2023 bank crisis, April 2025 tariffs)
- **Hypothetical shocks:** shock one driver (e.g. XLF −30%) and move every other holding by its 3-year
  beta to that driver

## Results

### Backtest (99% 1-day VaR, Jun 2008 – Dec 2026)

| Model | Portfolio | Breaches (exp. 46) | Kupiec p | Christoffersen p | Days in red zone | ES ratio |
|---|---|---|---|---|---|---|
| Historical (1y) | Fund | 72 | 0.001 | 0.000 | 2.3% | 1.12 |
| Parametric normal | Fund | 102 | 0.000 | 0.032 | 6.4% | 1.21 |
| Monte Carlo Student-t | Fund | 82 | 0.000 | 0.004 | 5.0% | 1.04 |
| **Filtered historical** | **Fund** | **50** | **0.609** | 0.002 | **0.0%** | **1.03** |
| Historical (1y) | Benchmark | 76 | 0.000 | 0.002 | 3.5% | 1.12 |
| Parametric normal | Benchmark | 113 | 0.000 | 0.080 | 7.0% | 1.19 |
| Monte Carlo Student-t | Benchmark | 74 | 0.000 | 0.007 | 3.3% | 1.01 |
| **Filtered historical** | **Benchmark** | **52** | **0.425** | 0.003 | **0.0%** | **1.03** |

### Stress tests (today's holdings)

| Scenario | Fund | Benchmark |
|---|---|---|
| Global financial crisis (Sep 2008 – Mar 2009) | −34.4% | −36.7% |
| US downgrade (Jul – Aug 2011) | −11.9% | −13.8% |
| Q4 2018 selloff | −11.4% | −15.8% |
| COVID crash (Feb – Mar 2020) | −28.2% | −28.3% |
| 2022 rate shock (Jan – Oct 2022) | −11.0% | −23.2% |
| Regional bank crisis (Mar 2023) | −2.1% | −1.5% |
| Tariff shock (Apr 2025) | −8.5% | −10.1% |
| US equities −20% (hypothetical) | −10.7% | −16.2% |
| Tech selloff: XLK −30% (hypothetical) | −7.5% | −12.6% |
| Bank crisis: XLF −30% (hypothetical) | −13.8% | −17.3% |
| Oil collapse: XLE −35% (hypothetical) | −6.8% | −6.1% |
| Rate shock: bonds −6%, ~+100 bp (hypothetical) | −2.5% | −3.4% |

**Fund vs benchmark (2007–2026, annualized):** volatility 14.2% vs 16.0%, tracking error 4.9%,
correlation 0.95, fund beta to VTI 0.68.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 run_risk.py            # downloads prices on the first run, then uses the cache
python3 run_risk.py --refresh  # pull the latest prices
python3 run_risk.py --demo     # synthetic data, to test the code offline
```

Everything is saved to `outputs/risk/`: charts in `figures/`, CSV tables, and `summary.md` with every
number above. A full run takes about 10 seconds.

## Project structure

```
run_risk.py              main script
src/prices.py            portfolios, price download and returns
src/vol.py               EWMA covariance and GARCH(1,1)
src/var.py               the four VaR/ES models
src/backtest.py          Kupiec, Christoffersen, traffic light, ES check
src/decomposition.py     risk contributions, tracking error
src/scenarios.py         historical and hypothetical stress tests
src/plots_risk.py        charts
src/rates/               Treasury yield curve module (see below)
```

**Rates module.** `src/rates/` and `run_yield_curve.py` model the Treasury curve (Nelson-Siegel, PCA)
and stress-test bond portfolios under realistic curve shocks. See
[README_yield_curve.md](README_yield_curve.md).

## Limitations

- **Sector ETFs understate stock-specific risk.** The fund owns a few stocks per sector, which swing more
  than a diversified sector ETF, so true VaR is likely somewhat higher.
- **Weights are a snapshot.** Sector weights come from the fund's December 2026 sector report, and the
  ETF split comes from an earlier holdings snapshot. Both are held constant through history ("today's
  book, yesterday's markets").
- **10-day VaR uses √10 scaling,** which assumes independent daily returns and understates risk when
  volatility clusters.
- **Hypothetical shocks use linear betas.** As the historical replays show, betas rise in a crisis.

## Related

[Macro Regime Analysis (R)](https://github.com/ChrisAhle/Macro-Regime-Analysis): asset-class returns
across growth and inflation regimes, including how the same 80/20 benchmark performs in stagflation.
