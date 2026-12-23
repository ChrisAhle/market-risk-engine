"""Rolling 1-day Value-at-Risk and Expected Shortfall forecasts.

Conventions
-----------
* Loss = minus the portfolio's daily log return, so VaR and ES are positive
  numbers ("we could lose 2.1%").
* Every forecast for day t uses only data up to t-1 (no look-ahead).
* Each method returns a DataFrame indexed by date with columns
    var99  : 99% VaR   (the classic Basel number)
    var975 : 97.5% VaR (used to test ES)
    es975  : 97.5% Expected Shortfall (the FRTB number)

Methods
-------
historical  : the last `window` days of actual portfolio returns, as they were
parametric  : normal distribution with EWMA (RiskMetrics) covariance
monte_carlo : simulated multivariate Student-t returns with EWMA covariance
fhs         : filtered historical simulation, i.e. past GARCH-standardized
              shocks rescaled to today's GARCH volatility
"""
import numpy as np
import pandas as pd
from scipy import stats

from . import vol

P_VAR = 0.99
P_ES = 0.975


def _empirical(losses: np.ndarray) -> tuple:
    v99 = np.quantile(losses, P_VAR)
    v975 = np.quantile(losses, P_ES)
    es = losses[losses >= v975].mean()
    return v99, v975, es


def historical(rp: pd.Series, window: int = 250) -> pd.DataFrame:
    """Historical simulation on a rolling window.

    250 days (one year) is the Basel minimum; it is also what makes plain
    historical VaR slow to react when a crisis starts.
    """
    L = -rp.values
    out = np.full((len(L), 3), np.nan)
    for t in range(window, len(L)):
        out[t] = _empirical(L[t - window:t])
    return pd.DataFrame(out, index=rp.index, columns=["var99", "var975", "es975"])


def parametric(R: pd.DataFrame, weights: dict, lam: float = vol.LAMBDA) -> pd.DataFrame:
    """Delta-normal VaR: sigma_p = sqrt(w' S w), with S the EWMA covariance."""
    w = pd.Series(weights)[R.columns].values
    cov = vol.ewma_cov(R, lam)
    sigma = np.sqrt(np.einsum("i,tij,j->t", w, cov, w))
    z99, z975 = stats.norm.ppf(P_VAR), stats.norm.ppf(P_ES)
    es = sigma * stats.norm.pdf(z975) / (1 - P_ES)
    return pd.DataFrame({"var99": z99 * sigma, "var975": z975 * sigma, "es975": es},
                        index=R.index)


def monte_carlo(R: pd.DataFrame, weights: dict, n_sims: int = 20_000, nu: float = 5,
                lam: float = vol.LAMBDA, seed: int = 0) -> pd.DataFrame:
    """Monte Carlo with fat tails: multivariate Student-t (nu degrees of
    freedom) returns with the EWMA covariance.

    The same standardized draws are reused every day (common random numbers),
    so day-to-day changes in VaR come from the market, not simulation noise.

    Note: for a portfolio of stocks and ETFs (linear in prices) this converges
    to the closed-form Student-t answer. Simulation earns its keep once the
    book has options or bonds that need full repricing.
    """
    w = pd.Series(weights)[R.columns].values
    k = R.shape[1]
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((n_sims, k))
    chi = rng.chisquare(nu, (n_sims, 1))
    Z = g / np.sqrt(chi / nu) / np.sqrt(nu / (nu - 2))  # unit variance
    cov = vol.ewma_cov(R, lam)
    out = np.full((len(R), 3), np.nan)
    jitter = 1e-12 * np.eye(k)
    for t in range(len(R)):
        if np.isnan(cov[t, 0, 0]):
            continue
        C = np.linalg.cholesky(cov[t] + jitter)
        losses = -(Z @ (C.T @ w))
        out[t] = _empirical(losses)
    return pd.DataFrame(out, index=R.index, columns=["var99", "var975", "es975"])


def fhs(rp: pd.Series, window: int = 1000, min_obs: int = 250, refit_every: int = 21):
    """Filtered historical simulation (Barone-Adesi et al.).

    1. Fit GARCH(1,1) on past returns and divide each past return by its
       volatility, giving standardized shocks z.
    2. Rescale those past shocks by today's GARCH volatility forecast.
    So the shape of the tails comes from history, but their size follows
    current volatility.
    """
    g = vol.garch_rolling(rp, window=window, refit_every=refit_every, min_obs=min_obs)
    z = g["z"].values
    out = np.full((len(rp), 3), np.nan)
    for t in range(min_obs + 20, len(rp)):
        past = z[max(min_obs, t - window):t]  # only z's already observed
        past = past[~np.isnan(past)]
        losses = -(g["mu"].iat[t] + g["sigma"].iat[t] * past)
        out[t] = _empirical(losses)
    return pd.DataFrame(out, index=rp.index, columns=["var99", "var975", "es975"])


def all_methods(R: pd.DataFrame, weights: dict, rp: pd.Series) -> dict:
    """Run every method; returns {name: DataFrame}."""
    return {
        "Historical (1y)": historical(rp),
        "Parametric normal (EWMA)": parametric(R, weights),
        "Monte Carlo Student-t (EWMA)": monte_carlo(R, weights),
        "Filtered historical (GARCH)": fhs(rp),
    }
