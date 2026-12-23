"""Charts for the risk engine. Same style as the yield curve charts."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .rates.plots import C, GRID, INK, INK2, _save  # also applies the shared style

LOSS_BAR = "#c9c8c3"
CRISES = {
    "Global financial crisis (Sep 2008 - Mar 2009)": ("2008-09-01", "2009-03-31"),
    "COVID crash (Feb - Apr 2020)": ("2020-02-03", "2020-04-30"),
}


def crisis_zoom(daily: pd.DataFrame, path, methods=("Historical (1y)", "Filtered historical (GARCH)")):
    """Daily losses vs 99% VaR from two methods during the two big crises.
    Breaches are marked with a dot in the method's color above the loss bar."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    for ax, (title, (a, b)) in zip(axes, CRISES.items()):
        d = daily.loc[a:b]
        loss = d[("actual", "loss")] * 100
        ax.bar(d.index, loss.clip(lower=0), width=1.0, color=LOSS_BAR, label="Daily loss", zorder=1)
        for j, m in enumerate(methods):
            v = d[(m, "var99")] * 100
            color = C[1] if j == 0 else C[0]
            ax.plot(d.index, v, color=color, lw=2, label=f"99% VaR - {m}", zorder=3)
            hit = loss > v
            ax.scatter(d.index[hit], loss[hit] + 0.35 + 0.45 * j, s=36, color=color,
                       edgecolor="white", linewidth=1.5, zorder=4,
                       label=f"Breach - {m}")
        ax.set_title(title, fontsize=10.5)
        ax.grid(axis="x", visible=False)
        ax.tick_params(axis="x", labelrotation=0)
        ax.xaxis.set_major_locator(plt.matplotlib.dates.MonthLocator())
        ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%b %y"))
    axes[0].set_ylabel("Daily loss (% of fund)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=9)
    fig.suptitle("Historical VaR reacts too slowly; GARCH-filtered VaR reacts fast, then overshoots",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def exceedance_bars(table: pd.DataFrame, path):
    """Breach counts per method for each portfolio vs the expected count."""
    methods = list(dict.fromkeys(table.index))[::-1]
    ports = list(table["portfolio"].unique())
    expected = float(table["expected"].iloc[0])
    fig, ax = plt.subplots(figsize=(9, 4.2))
    y = np.arange(len(methods))
    h = 0.38
    for j, p in enumerate(ports):
        sub = table[table["portfolio"] == p]
        vals = sub.loc[methods, "exceedances"].astype(float).values
        pos = y + (0.5 - j) * (h + 0.02)
        ax.barh(pos, vals, height=h, color=C[j], label=p)
        for yy, v in zip(pos, vals):
            ax.text(v + 1.2, yy, f"{v:.0f}", va="center", fontsize=8.5, color=INK2)
    ax.axvline(expected, color=INK, lw=1.2, ls=(0, (4, 3)))
    ax.text(expected + 1, -0.75, f"Expected if the model is right: {expected:.0f}",
            fontsize=8.5, color=INK, va="center")
    ax.set_ylim(-1.0, len(methods) - 0.4)
    ax.set_yticks(y)
    ax.set_yticklabels(methods)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Days the loss exceeded 99% VaR (mid-2008 to 2026)")
    ax.set_title("Only the GARCH-filtered model breaches about as often as a 99% VaR should")
    ax.legend(loc="lower right", fontsize=9)
    _save(fig, path)


def risk_vs_weight(table: pd.DataFrame, path, col="risk share (today, EWMA)", as_of=None):
    """Each holding's weight next to its share of the fund's risk."""
    t = table.sort_values(col)
    y = np.arange(len(t))
    h = 0.38
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(y + 0.2, t["weight"] * 100, height=h, color=C[0], label="Share of money (weight)")
    ax.barh(y - 0.2, t[col] * 100, height=h, color=C[1], label="Share of risk")
    for yy, w, r in zip(y, t["weight"] * 100, t[col] * 100):
        r_txt = f"{max(r, 0):.0f}%"  # cash's tiny negative share shows as 0%
        ax.text(max(w, r, 0) + 0.6, yy, f"{w:.0f}% / {r_txt}", va="center", fontsize=8.5, color=INK2)
    ax.set_xlim(right=max(t["weight"].max(), t[col].max()) * 100 * 1.18)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(t["holding"] if "holding" in t else t.index)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("% of total")
    when = f" ({as_of:%b %d, %Y})" if as_of is not None else ""
    ax.set_title(f"Weight vs. share of risk{when}")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=9)
    _save(fig, path)


def stress_bars(hist: pd.DataFrame, hypo: pd.DataFrame, path, var10_fund=None):
    """Scenario P&L for the fund and benchmark, historical replays on top and
    hypothetical shocks below, with the fund's 10-day 99% VaR for scale."""
    ports = list(hist.columns)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7.4), sharex=True,
                             gridspec_kw={"height_ratios": [len(hist), len(hypo)]})
    h = 0.38
    for ax, (title, t) in zip(axes, [("Historical replays on today's holdings", hist),
                                     ("Hypothetical shocks (other holdings move by their 3-year beta)", hypo)]):
        rows = list(t.index)[::-1]
        y = np.arange(len(rows))
        for j, p in enumerate(ports):
            vals = t.loc[rows, p].values * 100
            pos = y + (0.5 - j) * (h + 0.02)
            ax.barh(pos, vals, height=h, color=C[j], label=p)
            for yy, v in zip(pos, vals):
                ax.text(v - 0.6 if v < 0 else v + 0.6, yy, f"{v:.1f}%", va="center",
                        ha="right" if v < 0 else "left", fontsize=8, color=INK2)
        if var10_fund is not None:
            ax.axvline(-var10_fund * 100, color=INK, lw=1.1, ls=(0, (4, 3)))
        ax.axvline(0, color=INK2, lw=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels(rows, fontsize=9)
        ax.grid(axis="y", visible=False)
        ax.set_title(title, fontsize=10.5)
    lo = min(hist.values.min(), hypo.values.min()) * 100
    axes[1].set_xlim(lo * 1.22, max(hist.values.max(), hypo.values.max(), 0) * 100 + 8)
    axes[1].set_xlabel("Portfolio return in the scenario (%)")
    if var10_fund is not None:
        axes[0].text(-var10_fund * 100 + 0.5, len(hist) - 0.35,
                     f"Fund 10-day 99% VaR today: -{var10_fund:.1%}", fontsize=8.5, color=INK)
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower center", ncol=2, fontsize=9)
    fig.suptitle("Crises cost the fund many times its VaR, and its cash cushion helped less than expected",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)
