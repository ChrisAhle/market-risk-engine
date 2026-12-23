"""Stress tests: what would today's portfolio lose in a crisis?

Two kinds of scenario, both applied to today's weights:

1. Historical replays. Each ETF's actual total return over a past crisis
   window (peak to trough for the market) is applied to today's holdings,
   held without rebalancing through the window.

2. Hypothetical "conditional" shocks. We shock one driver (e.g. Financials
   -30%) and move every other holding by its beta to that driver, estimated
   by regression on recent daily returns:  r_i = beta_i * shock.
   This keeps the scenario internally consistent with how the holdings have
   moved together lately, instead of guessing a number for each sector.

VaR answers "how bad is a normal bad day?"; stress tests answer "what if a
crisis like X happened again?". Comparing the two shows how much a VaR number
leaves out.
"""
import numpy as np
import pandas as pd

HISTORICAL = {
    "Global financial crisis (Sep 2008 - Mar 2009)": ("2008-09-12", "2009-03-09"),
    "US downgrade (Jul - Aug 2011)": ("2011-07-22", "2011-08-08"),
    "Q4 2018 selloff (Sep - Dec 2018)": ("2018-09-20", "2018-12-24"),
    "COVID crash (Feb - Mar 2020)": ("2020-02-19", "2020-03-23"),
    "2022 rate shock (Jan - Oct 2022)": ("2022-01-03", "2022-10-12"),
    "Regional bank crisis (Mar 2023)": ("2023-03-08", "2023-03-17"),
    "Tariff shock (Apr 2025)": ("2025-04-02", "2025-04-08"),
}

# name: (driver ticker, shock as a simple return)
HYPOTHETICAL = {
    "US equities -20%": ("VTI", -0.20),
    "Tech selloff: XLK -30%": ("XLK", -0.30),
    "Bank crisis: XLF -30%": ("XLF", -0.30),
    "Oil collapse: XLE -35%": ("XLE", -0.35),
    "Rate shock: bonds -6% (~+100bp)": ("BND", -0.06),
}
BETA_WINDOW = "3Y"  # betas from the last 3 years of daily returns


def historical(prices: pd.DataFrame, portfolios: dict, episodes=HISTORICAL) -> pd.DataFrame:
    """Rows: episodes. Columns: one per portfolio (P&L as a fraction) plus
    each holding's own return, for reference."""
    rows = {}
    for name, (a, b) in episodes.items():
        if pd.Timestamp(a) < prices.index[0] or pd.Timestamp(b) > prices.index[-1]:
            continue
        ret = prices.loc[:b].iloc[-1] / prices.loc[:a].iloc[-1] - 1
        rows[name] = {p: float((pd.Series(w) * ret[list(w)]).sum()) for p, w in portfolios.items()}
    return pd.DataFrame(rows).T


def betas(returns: pd.DataFrame, driver: str, window: str = BETA_WINDOW) -> pd.Series:
    """OLS beta of each column's daily return on the driver's daily return."""
    r = returns.loc[returns.index[-1] - pd.Timedelta(days=365 * int(window[:-1])):]
    x = r[driver]
    return r.apply(lambda y: np.cov(y, x)[0, 1] / x.var())


def hypothetical(returns: pd.DataFrame, portfolios: dict, shocks=HYPOTHETICAL) -> pd.DataFrame:
    rows = {}
    for name, (driver, shock) in shocks.items():
        moves = betas(returns, driver) * shock
        moves[driver] = shock
        rows[name] = {p: float((pd.Series(w) * moves[list(w)]).sum()) for p, w in portfolios.items()}
    return pd.DataFrame(rows).T
