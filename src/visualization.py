"""
visualization.py
================
Steps 3-4 (EDA) and the figures for steps 5-7. Every chart is drawn from the
processed data or from tables written by analysis.py -- nothing is simulated.

Style: one consistent academic look (white surface, recessive grid, thin marks,
single y-axis per panel, colour-blind-validated categorical slots).
Pie charts are deliberately NOT used: no variable here is a part-of-whole share
that a pie would show better than a bar.

Run:  python src/visualization.py   (after data_cleaning.py and analysis.py)
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
import seaborn as sns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_cleaning import (PROC_DIR, TABLE_DIR, FIG_DIR, BASELINE_START, BASELINE_END,
                           INTERVENTION_DATE, GOOGLE_PAUSE_DATE)

# ---------------------------------------------------------------- style ----
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
CLUSTER_COLORS = {1: BLUE, 2: ORANGE, 3: AQUA}
SEQ = LinearSegmentedColormap.from_list("seq_blue", ["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div", ["#b3261e", "#ec4647", "#f4b0a6", "#efefef",
                                                "#9dc8f7", "#338ced", "#0f4a96"])
GOOGLE_RESTORED = pd.Timestamp("2020-06-03")   # trade-press report: reviews available in all countries

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 200, "font.family": "DejaVu Sans", "font.size": 10.5,
    "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TEXT, "axes.titlesize": 13,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 24,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "legend.frameon": False, "lines.linewidth": 2, "text.color": TEXT,
})


def _save(fig, name: str) -> str:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    p = FIG_DIR / name
    fig.savefig(p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(p)


def _subtitle(ax, text):
    ax.text(0, 1.01, text, transform=ax.transAxes, fontsize=9.5, color=TEXT2, va="bottom")


def _date_axis(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))


def _vline(ax, date, label, color=TEXT2, y=0.97, ls="--"):
    ax.axvline(date, color=color, lw=1, ls=ls)
    ax.text(date, y, " " + label, transform=ax.get_xaxis_transform(), fontsize=8.5,
            color=color, va="top", ha="left")


# ---------------------------------------------------------------- load -----
def load():
    hourly = pd.read_parquet(PROC_DIR / "reviews_hourly_clean.parquet")
    daily = pd.read_csv(PROC_DIR / "reviews_daily_clean.csv", parse_dates=["date"])
    m = pd.read_csv(TABLE_DIR / "series_level_metrics.csv", index_col=0,
                    parse_dates=["trough_date", "recovery90_date"])
    res = json.load(open(TABLE_DIR / "key_results.json"))
    return hourly, daily, m, res


# ================================================================ EDA ======
def fig01_weekly_totals(hourly):
    w = hourly.set_index("ds")["y"].resample("W-SUN").sum().iloc[1:-1] / 1e6
    cut = hourly.loc[hourly["in_analysis_window"], "ds"].max()
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(w.index, w.values, color=BLUE)
    ax.axvspan(cut, w.index.max(), color="#efefef", zorder=0)
    ax.text(cut, 0.5, "  excluded:\n  end-of-file\n  decline", transform=ax.get_xaxis_transform(),
            color=TEXT2, fontsize=9)
    _vline(ax, INTERVENTION_DATE, "13 Mar 2020")
    ax.set_ylabel("Reviews per week (millions)"); ax.set_xlabel("")
    ax.set_title("Fig 1. Total weekly review count, all 235 series")
    _subtitle(ax, "Full file Jan 2020 - Jun 2021; shaded weeks are outside the analysis window")
    _date_axis(ax); ax.set_ylim(0)
    return _save(fig, "fig01_weekly_total_reviews.png")


def fig02_distributions(hourly, m):
    h = hourly[hourly["in_analysis_window"]]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    bins = np.logspace(0, np.log10(h["y"].max() + 1), 60)
    axes[0].hist(h["y"] + 1, bins=bins, color=BLUE, edgecolor="white", linewidth=0.5)
    axes[0].set_xscale("log"); axes[0].set_xlabel("Reviews per hour + 1 (log scale)")
    axes[0].set_ylabel("Number of series-hours")
    axes[0].set_title("Fig 2a. Hourly counts are right-skewed")
    _subtitle(axes[0], f"n = {len(h):,} series-hours, median = {h['y'].median():.0f}")
    bm = m["baseline_daily_mean"]
    axes[1].hist(bm, bins=np.logspace(np.log10(bm.min()), np.log10(bm.max()), 30),
                 color=BLUE, edgecolor="white", linewidth=0.5)
    axes[1].set_xscale("log"); axes[1].set_xlabel("Baseline mean reviews per day (log scale)")
    axes[1].set_ylabel("Number of series")
    axes[1].set_title("Fig 2b. Series differ widely in size")
    _subtitle(axes[1], f"Max/min ratio of baseline volume = {bm.max() / bm.min():.0f}x")
    fig.tight_layout()
    return _save(fig, "fig02_distributions.png")


def fig03_monthly_boxplot(daily):
    d = daily.copy()
    d["month"] = d["date"].dt.to_period("M").astype(str)
    mon = d.groupby(["unique_id", "month"])["index_vs_baseline"].mean().reset_index()
    order = sorted(mon["month"].unique())
    fig, ax = plt.subplots(figsize=(12, 4.6))
    sns.boxplot(data=mon, x="month", y="index_vs_baseline", order=order, ax=ax,
                color="#9dc8f7", fliersize=2, linewidth=0.9,
                flierprops=dict(markerfacecolor=TEXT2, markeredgecolor="none"))
    ax.axhline(100, color=TEXT2, lw=1, ls="--")
    ax.set_yscale("log"); ax.set_yticks([5, 10, 25, 50, 100, 200]); ax.set_yticklabels([5, 10, 25, 50, 100, 200])
    ax.set_xlabel(""); ax.set_ylabel("Monthly level, % of own baseline (log)")
    ax.set_xticklabels([o[2:] for o in order], rotation=45)
    ax.set_title("Fig 3. Monthly activity of each series relative to its own Jan-Feb 2020 baseline")
    _subtitle(ax, "Box = interquartile range across 235 series; dashed line = 100% (normal)")
    return _save(fig, "fig03_monthly_index_boxplot.png")


def fig04_hour_dow_heatmap(hourly):
    b = hourly[(hourly["ds"] >= BASELINE_START) & (hourly["ds"] < BASELINE_END + pd.Timedelta(days=1))]
    t = b.groupby("ds")["y"].sum()
    hm = t.groupby([t.index.dayofweek, t.index.hour]).mean().unstack() / 1e3
    hm.index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    fig, ax = plt.subplots(figsize=(11.5, 3.6))
    sns.heatmap(hm, cmap=SEQ, ax=ax, linewidths=0.6, linecolor="white",
                cbar_kws={"label": "Mean reviews per hour (thousands)"})
    ax.grid(False)
    ax.set_xlabel("Hour of day (timestamp as given; time zone not documented)"); ax.set_ylabel("")
    ax.set_title("Fig 4. When reviews are written: baseline weekly rhythm (all series combined)")
    return _save(fig, "fig04_hour_by_weekday_heatmap.png")


def fig05_aggregate_index(daily, res):
    total = daily.groupby("date")["y"].sum()
    idx = 100 * total / res["baseline_daily_total"]
    fig, ax = plt.subplots(figsize=(11.5, 4.4))
    ax.plot(idx.index, idx.values, color="#9dc8f7", lw=1, label="Daily")
    ax.plot(idx.index, idx.rolling(7, center=True).mean(), color=BLUE, lw=2.2, label="7-day mean")
    ax.axhline(100, color=TEXT2, lw=1, ls=":")
    ax.axvspan(GOOGLE_PAUSE_DATE, GOOGLE_RESTORED, color="#fde2d4", zorder=0)
    ax.text(GOOGLE_PAUSE_DATE + pd.Timedelta(days=3), 0.30, "Google local-review\npublishing paused /\ngradually restored\n(trade-press reports)",
            transform=ax.get_xaxis_transform(), fontsize=8.5, color="#a3461a")
    _vline(ax, INTERVENTION_DATE, "13 Mar")
    ax.set_ylabel("Total activity, % of baseline"); ax.set_ylim(0)
    ax.set_title("Fig 5. Aggregate review activity indexed to the Jan-Feb 2020 baseline")
    _subtitle(ax, "Sum of all 235 series; 100 = baseline daily mean")
    ax.legend(loc="lower right"); _date_axis(ax)
    return _save(fig, "fig05_aggregate_index_timeline.png")


def fig06_march_zoom(daily, res):
    total = daily.groupby("date")["y"].sum()
    idx = (100 * total / res["baseline_daily_total"]).loc["2020-02-24":"2020-04-19"]
    fig, ax = plt.subplots(figsize=(11, 4.2))
    cols = [ORANGE if d >= GOOGLE_PAUSE_DATE else (BLUE if d >= INTERVENTION_DATE else "#9dc8f7") for d in idx.index]
    ax.bar(idx.index, idx.values, color=cols, width=0.8)
    ax.axhline(100, color=TEXT2, lw=1, ls=":")
    _vline(ax, INTERVENTION_DATE - pd.Timedelta(hours=12), "13 Mar: US national emergency")
    _vline(ax, GOOGLE_PAUSE_DATE - pd.Timedelta(hours=12), "~20 Mar: Google pause reported", color="#a3461a", y=0.85)
    ax.set_ylabel("Daily total, % of baseline")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_title("Fig 6. The decline began before Google's review pause")
    _subtitle(ax, f"Mean index 2-5 Mar = {res['aggregate_index_2020_03_02_to_05']:.0f}; "
                  f"16-19 Mar = {res['aggregate_index_2020_03_16_to_19']:.0f}; "
                  f"23 Mar-19 Apr = {res['aggregate_index_2020_03_23_to_04_19']:.0f}")
    return _save(fig, "fig06_march2020_two_stage_decline.png")


def fig07_its(daily):
    from analysis import its_fit
    total = daily.groupby("date")["y"].sum()
    r = its_fit(total)
    s = total.loc["2020-01-06":"2020-04-30"]
    X = r.model.exog.copy()
    fitted = np.expm1(r.fittedvalues)
    Xc = X.copy(); names = r.model.exog_names
    Xc[:, names.index("post")] = 0; Xc[:, names.index("time_since")] = 0
    cf = np.expm1(Xc @ r.params.values)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(s.index, s.values / 1e6, color="#9dc8f7", lw=1.5, label="Observed")
    ax.plot(s.index, np.asarray(fitted) / 1e6, color=BLUE, lw=2, label="Segmented regression fit")
    post = s.index >= INTERVENTION_DATE
    ax.plot(s.index[post], cf[post] / 1e6, color=TEXT2, lw=1.6, ls="--", label="Pre-trend extrapolated (no-interruption reference)")
    _vline(ax, INTERVENTION_DATE, "13 Mar")
    ax.set_ylabel("Reviews per day (millions)"); ax.set_ylim(0)
    ax.set_title("Fig 7. Interrupted time-series model of total daily reviews")
    lc = 100 * (np.exp(r.params["post"]) - 1)
    _subtitle(ax, f"Immediate level change = {lc:.0f}% (HAC 95% CI shown in Table: its_aggregate_coefficients.csv)")
    ax.legend(loc="lower left"); ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    return _save(fig, "fig07_interrupted_time_series.png")


# ================================================ COVID metrics ============
def fig08_depth_recovery_hist(m):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    axes[0].hist(m["shock_depth_pct"], bins=np.arange(30, 102, 3), color=BLUE, edgecolor="white")
    axes[0].axvline(80, color=TEXT2, ls="--", lw=1)
    axes[0].text(79.5, 0.95, "severe (>=80%) ", transform=axes[0].get_xaxis_transform(), color=TEXT2, fontsize=9, va="top", ha="right")
    axes[0].set_xlabel("Shock depth: % drop at trough (7-day mean)"); axes[0].set_ylabel("Number of series")
    axes[0].set_title("Fig 8a. How deep was the drop?")
    _subtitle(axes[0], f"Median {m['shock_depth_pct'].median():.0f}%; {int((m['shock_depth_pct'] >= 80).sum())} of {len(m)} series fell >= 80%")
    axes[1].hist(m["recovery_level_SepDec2020"], bins=np.arange(0, 200, 7.5), color=BLUE, edgecolor="white")
    axes[1].axvline(100, color=TEXT2, ls="--", lw=1)
    axes[1].set_xlabel("Mean level Sep-Dec 2020, % of baseline"); axes[1].set_ylabel("Number of series")
    axes[1].set_title("Fig 8b. Where did activity settle?")
    _subtitle(axes[1], f"Median {m['recovery_level_SepDec2020'].median():.0f}%; "
                       f"{(m['recovery_level_SepDec2020'] < 100).mean() * 100:.0f}% of series below baseline")
    fig.tight_layout()
    return _save(fig, "fig08_shock_depth_and_recovery_level.png")


def fig09_trajectory_heatmap(m):
    traj = pd.read_csv(TABLE_DIR / "weekly_log2_index_trajectories.csv", index_col=0)
    order = m.sort_values(["traj_cluster", "shock_depth_pct"]).index
    T = traj.loc[order.astype(str) if traj.index.dtype == object else order]
    fig, ax = plt.subplots(figsize=(12, 6.2))
    im = ax.imshow(T.values, aspect="auto", cmap=DIV, norm=TwoSlopeNorm(0, -5, 2), interpolation="nearest")
    weeks = pd.to_datetime(T.columns)
    ticks = [i for i, w in enumerate(weeks) if w.day <= 7 and w.month in (1, 4, 7, 10)]
    ax.set_xticks(ticks); ax.set_xticklabels([weeks[i].strftime("%b %Y") for i in ticks])
    sizes = m["traj_cluster"].value_counts().sort_index()
    pos = 0
    for c, n in sizes.items():
        ax.axhline(pos - 0.5, color="black", lw=1.2)
        ax.text(-1, pos + n / 2, f"T{c}\n(n={n})", ha="right", va="center", fontsize=9.5, fontweight="bold")
        pos += n
    ax.set_yticks([]); ax.grid(False)
    cb = fig.colorbar(im, ax=ax, pad=0.01)
    cb.set_ticks([-5, -4, -3, -2, -1, 0, 1, 2])
    cb.set_ticklabels(["3%", "6%", "13%", "25%", "50%", "100%", "200%", "400%"])
    cb.set_label("Weekly level, % of own baseline")
    ax.set_title("Fig 9. Every series' weekly trajectory, grouped by trajectory cluster", pad=18)
    _subtitle(ax, "Rows = 235 series sorted by cluster then shock depth; red = below baseline, blue = above")
    return _save(fig, "fig09_trajectory_heatmap_by_cluster.png")


def fig10_cluster_curves(daily, m, col="traj_cluster", prefix="T", fname="fig10_trajectory_cluster_curves.png",
                         title="Fig 10. Median trajectory of each COVID-19 trajectory cluster"):
    d = daily.merge(m[[col]], left_on="unique_id", right_index=True)
    d = d[d["date"] >= BASELINE_START]
    d["smooth"] = d.groupby("unique_id")["index_vs_baseline"].transform(lambda s: s.rolling(7, center=True).mean())
    fig, ax = plt.subplots(figsize=(11.5, 4.4))
    for c, g in d.groupby(col):
        q = g.groupby("date")["smooth"].quantile([.25, .5, .75]).unstack()
        n = g["unique_id"].nunique()
        ax.fill_between(q.index, q[.25], q[.75], color=CLUSTER_COLORS[c], alpha=0.18, lw=0)
        ax.plot(q.index, q[.5], color=CLUSTER_COLORS[c], label=f"{prefix}{c} (n={n}): median, band = IQR")
    ax.axhline(100, color=TEXT2, lw=1, ls=":")
    _vline(ax, INTERVENTION_DATE, "13 Mar")
    ax.set_ylabel("7-day level, % of own baseline"); ax.set_ylim(0, 160)
    ax.set_title(title); ax.legend(loc="lower right"); _date_axis(ax)
    return _save(fig, fname)


def fig11_depth_vs_recovery(m):
    fig, ax = plt.subplots(figsize=(8, 6))
    for c, g in m.groupby("traj_cluster"):
        ax.scatter(g["shock_depth_pct"], g["recovery_level_SepDec2020"], s=34, color=CLUSTER_COLORS[c],
                   edgecolor="white", linewidth=1, label=f"Trajectory cluster T{c} (n={len(g)})")
    ax.axhline(100, color=TEXT2, lw=1, ls=":")
    ax.set_xlabel("Shock depth (% drop at trough)"); ax.set_ylabel("Sep-Dec 2020 level (% of baseline)")
    ax.set_title("Fig 11. Clusters separate on recovery more than on depth")
    ax.legend(loc="upper left")
    return _save(fig, "fig11_depth_vs_recovery_scatter.png")


def fig12_k_selection():
    k = pd.read_csv(TABLE_DIR / "cluster_k_selection.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=False)
    for ax, (rep, g), title in zip(axes, k.groupby("representation", sort=False),
                                   ["Trajectory representation", "Baseline-rhythm representation"]):
        ax.plot(g["k"], g["silhouette"], color=BLUE, marker="o", ms=8)
        best = g.loc[g["silhouette"].idxmax()]
        ax.scatter([best["k"]], [best["silhouette"]], s=160, facecolor="none", edgecolor=ORANGE, lw=2, zorder=5)
        ax.set_xlabel("Number of clusters k"); ax.set_ylabel("Mean silhouette")
        ax.set_title(title, fontsize=11.5)
    fig.suptitle("Fig 12. Choosing k: silhouette is highest at k = 2 for both representations",
                 x=0.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return _save(fig, "fig12_k_selection_silhouette.png")


def fig13_rhythm_profiles(m):
    hcols = [f"h{i}" for i in range(24)]; dcols = [f"d{i}" for i in range(7)]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [2, 1]})
    for c, g in m.groupby("rhythm_cluster"):
        q = g[hcols].quantile([.25, .5, .75])
        axes[0].fill_between(range(24), 100 * q.loc[.25], 100 * q.loc[.75], color=CLUSTER_COLORS[c], alpha=.18, lw=0)
        axes[0].plot(range(24), 100 * q.loc[.5], color=CLUSTER_COLORS[c], label=f"R{c} (n={len(g)})")
    axes[0].set_xticks(range(0, 24, 3)); axes[0].set_xlabel("Hour of day (as recorded)")
    axes[0].set_ylabel("Share of daily reviews (%)"); axes[0].legend()
    axes[0].set_title("Fig 13a. Hour-of-day shape (baseline only)")
    width = 0.38
    for j, (c, g) in enumerate(m.groupby("rhythm_cluster")):
        med = 100 * g[dcols].median()
        axes[1].bar(np.arange(7) + (j - .5) * width, med, width=width - 0.04, color=CLUSTER_COLORS[c], label=f"R{c}")
    axes[1].axhline(100 / 7, color=TEXT2, lw=1, ls=":")
    axes[1].set_xticks(range(7)); axes[1].set_xticklabels(["M", "T", "W", "T", "F", "S", "S"])
    axes[1].set_ylabel("Share of weekly reviews (%)"); axes[1].set_ylim(10)
    axes[1].set_title("Fig 13b. Day-of-week shape")
    fig.tight_layout()
    return _save(fig, "fig13_rhythm_cluster_profiles.png")


def fig14_weekend_vs_depth(m, res):
    fig, ax = plt.subplots(figsize=(8, 6))
    for c, g in m.groupby("rhythm_cluster"):
        ax.scatter(g["weekend_ratio"], g["shock_depth_pct"], s=34, color=CLUSTER_COLORS[c],
                   edgecolor="white", linewidth=1, label=f"Rhythm cluster R{c} (n={len(g)})")
    ax.axvline(1, color=TEXT2, lw=1, ls=":")
    ax.set_xlabel("Baseline weekend / weekday activity ratio"); ax.set_ylabel("Shock depth (% drop)")
    ax.set_title("Fig 14. Weekend-heavy series fell further")
    _subtitle(ax, f"Spearman rho = {res['H3_weekend_ratio_vs_depth_rho']:.2f} (FDR-adjusted p < 0.001); association, not causation")
    ax.legend(loc="lower right")
    return _save(fig, "fig14_weekend_ratio_vs_shock_depth.png")


def fig15_crosstab(m, res):
    ct = pd.crosstab(m["traj_cluster"], m["rhythm_cluster"])
    ct.index = [f"T{i}" for i in ct.index]; ct.columns = [f"R{i}" for i in ct.columns]
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    sns.heatmap(ct, annot=True, fmt="d", cmap=SEQ, cbar=False, ax=ax, linewidths=2, linecolor="white",
                annot_kws={"fontsize": 14})
    ax.grid(False)
    ax.set_xlabel("Pre-pandemic rhythm cluster"); ax.set_ylabel("COVID-19 trajectory cluster")
    ax.set_title("Fig 15. How the two clusterings overlap")
    _subtitle(ax, f"Cramer's V = {res['compare_cramers_v']:.2f}, permutation p = {res['compare_chi2_perm_p']:.4f}")
    return _save(fig, "fig15_crosstab_trajectory_vs_rhythm.png")


def fig16_depth_by_rhythm(m, res):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    for ax, ycol, lab in zip(axes, ["shock_depth_pct", "recovery_level_SepDec2020"],
                             ["Shock depth (% drop)", "Sep-Dec 2020 level (% of baseline)"]):
        sns.boxplot(data=m, x="rhythm_cluster", y=ycol, hue="rhythm_cluster", palette=CLUSTER_COLORS,
                    ax=ax, width=.5, fliersize=0, linewidth=1, legend=False, boxprops=dict(alpha=.35))
        sns.stripplot(data=m, x="rhythm_cluster", y=ycol, hue="rhythm_cluster", palette=CLUSTER_COLORS,
                      ax=ax, size=3.5, jitter=.18, legend=False)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["R1 weekend-heavy", "R2 weekday-heavy"])
        ax.set_xlabel(""); ax.set_ylabel(lab)
    axes[0].set_title("Fig 16a. Shock depth by rhythm cluster")
    _subtitle(axes[0], f"Kruskal-Wallis H = {res['H3_kruskal_H']:.1f}, p < 0.001")
    axes[1].set_title("Fig 16b. Recovery level by rhythm cluster")
    fig.tight_layout()
    return _save(fig, "fig16_depth_recovery_by_rhythm_cluster.png")


def fig17_ml(res):
    r = pd.DataFrame(res["ml_results"])
    fi = pd.read_csv(TABLE_DIR / "ml_rf_feature_importance.csv", index_col=0)["importance"].head(10)
    names = {f"d{i}": f"{d} share" for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])}
    names.update({f"h{i}": f"hour {i:02d} share" for i in range(24)})
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    axes[0].barh(r["model"], r["roc_auc_mean"], xerr=r["roc_auc_sd"], color=[TEXT2, BLUE, BLUE],
                 height=.55, error_kw=dict(ecolor=TEXT, lw=1, capsize=3))
    for i, v in enumerate(r["roc_auc_mean"]):
        axes[0].text(1.04, i, f"{v:.2f}", va="center", fontsize=10)
    axes[0].set_xlim(0, 1.15); axes[0].set_xlabel("ROC AUC (5-fold CV x 10 repeats, mean +/- SD)")
    axes[0].set_title("Fig 17a. Predicting a severe shock")
    _subtitle(axes[0], "Inputs: baseline (Jan-Feb 2020) rhythm shares only")
    axes[0].invert_yaxis(); axes[0].grid(axis="y", visible=False)
    axes[1].barh([names[i] for i in fi.index], fi.values, color=BLUE, height=.6)
    axes[1].invert_yaxis(); axes[1].set_xlabel("Random-forest importance (descriptive)")
    axes[1].set_title("Fig 17b. Most informative features"); axes[1].grid(axis="y", visible=False)
    fig.tight_layout(w_pad=4)
    return _save(fig, "fig17_ml_severe_shock_prediction.png")


def fig18_correlation_heatmap(m):
    cols = {"log10_baseline_volume": "Baseline volume (log)", "weekend_ratio": "Weekend ratio",
            "share_hours_12_17": "Share 12-17h", "share_hours_00_05": "Share 00-05h",
            "hour_amplitude_ratio": "Hourly amplitude", "baseline_daily_cv": "Baseline daily CV",
            "prepause_ratio": "Pre-pause ratio", "shock_depth_pct": "Shock depth",
            "recovery_level_SepDec2020": "Level Sep-Dec 2020", "level_JanApr2021": "Level Jan-Apr 2021"}
    c = m[list(cols)].rename(columns=cols).corr(method="spearman")
    mask = np.triu(np.ones_like(c, dtype=bool), k=1)
    fig, ax = plt.subplots(figsize=(8.8, 7))
    sns.heatmap(c, mask=mask, cmap=DIV.reversed().reversed(), vmin=-1, vmax=1, center=0, annot=True, fmt=".2f",
                annot_kws={"fontsize": 8.5}, linewidths=1, linecolor="white", ax=ax,
                cbar_kws={"label": "Spearman rho", "shrink": .8})
    ax.grid(False)
    ax.set_title("Fig 18. Spearman correlations: baseline features vs COVID-19 outcomes")
    return _save(fig, "fig18_spearman_correlation_heatmap.png")


def fig19_pairplot(m):
    p = m[["shock_depth_pct", "recovery_level_SepDec2020", "weekend_ratio", "log10_baseline_volume", "traj_cluster"]].copy()
    p.columns = ["Shock depth", "Level Sep-Dec 2020", "Weekend ratio", "Baseline volume (log10)", "cluster"]
    p["cluster"] = p["cluster"].map(lambda c: f"T{c}")
    g = sns.pairplot(p, hue="cluster", palette={"T1": BLUE, "T2": ORANGE}, corner=True,
                     plot_kws=dict(s=18, edgecolor="white", linewidth=.6), diag_kws=dict(fill=True, alpha=.3))
    g.figure.suptitle("Fig 19. Pair plot of key series-level metrics by trajectory cluster",
                      x=0.02, ha="left", fontweight="bold", y=1.02)
    return _save(g.figure, "fig19_pairplot_key_metrics.png")


def run():
    hourly, daily, m, res = load()
    paths = [
        fig01_weekly_totals(hourly), fig02_distributions(hourly, m), fig03_monthly_boxplot(daily),
        fig04_hour_dow_heatmap(hourly), fig05_aggregate_index(daily, res), fig06_march_zoom(daily, res),
        fig07_its(daily), fig08_depth_recovery_hist(m), fig09_trajectory_heatmap(m),
        fig10_cluster_curves(daily, m), fig11_depth_vs_recovery(m), fig12_k_selection(),
        fig13_rhythm_profiles(m), fig14_weekend_vs_depth(m, res), fig15_crosstab(m, res),
        fig16_depth_by_rhythm(m, res), fig17_ml(res), fig18_correlation_heatmap(m), fig19_pairplot(m),
        fig10_cluster_curves(daily, m, col="rhythm_cluster", prefix="R",
                             fname="fig20_rhythm_cluster_covid_curves.png",
                             title="Fig 20. COVID-19 trajectory of the two pre-pandemic rhythm clusters"),
    ]
    return paths


if __name__ == "__main__":
    for p in run():
        print(p)
