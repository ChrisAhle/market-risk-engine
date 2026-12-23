"""Where does the risk come from?

Euler (component) decomposition: with portfolio volatility
sigma_p = sqrt(w' S w), each position's contribution is
    c_i = w_i * (S w)_i / sigma_p
and the contributions add up exactly to sigma_p. Dividing by sigma_p gives
each position's share of total risk. Because parametric VaR is a constant
times sigma_p, the same shares apply to VaR.

A position whose risk share is far above its weight is where the risk is
concentrated; cash has a weight but almost no risk.
"""
import numpy as np
import pandas as pd

from . import vol


def risk_shares(cov: np.ndarray, weights: pd.Series) -> pd.Series:
    w = weights.values
    sigma = np.sqrt(w @ cov @ w)
    contrib = w * (cov @ w) / sigma
    return pd.Series(contrib / sigma, index=weights.index)


def risk_table(R: pd.DataFrame, weights: dict, names: dict = None) -> pd.DataFrame:
    """Weight vs share of risk, using (a) the full-sample covariance and
    (b) the latest EWMA covariance (today's market conditions)."""
    w = pd.Series(weights)
    Rw = R[w.index]
    full = risk_shares(np.cov(Rw.values, rowvar=False), w)
    now = risk_shares(vol.ewma_cov(Rw)[-1], w)
    t = pd.DataFrame({"weight": w, "risk share (full sample)": full,
                      "risk share (today, EWMA)": now})
    if names:
        t.insert(0, "holding", [names.get(k, k) for k in t.index])
    return t


def active_risk(rp_fund: pd.Series, rp_bench: pd.Series, R_mkt: pd.Series) -> dict:
    """Fund vs benchmark: annualized volatility, tracking error, beta."""
    ann = np.sqrt(252)
    active = rp_fund - rp_bench
    return {
        "fund vol": rp_fund.std() * ann,
        "benchmark vol": rp_bench.std() * ann,
        "tracking error": active.std() * ann,
        "correlation": rp_fund.corr(rp_bench),
        "fund beta to VTI": np.cov(rp_fund, R_mkt)[0, 1] / R_mkt.var(),
    }
