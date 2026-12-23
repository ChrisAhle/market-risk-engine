"""Backtesting VaR and ES: does the model's risk number hold up?

A 99% VaR should be exceeded on about 1% of days (coverage), and those
exceedances should not bunch together (independence). These tests check
both, plus the Basel traffic light and a simple Expected Shortfall check.
"""
import numpy as np
import pandas as pd
from scipy import stats

from .var import P_ES, P_VAR


def _xlogy(x, y):
    return 0.0 if x == 0 else x * np.log(y)


def kupiec(n_exc: int, n: int, p: float = 1 - P_VAR) -> tuple:
    """Kupiec (1995) proportion-of-failures test.
    H0: the true exceedance rate is p. Returns (LR statistic, p-value)."""
    pi = n_exc / n
    ll0 = _xlogy(n - n_exc, 1 - p) + _xlogy(n_exc, p)
    ll1 = _xlogy(n - n_exc, 1 - pi) + _xlogy(n_exc, pi)
    lr = -2 * (ll0 - ll1)
    return lr, 1 - stats.chi2.cdf(lr, 1)


def christoffersen(exc: np.ndarray) -> tuple:
    """Christoffersen (1998) independence test.
    H0: an exceedance today is no more likely after an exceedance yesterday.
    Returns (LR statistic, p-value)."""
    e = exc.astype(int)
    prev, cur = e[:-1], e[1:]
    n00 = np.sum((prev == 0) & (cur == 0))
    n01 = np.sum((prev == 0) & (cur == 1))
    n10 = np.sum((prev == 1) & (cur == 0))
    n11 = np.sum((prev == 1) & (cur == 1))
    pi01 = n01 / max(n00 + n01, 1)
    pi11 = n11 / max(n10 + n11, 1)
    pi = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    ll0 = _xlogy(n00 + n10, 1 - pi) + _xlogy(n01 + n11, pi)
    ll1 = (_xlogy(n00, 1 - pi01) + _xlogy(n01, pi01)
           + _xlogy(n10, 1 - pi11) + _xlogy(n11, pi11))
    lr = -2 * (ll0 - ll1)
    return lr, 1 - stats.chi2.cdf(lr, 1)


def traffic_light(exc: pd.Series, window: int = 250) -> pd.Series:
    """Basel traffic light on a rolling 250-day window:
    green 0-4 exceedances, yellow 5-9, red 10 or more."""
    count = exc.astype(int).rolling(window).sum()
    zone = pd.cut(count, [-1, 4, 9, np.inf], labels=["green", "yellow", "red"])
    return pd.DataFrame({"exceedances_250d": count, "zone": zone})


def es_ratio(loss: pd.Series, var975: pd.Series, es975: pd.Series) -> float:
    """Average of loss / ES on the days the 97.5% VaR was breached.
    About 1.0 means ES was the right size; above 1 means the tail losses were
    worse than the model said."""
    hit = loss > var975
    return float((loss[hit] / es975[hit]).mean()) if hit.any() else np.nan


def evaluate(rp: pd.Series, forecasts: pd.DataFrame) -> dict:
    """All the backtest statistics for one method."""
    df = pd.DataFrame({"loss": -rp}).join(forecasts).dropna()
    exc = df["loss"] > df["var99"]
    n, x = len(df), int(exc.sum())
    _, p_pof = kupiec(x, n)
    lr_ind, p_ind = christoffersen(exc.values)
    lr_cc = kupiec(x, n)[0] + lr_ind
    tl = traffic_light(exc)
    zones = tl["zone"].value_counts(normalize=True)
    return {
        "days": n,
        "exceedances": x,
        "expected": round(n * (1 - P_VAR), 1),
        "rate": x / n,
        "Kupiec p": p_pof,
        "Christoffersen p": p_ind,
        "Cond. coverage p": 1 - stats.chi2.cdf(lr_cc, 2),
        "max 250d exceedances": int(tl["exceedances_250d"].max()),
        "% days red": zones.get("red", 0.0),
        "ES ratio": es_ratio(df["loss"], df["var975"], df["es975"]),
        "avg VaR99": df["var99"].mean(),
    }


def summary(rp: pd.Series, results: dict) -> pd.DataFrame:
    """One row per method. Uses the dates where every method has a forecast,
    so the methods are compared on exactly the same days."""
    common = rp.index
    for f in results.values():
        common = common.intersection(f.dropna().index)
    rows = {name: evaluate(rp.loc[common], f.loc[common]) for name, f in results.items()}
    return pd.DataFrame(rows).T
