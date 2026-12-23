"""Daily ETF prices and portfolio returns for the benchmark.

Two portfolios, both held at constant weights (rebalanced daily):

* BENCHMARK: the fund's 80/20 VTI/BND benchmark.
* FUND: the fund itself at the sector level. Each sector's stocks are
  represented by that sector's ETF, the fund's own ETFs are used directly, and
  cash is represented by T-bills (BIL). Because a sector ETF is far more
  diversified than the handful of stocks the fund owns in that sector, this
  understates stock-specific risk.

BIL started trading on 2007-05-30, the latest start of any ticker used, so
the common history begins in June 2007 (still before the 2008 crisis).

Real data comes from Yahoo Finance via `yfinance` (adjusted close, so
dividends are included). `synthetic_prices` is only for testing the code
offline with --demo.
"""
from pathlib import Path

import numpy as np
import pandas as pd

BENCHMARK = {"VTI": 0.80, "BND": 0.20}

# Fund weights by sector (% of the fund), from the fund's sector report.
SECTOR_WEIGHTS = {
    "Financials": 11.11,
    "Information Technology": 11.54,
    "Industrials": 8.52,
    "Energy": 5.08,
    "Consumer Staples": 1.97,
    "Real Estate": 1.60,
    "Healthcare": 4.11,
    "ETFs": 31.00,
    "Cash & Cash Equivalents": 25.09,
}
SECTOR_PROXY = {
    "Financials": "XLF",
    "Information Technology": "XLK",
    "Industrials": "XLI",
    "Energy": "XLE",
    "Consumer Staples": "XLP",
    "Real Estate": "VNQ",  # XLRE only starts in 2015; VNQ goes back to 2004
    "Healthcare": "XLV",
    "Cash & Cash Equivalents": "BIL",
}
# How the ETF bucket splits across the ETFs the fund holds (% of the bucket).
ETF_SPLIT = {"XLU": 73.29, "XLI": 16.48, "VEU": 5.79, "VTI": 4.44}


def fund_weights() -> dict:
    """Ticker -> weight (sums to 1). XLI appears twice (Industrials sector
    stocks and the XLI ETF the fund holds), so the two are added together."""
    w = {}
    for sector, pct in SECTOR_WEIGHTS.items():
        if sector == "ETFs":
            total = sum(ETF_SPLIT.values())
            for tkr, share in ETF_SPLIT.items():
                w[tkr] = w.get(tkr, 0) + pct * share / total
        else:
            tkr = SECTOR_PROXY[sector]
            w[tkr] = w.get(tkr, 0) + pct
    total = sum(w.values())
    return {k: v / total for k, v in sorted(w.items(), key=lambda kv: -kv[1])}


FUND = fund_weights()
NAMES = {
    "BIL": "Cash (BIL)", "XLU": "Utilities (XLU)", "XLI": "Industrials (XLI)",
    "XLK": "Info Tech (XLK)", "XLF": "Financials (XLF)", "XLE": "Energy (XLE)",
    "XLV": "Healthcare (XLV)", "XLP": "Cons. Staples (XLP)", "VEU": "Intl equity (VEU)",
    "VNQ": "Real Estate (VNQ)", "VTI": "US total market (VTI)", "BND": "US bonds (BND)",
}
ALL_TICKERS = sorted(set(FUND) | set(BENCHMARK))
DEFAULT_START = "2007-06-01"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE = DATA_DIR / "etf_prices.csv"


def download_prices(tickers, start=DEFAULT_START, retries=3) -> pd.DataFrame:
    """Download adjusted closes one ticker at a time, retrying failures.

    Downloading tickers in parallel can make yfinance's local cache fail with
    "database is locked", which silently drops a ticker. One at a time is
    slower (~15 seconds) but reliable. Nothing is cached unless every ticker
    downloaded.
    """
    import time

    import yfinance as yf  # only needed for real data

    print(f"Downloading {', '.join(tickers)} from Yahoo Finance...")
    cols = {}
    for tkr in tickers:
        for attempt in range(retries):
            df = yf.download(tkr, start=start, auto_adjust=True, progress=False, threads=False)
            if df is not None and not df.empty:
                close = df["Close"]
                if isinstance(close, pd.DataFrame):  # newer yfinance: one column per ticker
                    close = close.iloc[:, 0]
                cols[tkr] = close.dropna()
                break
            time.sleep(2 * (attempt + 1))
    missing = [t for t in tickers if t not in cols]
    if missing:
        raise RuntimeError(f"Could not download {missing} from Yahoo Finance. "
                           "Wait a minute, then run: python3 run_risk.py --refresh")
    px = pd.DataFrame(cols)[list(tickers)].dropna()
    if px.empty:
        raise RuntimeError("Downloaded prices have no dates in common. Run with --refresh.")
    DATA_DIR.mkdir(exist_ok=True)
    px.to_csv(CACHE)
    return px


def load_prices(tickers=tuple(ALL_TICKERS), start=DEFAULT_START, refresh=False) -> pd.DataFrame:
    """Adjusted closes, one column per ticker. Uses the cache unless refresh=True
    or the cache is empty or missing a ticker."""
    px = None
    if not refresh and CACHE.exists():
        px = pd.read_csv(CACHE, index_col=0, parse_dates=True)
        if px.empty or any(t not in px.columns for t in tickers):
            px = None
    if px is None:
        px = download_prices(tickers, start)
    return px[list(tickers)].loc[start:].dropna()


def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return np.log(prices).diff().dropna()


def portfolio_returns(asset_returns: pd.DataFrame, weights: dict = BENCHMARK) -> pd.Series:
    """Daily portfolio return with constant weights.

    Uses simple returns to combine the legs (that is what a portfolio earns),
    then converts back to log returns.
    """
    w = pd.Series(weights)[asset_returns.columns]
    simple = np.expm1(asset_returns) @ w
    return np.log1p(simple).rename("portfolio")


def synthetic_prices(tickers=tuple(ALL_TICKERS), start=DEFAULT_START, end="2026-12-17",
                     seed=11) -> pd.DataFrame:
    """Fake prices with volatility clustering, fat tails and two crisis
    periods, so the VaR models and backtests have something to do.

    One GARCH "market" factor drives every asset through a beta, plus fat-
    tailed asset-specific noise. Never use these numbers in the README or on a
    resume.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, end)
    n = len(dates)
    # (beta to market, daily idiosyncratic vol, daily drift)
    spec = {"BIL": (0.0, 0.0002, 0.00005), "BND": (-0.08, 0.003, 0.00012),
            "XLU": (0.6, 0.009, 0.0003), "XLP": (0.6, 0.006, 0.0003),
            "XLV": (0.8, 0.006, 0.0004), "VNQ": (1.2, 0.010, 0.0003),
            "XLE": (1.1, 0.013, 0.0002), "XLF": (1.3, 0.010, 0.0002),
            "XLK": (1.15, 0.007, 0.0006), "XLI": (1.1, 0.005, 0.0004),
            "VEU": (1.0, 0.006, 0.0002), "VTI": (1.0, 0.001, 0.0004)}
    nu = 5
    t_scale = np.sqrt(nu / (nu - 2))
    # Market factor: GARCH(1,1) with crisis multipliers
    shock = np.ones(n)
    for a, b, size in [("2008-09-15", "2008-11-28", 3.0), ("2020-02-24", "2020-03-31", 4.0)]:
        shock[(dates >= a) & (dates <= b)] = size
    vol, alpha, beta = 0.011, 0.09, 0.89
    omega = vol**2 * (1 - alpha - beta)
    z = rng.standard_t(nu, n) / t_scale
    mkt = np.empty(n)
    s2 = vol**2
    for t in range(n):
        mkt[t] = np.sqrt(s2) * shock[t] * z[t]
        s2 = omega + alpha * (mkt[t] / shock[t]) ** 2 + beta * s2
    rel_vol = np.abs(mkt) / vol  # idiosyncratic vol rises with the market's
    cols = {}
    for tkr in tickers:
        b, idio, mu = spec.get(tkr, (1.0, 0.008, 0.0003))
        e = rng.standard_t(nu, n) / t_scale * idio * np.clip(0.5 + 0.5 * rel_vol, 0.5, 4)
        cols[tkr] = 100 * np.exp(np.cumsum(mu + b * mkt + e))
    return pd.DataFrame(cols, index=dates)
