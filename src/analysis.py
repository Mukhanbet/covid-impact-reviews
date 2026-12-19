"""
analysis.py
===========
Steps 5-7 of the pipeline: COVID-19 impact & recovery metrics, time-series
clustering, hypothesis tests and a small cross-validated predictive check.

Design principles
  * All numbers are computed from data/processed/* (never typed by hand).
  * Two clusterings are built from DIFFERENT, NON-OVERLAPPING information:
      - Trajectory clusters: shape of the weekly series Jan-2020 .. Apr-2021
        relative to each series' own baseline (what happened during COVID-19).
      - Rhythm clusters: 24-hour and 7-day activity profiles measured ONLY in the
        pre-pandemic baseline (Jan-Feb 2020).
    Because rhythm clusters use no pandemic-period data, comparing them with
    COVID-19 response is not circular, and the predictive check has no leakage.
  * Results are associations. There is no control group, no prior-year data for
    seasonality, and a known platform confounder (Google's review-publishing
    pause, ~20 Mar - early Jun 2020). Nothing here is interpreted as causal proof.

Run:  python src/analysis.py   (after src/data_cleaning.py)
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import (silhouette_score, calinski_harabasz_score,
                             davies_bouldin_score, adjusted_rand_score,
                             normalized_mutual_info_score)
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import (RepeatedStratifiedKFold, cross_validate,
                                     permutation_test_score, StratifiedKFold)
import diptest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_cleaning import (PROC_DIR, TABLE_DIR, BASELINE_START, BASELINE_END,
                           INTERVENTION_DATE, GOOGLE_PAUSE_DATE, TROUGH_SEARCH,
                           RECOVERY_WINDOW)

SEED = 42
SEVERE_DEPTH = 80.0       # "severe" shock = trough below 20% of baseline
K_RANGE = range(2, 9)


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------
def load_daily() -> pd.DataFrame:
    d = pd.read_csv(PROC_DIR / "reviews_daily_clean.csv", parse_dates=["date"])
    return d


def load_hourly_window() -> pd.DataFrame:
    h = pd.read_parquet(PROC_DIR / "reviews_hourly_clean.parquet")
    return h[h["in_analysis_window"]]


# ----------------------------------------------------------------------------
# 1. COVID-19 impact and recovery metrics (one row per series)
# ----------------------------------------------------------------------------
def covid_metrics(daily: pd.DataFrame) -> pd.DataFrame:
    wide = daily.pivot(index="date", columns="unique_id", values="index_vs_baseline")
    raw = daily.pivot(index="date", columns="unique_id", values="y")
    roll = wide.rolling(7, center=True, min_periods=7).mean()     # 7-day smoothing

    m = pd.DataFrame(index=wide.columns)
    m.index.name = "unique_id"
    base_mask = (raw.index >= BASELINE_START) & (raw.index <= BASELINE_END)
    m["baseline_daily_mean"] = raw[base_mask].mean()

    # Stage 1: early decline BEFORE Google's reported review pause (Mon 16 - Thu 19 Mar),
    # compared with baseline Mon-Thu days (same weekdays -> no weekday bias).
    base_mt = raw[base_mask & (raw.index.dayofweek <= 3)].mean()
    pre_pause = raw.loc["2020-03-16":"2020-03-19"].mean()
    m["prepause_ratio"] = pre_pause / base_mt
    # Last pre-pandemic-response week for reference (Mon 2 - Thu 5 Mar)
    m["early_march_ratio"] = raw.loc["2020-03-02":"2020-03-05"].mean() / base_mt

    # Stage 2: trough of the 7-day mean in Mar-Jun 2020
    tr = roll.loc[TROUGH_SEARCH[0]:TROUGH_SEARCH[1]]
    m["trough_index"] = tr.min()
    m["trough_date"] = tr.idxmin()
    m["shock_depth_pct"] = 100 - m["trough_index"]

    # Recovery: first date after the trough when 7-day mean >= 90% of baseline
    rec_dates, censored = [], []
    for uid in wide.columns:
        after = roll.loc[m.at[uid, "trough_date"]:, uid].dropna()
        hit = after[after >= 90]
        if len(hit):
            rec_dates.append(hit.index[0]); censored.append(False)
        else:
            rec_dates.append(after.index[-1]); censored.append(True)
    m["recovery90_date"] = rec_dates
    m["recovery90_censored"] = censored
    m["days_trough_to_recovery90"] = (m["recovery90_date"] - m["trough_date"]).dt.days

    m["recovery_level_SepDec2020"] = wide.loc[RECOVERY_WINDOW[0]:RECOVERY_WINDOW[1]].mean()
    m["level_JanApr2021"] = wide.loc["2021-01-01":].mean()
    m["severe_shock"] = m["shock_depth_pct"] >= SEVERE_DEPTH
    return m


# ----------------------------------------------------------------------------
# 2. Pre-pandemic rhythm features (baseline period only)
# ----------------------------------------------------------------------------
def rhythm_features(hourly: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    b = hourly[(hourly["ds"] >= BASELINE_START) &
               (hourly["ds"] < BASELINE_END + pd.Timedelta(days=1))].copy()
    b["hour"] = b["ds"].dt.hour
    b["dow"] = b["ds"].dt.dayofweek
    hp = b.pivot_table(index="unique_id", columns="hour", values="y", aggfunc="mean")
    hp = hp.div(hp.sum(axis=1), axis=0)                     # 24-hour shape (shares)
    dp = b.pivot_table(index="unique_id", columns="dow", values="y", aggfunc="mean")
    dp = dp.div(dp.sum(axis=1), axis=0)                     # 7-day shape (shares)
    profiles = pd.concat([hp.add_prefix("h"), dp.add_prefix("d")], axis=1)

    s = pd.DataFrame(index=hp.index)
    s["peak_hour"] = hp.idxmax(axis=1)
    s["trough_hour"] = hp.idxmin(axis=1)
    s["hour_amplitude_ratio"] = hp.max(axis=1) / hp.min(axis=1).replace(0, np.nan)
    s["share_hours_00_05"] = hp[[0, 1, 2, 3, 4, 5]].sum(axis=1)
    s["share_hours_12_17"] = hp[[12, 13, 14, 15, 16, 17]].sum(axis=1)
    s["weekend_ratio"] = dp[[5, 6]].mean(axis=1) / dp[[0, 1, 2, 3, 4]].mean(axis=1)
    daily_b = b.groupby(["unique_id", b["ds"].dt.normalize()])["y"].sum()
    s["baseline_daily_cv"] = daily_b.groupby(level=0).std() / daily_b.groupby(level=0).mean()
    s["log10_baseline_volume"] = np.log10(daily_b.groupby(level=0).mean())
    return profiles, s


# ----------------------------------------------------------------------------
# 3. Clustering helpers
# ----------------------------------------------------------------------------
def weekly_trajectories(daily: pd.DataFrame) -> pd.DataFrame:
    """log2(weekly mean / baseline mean): 0 = normal, -1 = half, -3 = 1/8 ..."""
    d = daily[daily["date"] >= BASELINE_START]
    w = (d.set_index("date").groupby("unique_id")["index_vs_baseline"]
           .resample("W-SUN").mean().unstack(level=0))
    w = w[w.index <= d["date"].max()]
    return np.log2(w.clip(lower=1) / 100).T          # rows = series, cols = weeks


def choose_k(X: np.ndarray, label: str) -> pd.DataFrame:
    rows = []
    for k in K_RANGE:
        km = KMeans(n_clusters=k, n_init=50, random_state=SEED).fit(X)
        rows.append({"representation": label, "k": k,
                     "silhouette": silhouette_score(X, km.labels_),
                     "calinski_harabasz": calinski_harabasz_score(X, km.labels_),
                     "davies_bouldin": davies_bouldin_score(X, km.labels_),
                     "inertia": km.inertia_,
                     "min_cluster_size": int(np.bincount(km.labels_).min())})
    return pd.DataFrame(rows)


def relabel_by(labels: np.ndarray, score: pd.Series) -> np.ndarray:
    """Renumber clusters so that cluster 1 has the highest mean `score` (stable naming)."""
    order = pd.Series(score.values).groupby(labels).mean().sort_values(ascending=False).index
    mapping = {old: new + 1 for new, old in enumerate(order)}
    return np.array([mapping[l] for l in labels])


def cluster(X: np.ndarray, k: int):
    km = KMeans(n_clusters=k, n_init=50, random_state=SEED).fit(X)
    ward = AgglomerativeClustering(n_clusters=k, linkage="ward").fit(X)
    return km.labels_, ward.labels_


def bootstrap_stability(X: np.ndarray, k: int, ref: np.ndarray, n: int = 100) -> np.ndarray:
    """ARI between the full-data k-means solution and solutions refit on bootstrap samples."""
    rng = np.random.default_rng(SEED)
    aris = []
    for _ in range(n):
        idx = rng.choice(len(X), len(X), replace=True)
        km = KMeans(n_clusters=k, n_init=10, random_state=int(rng.integers(1e9))).fit(X[idx])
        aris.append(adjusted_rand_score(ref, km.predict(X)))
    return np.array(aris)


def cramers_v(ct: pd.DataFrame) -> float:
    chi2 = stats.chi2_contingency(ct)[0]
    n = ct.values.sum()
    return float(np.sqrt(chi2 / (n * (min(ct.shape) - 1))))


# ----------------------------------------------------------------------------
# 4. Interrupted time series (segmented regression)
# ----------------------------------------------------------------------------
def its_fit(series: pd.Series, start="2020-01-06", end="2020-04-30"):
    """
    log(daily count) = b0 + b1*time + b2*post + b3*time_since + day-of-week dummies.
    post = 1 from INTERVENTION_DATE. HAC (Newey-West, 7 lags) standard errors.
    b2 is the immediate level change on the log scale -> % change = exp(b2)-1.
    """
    s = series.loc[start:end]
    t = np.arange(len(s))
    post = (s.index >= INTERVENTION_DATE).astype(int)
    since = np.where(post == 1, t - t[post.argmax()], 0)
    X = pd.DataFrame({"time": t, "post": post, "time_since": since}, index=s.index)
    X = pd.concat([X, pd.get_dummies(s.index.dayofweek, prefix="dow", drop_first=True)
                   .set_index(s.index).astype(float)], axis=1)
    X = sm.add_constant(X)
    res = sm.OLS(np.log1p(s.values), X).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
    return res


# ----------------------------------------------------------------------------
# Main pipeline
# ----------------------------------------------------------------------------
def run() -> dict:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    daily = load_daily()
    hourly = load_hourly_window()

    # ---------- Descriptive statistics ----------
    desc = (daily.groupby("unique_id")["y"].describe()
            .describe().T.round(2))
    desc.to_csv(TABLE_DIR / "descriptive_stats_daily_per_series.csv")
    total = daily.groupby("date")["y"].sum()
    monthly = (daily.assign(month=daily["date"].dt.to_period("M"))
               .groupby("month")["y"].sum() / daily.groupby(daily["date"].dt.to_period("M"))["date"].nunique())
    base_total = total.loc[BASELINE_START:BASELINE_END].mean()
    mt = pd.DataFrame({"mean_daily_total_reviews": monthly.round(0),
                       "index_vs_baseline": (100 * monthly / base_total).round(1)})
    mt.to_csv(TABLE_DIR / "monthly_totals.csv")
    out["baseline_daily_total"] = float(base_total)
    out["monthly_index"] = {str(k): float(v) for k, v in mt["index_vs_baseline"].items()}

    # ---------- COVID metrics ----------
    m = covid_metrics(daily)
    profiles, rhythm = rhythm_features(hourly)

    # Outlier sensitivity: recompute depth after replacing flagged hours by the series median
    h_all = pd.read_parquet(PROC_DIR / "reviews_hourly_clean.parquet")
    h_all = h_all[h_all["in_analysis_window"]]
    if h_all["outlier_flag"].any():
        med = h_all.groupby("unique_id")["y"].transform("median")
        h_all = h_all.assign(y=np.where(h_all["outlier_flag"], med, h_all["y"]))
        from data_cleaning import daily_aggregate, add_baseline_index
        m_w = covid_metrics(add_baseline_index(daily_aggregate(h_all)))
        out["outlier_sensitivity_depth_spearman"] = float(
            stats.spearmanr(m["shock_depth_pct"], m_w["shock_depth_pct"])[0])
        out["outlier_sensitivity_max_abs_depth_change"] = float(
            (m["shock_depth_pct"] - m_w["shock_depth_pct"]).abs().max())

    # ---------- Aggregate ITS (H1) ----------
    its = its_fit(total)
    b2, ci = its.params["post"], its.conf_int().loc["post"]
    out["H1_its_level_change_pct"] = float(100 * (np.exp(b2) - 1))
    out["H1_its_ci95_pct"] = [float(100 * (np.exp(ci[0]) - 1)), float(100 * (np.exp(ci[1]) - 1))]
    out["H1_its_p"] = float(its.pvalues["post"])
    out["H1_its_slope_change_per_day_pct"] = float(100 * (np.exp(its.params["time_since"]) - 1))
    out["H1_its_slope_change_p"] = float(its.pvalues["time_since"])
    out["H1_its_pre_trend_per_day_pct"] = float(100 * (np.exp(its.params["time"]) - 1))
    out["H1_its_pre_trend_p"] = float(its.pvalues["time"])
    out["H1_its_r2"] = float(its.rsquared)
    pd.DataFrame({"coef": its.params, "se_hac": its.bse, "p": its.pvalues,
                  "ci_low": its.conf_int()[0], "ci_high": its.conf_int()[1]})\
        .to_csv(TABLE_DIR / "its_aggregate_coefficients.csv", float_format="%.4g")

    # Per-series ITS level change with Benjamini-Hochberg FDR
    wide = daily.pivot(index="date", columns="unique_id", values="y")
    rows = []
    for uid in wide.columns:
        r = its_fit(wide[uid])
        rows.append({"unique_id": uid, "level_change_log": r.params["post"],
                     "level_change_pct": 100 * (np.exp(r.params["post"]) - 1),
                     "p": r.pvalues["post"]})
    its_s = pd.DataFrame(rows).set_index("unique_id")
    its_s["p_fdr"] = multipletests(its_s["p"], method="fdr_bh")[1]
    its_s.to_csv(TABLE_DIR / "its_per_series.csv", float_format="%.4g")
    out["its_series_sig_negative_fdr05"] = int(((its_s["p_fdr"] < .05) & (its_s["level_change_log"] < 0)).sum())
    out["its_series_sig_positive_fdr05"] = int(((its_s["p_fdr"] < .05) & (its_s["level_change_log"] > 0)).sum())
    m = m.join(its_s[["level_change_pct", "p_fdr"]].rename(
        columns={"level_change_pct": "its_level_change_pct", "p_fdr": "its_p_fdr"}))

    # ---------- Two-stage decline (H5): before Google's review pause ----------
    lr = np.log(m["prepause_ratio"])
    w = stats.wilcoxon(lr, alternative="less")
    out["H5_prepause_median_ratio"] = float(m["prepause_ratio"].median())
    out["H5_prepause_share_below_1"] = float((m["prepause_ratio"] < 1).mean())
    out["H5_prepause_share_below_0.8"] = float((m["prepause_ratio"] < .8).mean())
    out["H5_wilcoxon_stat"] = float(w.statistic); out["H5_wilcoxon_p"] = float(w.pvalue)
    # placebo: same comparison two weeks earlier (should be ~1 if no pre-trend)
    wp = stats.wilcoxon(np.log(m["early_march_ratio"]))
    out["H5_placebo_early_march_median_ratio"] = float(m["early_march_ratio"].median())
    out["H5_placebo_wilcoxon_p"] = float(wp.pvalue)
    # total aggregate daily index around the pause
    tot_idx = 100 * total / base_total
    out["aggregate_index_2020_03_02_to_05"] = float(tot_idx.loc["2020-03-02":"2020-03-05"].mean())
    out["aggregate_index_2020_03_16_to_19"] = float(tot_idx.loc["2020-03-16":"2020-03-19"].mean())
    out["aggregate_index_2020_03_23_to_04_19"] = float(tot_idx.loc["2020-03-23":"2020-04-19"].mean())

    # ---------- Heterogeneity / bimodality (H2) ----------
    depth = m["shock_depth_pct"].values
    dip, pdip = diptest.diptest(depth)
    out["H2_dip_stat"] = float(dip); out["H2_dip_p"] = float(pdip)
    bics = [GaussianMixture(k, random_state=SEED, n_init=5).fit(depth.reshape(-1, 1)).bic(depth.reshape(-1, 1))
            for k in (1, 2, 3)]
    out["H2_gmm_bic_k1_k2_k3"] = [float(b) for b in bics]
    out["depth_median"] = float(np.median(depth))
    out["depth_q1_q3"] = [float(np.percentile(depth, 25)), float(np.percentile(depth, 75))]
    out["n_severe_depth_ge80"] = int(m["severe_shock"].sum())
    out["n_depth_lt50"] = int((depth < 50).sum())
    out["n_series"] = int(len(m))

    # ---------- Clustering A: COVID trajectories ----------
    traj = weekly_trajectories(daily)
    traj.to_csv(TABLE_DIR / "weekly_log2_index_trajectories.csv")
    XA = traj.values
    kA_tab = choose_k(XA, "trajectory")
    kA = int(kA_tab.loc[kA_tab["silhouette"].idxmax(), "k"])
    labA_km, labA_w = cluster(XA, kA)
    m["traj_cluster"] = relabel_by(labA_km, -m["shock_depth_pct"])  # 1 = mildest shock
    out["kA"] = kA
    out["kA_silhouette"] = float(kA_tab["silhouette"].max())
    out["kA_kmeans_vs_ward_ARI"] = float(adjusted_rand_score(labA_km, labA_w))
    stabA = bootstrap_stability(XA, kA, labA_km)
    out["kA_bootstrap_ARI_mean"] = float(stabA.mean()); out["kA_bootstrap_ARI_p5"] = float(np.percentile(stabA, 5))

    # ---------- Clustering B: pre-pandemic rhythms ----------
    XB = StandardScaler().fit_transform(profiles.loc[m.index].values)
    kB_tab = choose_k(XB, "baseline_rhythm")
    kB = int(kB_tab.loc[kB_tab["silhouette"].idxmax(), "k"])
    labB_km, labB_w = cluster(XB, kB)
    m["rhythm_cluster"] = relabel_by(labB_km, rhythm.loc[m.index, "weekend_ratio"])  # 1 = most weekend-heavy
    out["kB"] = kB
    out["kB_silhouette"] = float(kB_tab["silhouette"].max())
    out["kB_kmeans_vs_ward_ARI"] = float(adjusted_rand_score(labB_km, labB_w))
    stabB = bootstrap_stability(XB, kB, labB_km)
    out["kB_bootstrap_ARI_mean"] = float(stabB.mean()); out["kB_bootstrap_ARI_p5"] = float(np.percentile(stabB, 5))
    pd.concat([kA_tab, kB_tab]).round(4).to_csv(TABLE_DIR / "cluster_k_selection.csv", index=False)

    # ---------- Compare the two clusterings ----------
    ct = pd.crosstab(m["traj_cluster"], m["rhythm_cluster"])
    ct.to_csv(TABLE_DIR / "crosstab_trajectory_vs_rhythm.csv")
    chi = stats.chi2_contingency(ct)
    out["compare_ARI"] = float(adjusted_rand_score(m["traj_cluster"], m["rhythm_cluster"]))
    out["compare_NMI"] = float(normalized_mutual_info_score(m["traj_cluster"], m["rhythm_cluster"]))
    out["compare_chi2"] = float(chi[0]); out["compare_chi2_p"] = float(chi[1]); out["compare_chi2_dof"] = int(chi[2])
    out["compare_min_expected"] = float(chi[3].min())
    out["compare_cramers_v"] = cramers_v(ct)
    # Fisher-Freeman-Halton is not in scipy; use Monte-Carlo permutation of chi2 as check
    rng = np.random.default_rng(SEED); obs = chi[0]; perm = []
    a, bb = m["traj_cluster"].values, m["rhythm_cluster"].values
    for _ in range(5000):
        perm.append(stats.chi2_contingency(pd.crosstab(a, rng.permutation(bb)))[0])
    out["compare_chi2_perm_p"] = float((np.sum(np.array(perm) >= obs) + 1) / 5001)

    # ---------- H3: pre-pandemic rhythm vs shock depth ----------
    full = m.join(rhythm)
    groups = [g["shock_depth_pct"].values for _, g in full.groupby("rhythm_cluster")]
    kw = stats.kruskal(*groups)
    out["H3_kruskal_H"] = float(kw.statistic); out["H3_kruskal_p"] = float(kw.pvalue)
    out["H3_epsilon_squared"] = float(kw.statistic / (len(full) - 1))
    corr_rows = []
    for f in ["weekend_ratio", "share_hours_00_05", "share_hours_12_17", "hour_amplitude_ratio",
              "baseline_daily_cv", "log10_baseline_volume"]:   # peak_hour omitted: circular variable
        for target in ["shock_depth_pct", "recovery_level_SepDec2020"]:
            r, p = stats.spearmanr(full[f], full[target])
            corr_rows.append({"feature": f, "outcome": target, "spearman_rho": r, "p": p})
    cr = pd.DataFrame(corr_rows)
    cr["p_fdr"] = multipletests(cr["p"], method="fdr_bh")[1]
    cr["spearman_rho"] = cr["spearman_rho"].round(4)
    cr.to_csv(TABLE_DIR / "spearman_rhythm_vs_covid.csv", index=False, float_format="%.4g")
    wr = cr[(cr.feature == "weekend_ratio") & (cr.outcome == "shock_depth_pct")].iloc[0]
    out["H3_weekend_ratio_vs_depth_rho"] = float(wr.spearman_rho); out["H3_weekend_ratio_vs_depth_p_fdr"] = float(wr.p_fdr)
    vol = cr[(cr.feature == "log10_baseline_volume") & (cr.outcome == "shock_depth_pct")].iloc[0]
    out["volume_vs_depth_rho"] = float(vol.spearman_rho); out["volume_vs_depth_p_fdr"] = float(vol.p_fdr)

    # ---------- H4: incomplete recovery ----------
    rl = np.log(m["recovery_level_SepDec2020"] / 100)
    w4 = stats.wilcoxon(rl, alternative="less")
    out["H4_recovery_median_index"] = float(m["recovery_level_SepDec2020"].median())
    out["H4_share_below_100"] = float((m["recovery_level_SepDec2020"] < 100).mean())
    out["H4_share_below_90"] = float((m["recovery_level_SepDec2020"] < 90).mean())
    out["H4_wilcoxon_p"] = float(w4.pvalue)
    out["level_JanApr2021_median"] = float(m["level_JanApr2021"].median())
    out["recovery90_reached_n"] = int((~m["recovery90_censored"]).sum())
    out["recovery90_median_days_if_reached"] = float(
        m.loc[~m["recovery90_censored"], "days_trough_to_recovery90"].median())
    out["trough_date_median"] = str(m["trough_date"].median().date())

    # ---------- Cluster profiles ----------
    def prof(col):
        g = full.groupby(col)
        p = pd.DataFrame({
            "n_series": g.size(),
            "median_baseline_daily_reviews": g["baseline_daily_mean"].median().round(0),
            "median_prepause_ratio": g["prepause_ratio"].median().round(3),
            "median_shock_depth_pct": g["shock_depth_pct"].median().round(1),
            "median_trough_date": g["trough_date"].apply(lambda s: s.sort_values().iloc[len(s) // 2].date()),
            "share_recovered_90": g["recovery90_censored"].apply(lambda s: round(1 - s.mean(), 3)),
            "median_recovery_level_SepDec2020": g["recovery_level_SepDec2020"].median().round(1),
            "median_level_JanApr2021": g["level_JanApr2021"].median().round(1),
            "median_weekend_ratio": g["weekend_ratio"].median().round(3),
            "median_peak_hour": g["peak_hour"].median(),
            "median_share_hours_12_17": g["share_hours_12_17"].median().round(3),
        })
        return p
    pa, pb = prof("traj_cluster"), prof("rhythm_cluster")
    pa.to_csv(TABLE_DIR / "trajectory_cluster_profiles.csv")
    pb.to_csv(TABLE_DIR / "rhythm_cluster_profiles.csv")
    out["traj_cluster_profiles"] = json.loads(pa.astype(str).to_json(orient="index"))
    out["rhythm_cluster_profiles"] = json.loads(pb.astype(str).to_json(orient="index"))

    # ---------- Predictive check (ML): can baseline rhythm predict a severe shock? ----------
    X = profiles.loc[m.index].values
    y = m["severe_shock"].astype(int).values
    out["ml_class_balance_severe_share"] = float(y.mean())
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED)
    models = {
        "Majority-class baseline": DummyClassifier(strategy="most_frequent"),
        "Logistic regression (L2)": make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000, class_weight="balanced")),
        "Random forest": RandomForestClassifier(n_estimators=500, min_samples_leaf=3, class_weight="balanced", random_state=SEED),
    }
    mrows = []
    for name, mdl in models.items():
        r = cross_validate(mdl, X, y, cv=cv, scoring=["roc_auc", "balanced_accuracy", "f1"])
        mrows.append({"model": name,
                      "roc_auc_mean": r["test_roc_auc"].mean(), "roc_auc_sd": r["test_roc_auc"].std(),
                      "balanced_acc_mean": r["test_balanced_accuracy"].mean(),
                      "balanced_acc_sd": r["test_balanced_accuracy"].std(),
                      "f1_mean": r["test_f1"].mean(), "f1_sd": r["test_f1"].std()})
    mres = pd.DataFrame(mrows).round(4)
    mres.to_csv(TABLE_DIR / "ml_severe_shock_cv_results.csv", index=False)
    out["ml_results"] = json.loads(mres.to_json(orient="records"))
    score, _, pval = permutation_test_score(models["Logistic regression (L2)"], X, y,
                                            cv=StratifiedKFold(5, shuffle=True, random_state=SEED),
                                            scoring="roc_auc", n_permutations=500, random_state=SEED)
    out["ml_logreg_perm_auc"] = float(score); out["ml_logreg_perm_p"] = float(pval)
    # Feature importance (random forest fit on all data, descriptive only)
    rf = models["Random forest"].fit(X, y)
    fi = pd.Series(rf.feature_importances_, index=profiles.columns).sort_values(ascending=False)
    fi.round(4).to_csv(TABLE_DIR / "ml_rf_feature_importance.csv", header=["importance"])
    out["ml_top_features"] = fi.head(6).round(4).to_dict()

    # ---------- Save series-level master table ----------
    full = full.join(profiles)
    full.to_csv(TABLE_DIR / "series_level_metrics.csv")
    hyp = pd.DataFrame([
        ["H1", "Aggregate review activity dropped at the onset of the pandemic response (ITS level change < 0)",
         "Segmented regression, HAC SE", f"{out['H1_its_level_change_pct']:.1f}%", out["H1_its_p"]],
        ["H2", "Shock depth is heterogeneous / multimodal across series",
         "Hartigan dip test", f"D={out['H2_dip_stat']:.3f}", out["H2_dip_p"]],
        ["H3", "Pre-pandemic rhythm clusters differ in shock depth",
         "Kruskal-Wallis", f"H={out['H3_kruskal_H']:.1f}", out["H3_kruskal_p"]],
        ["H3b", "Weekend ratio (baseline) correlates with shock depth",
         "Spearman (FDR)", f"rho={out['H3_weekend_ratio_vs_depth_rho']:.2f}", out["H3_weekend_ratio_vs_depth_p_fdr"]],
        ["H4", "Activity in Sep-Dec 2020 remained below baseline",
         "Wilcoxon signed-rank (one-sided)", f"median index={out['H4_recovery_median_index']:.1f}", out["H4_wilcoxon_p"]],
        ["H5", "Activity had already fallen before Google's review pause (16-19 Mar vs baseline)",
         "Wilcoxon signed-rank (one-sided)", f"median ratio={out['H5_prepause_median_ratio']:.3f}", out["H5_wilcoxon_p"]],
        ["C1", "Trajectory clusters are associated with rhythm clusters",
         "Chi-square (permutation p)", f"V={out['compare_cramers_v']:.2f}", out["compare_chi2_perm_p"]],
    ], columns=["id", "hypothesis", "test", "effect", "p_value"])
    hyp["p_value"] = hyp["p_value"].map(lambda p: f"{p:.2e}" if p < 1e-3 else f"{p:.4f}")
    hyp.to_csv(TABLE_DIR / "hypothesis_tests_summary.csv", index=False)

    with open(TABLE_DIR / "key_results.json", "w") as f:
        json.dump(out, f, indent=2, default=str)
    return out


if __name__ == "__main__":
    res = run()
    for k, v in res.items():
        print(f"{k}: {v}")
