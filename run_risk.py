"""Market risk engine: rolling VaR/ES for a student-managed fund (sector level) and its
80/20 VTI/BND benchmark, backtested from 2008 on.

Usage
-----
    python run_risk.py            # cached data (downloads it the first time)
    python run_risk.py --refresh  # re-download prices from Yahoo Finance
    python run_risk.py --demo     # synthetic data, only to test the code offline

Outputs go to outputs/risk/: backtest_summary.csv, daily forecasts per
portfolio, risk_contributions.csv, summary.md, and charts in figures/.
"""
import argparse
from pathlib import Path

import pandas as pd

from src import backtest, decomposition, plots_risk, prices, scenarios, var

OUT = Path(__file__).resolve().parent / "outputs" / "risk"

PORTFOLIOS = {"Student Fund (sector level)": prices.FUND, "Benchmark 80/20 VTI/BND": prices.BENCHMARK}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    FIG = OUT / "figures"
    FIG.mkdir(parents=True, exist_ok=True)

    if args.demo:
        print("DEMO MODE: synthetic prices. Do not use these results.")
        px = prices.synthetic_prices()
    else:
        px = prices.load_prices(refresh=args.refresh)
    R = prices.log_returns(px)
    print(f"{len(R):,} trading days, {R.index[0]:%Y-%m-%d} to {R.index[-1]:%Y-%m-%d}\n")

    tables, daily_by, rp_by = [], {}, {}
    for name, w in PORTFOLIOS.items():
        Rw = R[list(w)]
        rp = prices.portfolio_returns(Rw, w)
        results = var.all_methods(Rw, w, rp)

        daily = pd.concat({m: f for m, f in results.items()}, axis=1)
        daily[("actual", "loss")] = -rp
        slug = "fund" if "Fund" in name else "benchmark"
        daily.to_csv(OUT / f"forecasts_{slug}.csv")
        daily_by[slug], rp_by[slug] = daily, rp

        s = backtest.summary(rp, results)
        s.insert(0, "portfolio", name)
        tables.append(s)

    table = pd.concat(tables)
    table.to_csv(OUT / "backtest_summary.csv")
    show = table.copy()
    for c in ["rate", "% days red", "avg VaR99"]:
        show[c] = (show[c].astype(float) * 100).round(2).astype(str) + "%"
    for c in ["Kupiec p", "Christoffersen p", "Cond. coverage p", "ES ratio"]:
        show[c] = show[c].astype(float).round(3)
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(show.drop(columns=["days"]).to_string())

    # Where the fund's risk comes from, and how it differs from the benchmark
    risk = decomposition.risk_table(R, prices.FUND, prices.NAMES)
    risk.round(4).to_csv(OUT / "risk_contributions.csv")
    act = decomposition.active_risk(rp_by["fund"], rp_by["benchmark"], R["VTI"])

    # Stress tests on today's holdings
    port_w = {"Student Fund (sector level)": prices.FUND, "Benchmark 80/20 VTI/BND": prices.BENCHMARK}
    hist = scenarios.historical(px, port_w)
    hypo = scenarios.hypothetical(R, port_w)
    pd.concat({"historical": hist, "hypothetical": hypo}).round(4).to_csv(OUT / "stress_tests.csv")
    var10 = daily_by["fund"][("Filtered historical (GARCH)", "var99")].iloc[-1] * 10 ** 0.5
    plots_risk.stress_bars(hist, hypo, FIG / "4_stress_tests.png", var10_fund=var10)

    plots_risk.crisis_zoom(daily_by["fund"], FIG / "1_crisis_var_vs_losses.png")
    plots_risk.exceedance_bars(table, FIG / "2_exceedances_by_method.png")
    plots_risk.risk_vs_weight(risk, FIG / "3_weight_vs_risk.png", as_of=R.index[-1])

    write_summary(R, table, risk, act, daily_by["fund"], hist, hypo, var10, demo=args.demo)
    print(f"\nSaved to {OUT}/ (see summary.md)")


def write_summary(R, table, risk, act, daily_fund, hist, hypo, var10, demo):
    L = ["> **DEMO MODE - synthetic data. These numbers are not real.**\n"] if demo else []
    L += ["# Key results",
          f"Data: {len(R):,} trading days, {R.index[0]:%b %Y} to {R.index[-1]:%b %d, %Y}.\n",
          "## Backtest (99% VaR, 1-day)", ""]
    cols = ["portfolio", "exceedances", "expected", "rate", "Kupiec p", "Christoffersen p",
            "% days red", "ES ratio", "avg VaR99"]
    t = table[cols].copy()
    for c in ["rate", "% days red", "avg VaR99"]:
        t[c] = (t[c].astype(float) * 100).map("{:.2f}%".format)
    for c in ["Kupiec p", "Christoffersen p", "ES ratio"]:
        t[c] = t[c].astype(float).map("{:.3f}".format)
    L += ["| method | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for m, row in t.iterrows():
        L.append(f"| {m} | " + " | ".join(str(row[c]) for c in cols) + " |")

    L += ["", "## Breaches by year (Student Fund)", ""]
    methods = [m for m in daily_fund.columns.levels[0] if m != "actual"]
    # Same days as the backtest table: only dates where every method has a forecast
    d = daily_fund.dropna(subset=[(m, "var99") for m in methods])
    loss = d[("actual", "loss")]
    by_year = pd.DataFrame({m: (loss > d[(m, "var99")]).groupby(d.index.year).sum()
                            for m in methods}).astype(int)
    L += ["| year | " + " | ".join(methods) + " |", "|" + "---|" * (len(methods) + 1)]
    for yr, row in by_year.iterrows():
        L.append(f"| {yr} | " + " | ".join(str(v) for v in row) + " |")

    L += ["", "## Weight vs share of risk (Student Fund)", "",
          "| holding | weight | risk share (full sample) | risk share (today) |", "|---|---|---|---|"]
    for _, r in risk.iterrows():
        L.append(f"| {r['holding']} | {r['weight']:.1%} | {r['risk share (full sample)']:.1%} | "
                 f"{r['risk share (today, EWMA)']:.1%} |")
    L += ["", "## Fund vs benchmark (full sample, annualized)", ""]
    for k, v in act.items():
        L.append(f"- {k}: {v:.2f}" if "beta" in k or "corr" in k else f"- {k}: {v:.1%}")
    L += ["", "## Stress tests (today's holdings)", "",
          f"Fund 10-day 99% VaR today (filtered historical, scaled by sqrt(10)): {var10:.1%}", "",
          "| scenario | type | " + " | ".join(hist.columns) + " |", "|---|---|" + "---|" * len(hist.columns)]
    for kind, t in [("historical", hist), ("hypothetical", hypo)]:
        for sc, row in t.iterrows():
            L.append(f"| {sc} | {kind} | " + " | ".join(f"{v:.1%}" for v in row) + " |")
    (OUT / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
