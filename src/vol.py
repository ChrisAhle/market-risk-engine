"""Volatility forecasts: EWMA (RiskMetrics) and GARCH(1,1).

Every function returns *forecasts*: the value on date t uses only returns up
to and including t-1. That is what makes the VaR backtest honest (no
look-ahead).
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.signal import lfilter

LAMBDA = 0.94  # RiskMetrics daily decay


# ------------------------------------------------------------------ EWMA
def ewma_cov(returns: pd.DataFrame, lam: float = LAMBDA, seed_days: int = 60) -> np.ndarray:
    """EWMA covariance forecasts, shape (n_days, n_assets, n_assets).

    Seeded with the sample covariance of the first `seed_days`; forecasts
    before then are NaN. Returns are assumed to have mean zero (standard for
    daily risk).
    """
    X = returns.values
    n, k = X.shape
    out = np.full((n, k, k), np.nan)
    S = np.cov(X[:seed_days], rowvar=False)
    for t in range(seed_days, n):
        out[t] = S  # forecast for day t, built from data up to t-1
        x = X[t][:, None]
        S = lam * S + (1 - lam) * (x @ x.T)
    return out


def ewma_vol(r: pd.Series, lam: float = LAMBDA, seed_days: int = 60) -> pd.Series:
    cov = ewma_cov(r.to_frame(), lam, seed_days)
    return pd.Series(np.sqrt(cov[:, 0, 0]), index=r.index, name="ewma_vol")


# ------------------------------------------------------------------ GARCH
def _garch_filter(x: np.ndarray, omega, alpha, beta) -> np.ndarray:
    """Conditional variances; s2[t] is the forecast for x[t] made at t-1."""
    # s2[t] = omega + alpha*x[t-1]^2 + beta*s2[t-1] is a linear recursion, so
    # scipy's lfilter runs it in C instead of a Python loop.
    u = np.empty(len(x))
    u[0] = x.var()
    u[1:] = omega + alpha * x[:-1] ** 2
    return lfilter([1.0], [1.0, -beta], u)


def garch_fit(r: np.ndarray):
    """Fit GARCH(1,1) by Gaussian quasi-maximum likelihood.

    Returns (mu, omega, alpha, beta). Fat tails are handled later by FHS
    (using the empirical standardized residuals), so Gaussian QML is enough
    to get the volatility dynamics right.
    """
    r = np.asarray(r, dtype=float)
    mu = r.mean()
    x = r - mu
    var = x.var()

    def nll(p):
        a, b = p
        if a < 0 or b < 0 or a + b >= 0.999:
            return 1e10
        s2 = _garch_filter(x, var * (1 - a - b), a, b)
        return 0.5 * np.sum(np.log(s2) + x**2 / s2)

    # Variance targeting: omega is pinned to the sample variance, so only
    # alpha and beta are estimated. Faster and more stable.
    res = minimize(nll, x0=[0.08, 0.90], method="Nelder-Mead",
                   options={"xatol": 1e-5, "fatol": 1e-4, "maxiter": 400})
    a, b = res.x
    return mu, var * (1 - a - b), a, b


def garch_rolling(r: pd.Series, window: int = 1000, refit_every: int = 21, min_obs: int = 500):
    """Rolling GARCH(1,1) volatility forecasts and standardized residuals.

    Parameters are re-estimated every `refit_every` days on the trailing
    `window` returns (only past data), then the variance is updated daily.

    Returns a DataFrame with columns:
      sigma : forecast volatility for day t (known at t-1)
      z     : standardized residual (r_t - mu) / sigma_t, observed after day t
      mu    : mean used for day t
    """
    x = r.values
    n = len(x)
    sigma = np.full(n, np.nan)
    mu_arr = np.full(n, np.nan)
    params = None
    s2 = None
    for t in range(min_obs, n):
        if params is None or (t - min_obs) % refit_every == 0:
            past = x[max(0, t - window):t]
            params = garch_fit(past)
            mu, omega, a, b = params
            s2_path = _garch_filter(past - mu, omega, a, b)
            # one-step-ahead forecast for day t
            s2 = omega + a * (past[-1] - mu) ** 2 + b * s2_path[-1]
        else:
            mu, omega, a, b = params
            s2 = omega + a * (x[t - 1] - mu) ** 2 + b * s2
        sigma[t] = np.sqrt(s2)
        mu_arr[t] = mu
    out = pd.DataFrame({"sigma": sigma, "mu": mu_arr}, index=r.index)
    out["z"] = (r - out["mu"]) / out["sigma"]
    return out
