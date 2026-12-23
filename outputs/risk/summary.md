# Key results
Data: 4,919 trading days, Jun 2007 to Dec 18, 2026.

## Backtest (99% VaR, 1-day)

| method | portfolio | exceedances | expected | rate | Kupiec p | Christoffersen p | % days red | ES ratio | avg VaR99 |
|---|---|---|---|---|---|---|---|---|---|
| Historical (1y) | Student Fund (sector level) | 72.0 | 46.5 | 1.55% | 0.001 | 0.000 | 2.32% | 1.123 | 2.15% |
| Parametric normal (EWMA) | Student Fund (sector level) | 102.0 | 46.5 | 2.19% | 0.000 | 0.032 | 6.39% | 1.209 | 1.69% |
| Monte Carlo Student-t (EWMA) | Student Fund (sector level) | 82.0 | 46.5 | 1.76% | 0.000 | 0.004 | 4.95% | 1.042 | 1.88% |
| Filtered historical (GARCH) | Student Fund (sector level) | 50.0 | 46.5 | 1.08% | 0.609 | 0.002 | 0.00% | 1.034 | 2.06% |
| Historical (1y) | Benchmark 80/20 VTI/BND | 76.0 | 46.5 | 1.63% | 0.000 | 0.002 | 3.48% | 1.119 | 2.56% |
| Parametric normal (EWMA) | Benchmark 80/20 VTI/BND | 113.0 | 46.5 | 2.43% | 0.000 | 0.080 | 7.00% | 1.192 | 1.97% |
| Monte Carlo Student-t (EWMA) | Benchmark 80/20 VTI/BND | 74.0 | 46.5 | 1.59% | 0.000 | 0.007 | 3.27% | 1.012 | 2.26% |
| Filtered historical (GARCH) | Benchmark 80/20 VTI/BND | 52.0 | 46.5 | 1.12% | 0.425 | 0.003 | 0.00% | 1.032 | 2.45% |

## Breaches by year (Student Fund)

| year | Historical (1y) | Parametric normal (EWMA) | Monte Carlo Student-t (EWMA) | Filtered historical (GARCH) |
|---|---|---|---|---|
| 2008 | 10 | 6 | 4 | 3 |
| 2009 | 0 | 2 | 1 | 0 |
| 2010 | 3 | 8 | 4 | 0 |
| 2011 | 5 | 7 | 6 | 5 |
| 2012 | 1 | 5 | 3 | 1 |
| 2013 | 2 | 3 | 3 | 1 |
| 2014 | 4 | 9 | 7 | 4 |
| 2015 | 4 | 5 | 5 | 4 |
| 2016 | 2 | 2 | 2 | 2 |
| 2017 | 2 | 3 | 3 | 1 |
| 2018 | 9 | 7 | 7 | 6 |
| 2019 | 1 | 5 | 2 | 2 |
| 2020 | 8 | 11 | 11 | 6 |
| 2021 | 2 | 7 | 6 | 5 |
| 2022 | 8 | 5 | 5 | 1 |
| 2023 | 0 | 4 | 3 | 0 |
| 2024 | 2 | 2 | 2 | 2 |
| 2025 | 4 | 4 | 3 | 3 |
| 2026 | 5 | 7 | 5 | 4 |

## Weight vs share of risk (Student Fund)

| holding | weight | risk share (full sample) | risk share (today) |
|---|---|---|---|
| Cash (BIL) | 25.1% | -0.1% | -0.1% |
| Utilities (XLU) | 22.7% | 24.2% | 19.4% |
| Industrials (XLI) | 13.6% | 19.1% | 21.8% |
| Info Tech (XLK) | 11.5% | 16.0% | 31.7% |
| Financials (XLF) | 11.1% | 20.3% | 12.7% |
| Energy (XLE) | 5.1% | 8.2% | 5.1% |
| Healthcare (XLV) | 4.1% | 3.9% | 2.8% |
| Cons. Staples (XLP) | 2.0% | 1.6% | 0.7% |
| Intl equity (VEU) | 1.8% | 2.4% | 2.6% |
| Real Estate (VNQ) | 1.6% | 2.7% | 1.0% |
| US total market (VTI) | 1.4% | 1.8% | 2.2% |

## Fund vs benchmark (full sample, annualized)

- fund vol: 14.2%
- benchmark vol: 16.0%
- tracking error: 4.9%
- correlation: 0.95
- fund beta to VTI: 0.68

## Stress tests (today's holdings)

Fund 10-day 99% VaR today (filtered historical, scaled by sqrt(10)): 7.5%

| scenario | type | Student Fund (sector level) | Benchmark 80/20 VTI/BND |
|---|---|---|---|
| Global financial crisis (Sep 2008 - Mar 2009) | historical | -34.4% | -36.7% |
| US downgrade (Jul - Aug 2011) | historical | -11.9% | -13.8% |
| Q4 2018 selloff (Sep - Dec 2018) | historical | -11.4% | -15.8% |
| COVID crash (Feb - Mar 2020) | historical | -28.2% | -28.3% |
| 2022 rate shock (Jan - Oct 2022) | historical | -11.0% | -23.2% |
| Regional bank crisis (Mar 2023) | historical | -2.1% | -1.5% |
| Tariff shock (Apr 2025) | historical | -8.5% | -10.1% |
| US equities -20% | hypothetical | -10.7% | -16.2% |
| Tech selloff: XLK -30% | hypothetical | -7.5% | -12.6% |
| Bank crisis: XLF -30% | hypothetical | -13.8% | -17.3% |
| Oil collapse: XLE -35% | hypothetical | -6.8% | -6.1% |
| Rate shock: bonds -6% (~+100bp) | hypothetical | -2.5% | -3.4% |
