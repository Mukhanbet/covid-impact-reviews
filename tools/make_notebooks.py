"""Builds the four project notebooks (they are then executed with nbconvert)."""
import nbformat as nbf
from pathlib import Path

NB = Path("/home/claude/research_project/notebooks")
SETUP = """import sys, json
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT / 'src'))
import pandas as pd, numpy as np
from IPython.display import Image, display
pd.set_option('display.width', 160); pd.set_option('display.max_columns', 30)
FIG = ROOT / 'results' / 'figures'; TAB = ROOT / 'results' / 'tables'
def show(name, width=900): display(Image(filename=str(FIG / name), width=width))"""


def nb(cells):
    n = nbf.v4.new_notebook()
    n.cells = [nbf.v4.new_markdown_cell(c[1]) if c[0] == "md" else nbf.v4.new_code_cell(c[1]) for c in cells]
    n.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return n


nb1 = nb([
    ("md", "# 01 · Dataset understanding (Phase 1)\n**Project:** COVID-19 Impact on Online Review Activity: Time-Series Analysis and Clustering\n\nThis notebook inspects the **original** file without changing it."),
    ("code", SETUP),
    ("code", "raw = pd.read_csv(ROOT / 'data/original/y_amazon-google-large.csv')\nprint(raw.shape)\nraw.head()"),
    ("md", "## Columns\n| Column | Meaning |\n|---|---|\n| `Unnamed: 0` | leftover row index; not continuous, so it carries no information |\n| `ds` | start of the hour (stored as text) |\n| `y` | number of reviews in that hour (stored as float, but every value is a whole number) |\n| `unique_id` | anonymous category ID (Amazon product category or Google location category; **the mapping is not published**) |\n\nThe target for analysis is `y`, a count time series per `unique_id`."),
    ("code", "raw.dtypes"),
    ("code", "from data_cleaning import quality_report\nrep = quality_report(raw)\npd.Series(rep, dtype=object)"),
    ("md", "## Interpretation\n* **No missing values and no duplicates**: verified, not assumed.\n* 235 series × 13,000 hours with a perfect 1-hour step, so the panel is complete and aligned.\n* IDs run from 0 to 238; IDs 11, 13, 21 and 29 are absent (removed upstream; not an error in this file).\n* `y` is strongly right-skewed (median 79, max 19,523), so log scales and robust statistics are needed.\n* 0.5% of hours are zero; the longest run of zeros is 25 hours.\n\n**Кратко (RU):** данные полные, без пропусков и дубликатов; 235 почасовых рядов. Распределение сильно скошено, поэтому используем логарифмическую шкалу и робастные методы."),
    ("code", "raw['ds'] = pd.to_datetime(raw['ds'])\nw = raw.set_index('ds')['y'].resample('W-SUN').sum()\nw.tail(14)"),
    ("md", "The weekly totals fall without interruption for the last ~11 weeks of the file. A steady decline right up to the end of a scraped dataset usually means data collection was cut off (recent reviews not yet captured), so this period is handled in cleaning."),
    ("md", "## What the dataset can be used to investigate\n* Shock and recovery of online activity during COVID-19 (this project)\n* Daily and weekly rhythms of review writing\n* Time-series clustering of categories\n* Forecasting and calibration (the original authors' use [2])\n\n**Not possible:** sentiment or text analysis (no text), Amazon-vs-Google comparisons (no labels)."),
])

nb2 = nb([
    ("md", "# 02 · Data cleaning and preprocessing (Phase 2)\nAll logic lives in `src/data_cleaning.py`; this notebook runs it and checks the output. The original file is never overwritten."),
    ("code", SETUP),
    ("code", "import data_cleaning as dc\nrep = dc.run()\npd.Series(rep, dtype=object)"),
    ("md", "## Steps and reasons\n| Step | What | Why |\n|---|---|---|\n| 1 | Drop `Unnamed: 0` | Row index with gaps; no meaning |\n| 2 | `ds` → datetime; `y` → int32; `unique_id` → int16 | Correct types; `y` verified to be whole numbers |\n| 3 | Missing values / duplicates | **None found**, so nothing is imputed or deleted |\n| 4 | Truncation rule | Walk back from the end while each week is lower than the week before; data after **2021-04-11** are flagged `in_analysis_window = False` (13.8% of rows) and excluded from analysis but **kept** in the file |\n| 5 | Outliers | Robust z-score (median/MAD) of log1p(y) vs a 1-week rolling median, threshold 6 → 31 hours flagged, **not deleted** (spikes can be real). A sensitivity test in `analysis.py` shows they do not change the results |\n| 6 | Partial first day | 2020-01-01 starts at 08:00, so it is excluded from daily sums |\n| 7 | Normalisation | Each series ÷ its own Jan–Feb 2020 mean (index, 100 = normal), because series differ about 475× in size |\n| 8 | Encoding | Not needed: `unique_id` is an identifier, never a model input |\n| 9 | Class imbalance | Relevant only to the classifier (72% 'severe'); handled with stratified CV, class weights and balanced accuracy |\n| 10 | Leakage | Classifier inputs come only from the **baseline** period; outcomes come only from **after** it |"),
    ("code", "h = pd.read_parquet(ROOT / 'data/processed/reviews_hourly_clean.parquet')\nprint(h.dtypes); print(h.shape)\nh[h.outlier_flag].head(10)"),
    ("code", "d = pd.read_csv(ROOT / 'data/processed/reviews_daily_clean.csv', parse_dates=['date'])\nprint(d.shape, d.date.min().date(), d.date.max().date())\nd.head()"),
    ("md", "**Кратко (RU):** исходный файл не изменяется. Типы исправлены, пропусков и дубликатов нет. Конец файла (после 11.04.2021) помечен и исключён из анализа как артефакт сбора данных. Выбросы помечены, но не удалены. Каждый ряд нормирован к собственному уровню января–февраля 2020."),
])

nb3 = nb([
    ("md", "# 03 · Exploratory data analysis (Phases 3–4)\nFigures are produced by `src/visualization.py` from the real data."),
    ("code", SETUP + "\nimport visualization as viz\npaths = viz.run(); len(paths)"),
    ("code", "show('fig01_weekly_total_reviews.png')"),
    ("md", "**Fig 1.** Total weekly reviews fell from about 12 million to under 2 million per week in late March 2020, recovered to about 7–8 million by June, and rose again in spring 2021. The shaded tail is the excluded end-of-file decline."),
    ("code", "show('fig02_distributions.png')"),
    ("md", "**Fig 2.** Hourly counts and series sizes are both heavily right-skewed, which is why the analysis uses log scales, ranks and per-series normalisation."),
    ("code", "show('fig03_monthly_index_boxplot.png')"),
    ("md", "**Fig 3.** In April 2020 the median series ran at about 13% of its own baseline. From July 2020 to February 2021 the median stayed at roughly 70–75%, but the spread across series is wide: some series exceeded 100%, others stayed near 10%."),
    ("code", "show('fig04_hour_by_weekday_heatmap.png')"),
    ("md", "**Fig 4.** Activity follows a strong daily cycle (low around 08–10, high around 19–01 in the recorded timestamps) and is higher on weekend evenings. The time zone is not documented, so clock hours are relative."),
    ("code", "show('fig05_aggregate_index_timeline.png'); show('fig06_march2020_two_stage_decline.png')"),
    ("md", "**Figs 5–6.** Total activity was normal on 2–5 March (index ≈ 99), had already fallen to about 36% on 16–19 March, **before** the reported Google pause (~20 March), and then fell to about 17%. The sudden jump in late May falls within the reported period when Google restored reviews, so it may partly reflect platform policy rather than behaviour.\n\n**Unexpected finding:** the step-like jump in the week of 24 May 2020 (about +90% in one week) is unlikely to be purely behavioural."),
    ("code", "show('fig07_interrupted_time_series.png')\npd.read_csv(TAB / 'its_aggregate_coefficients.csv', index_col=0)"),
    ("code", "show('fig08_shock_depth_and_recovery_level.png')"),
    ("code", "show('fig18_spearman_correlation_heatmap.png', 700); show('fig19_pairplot_key_metrics.png', 800)"),
    ("md", "**Figs 18–19.** Series that were weekend-heavy and night-heavy before the pandemic tended to fall further and recover less; afternoon-heavy series did the opposite. Baseline volume is only weakly related.\n\n**Pie charts** were deliberately not used: none of the variables is a meaningful share of a whole.\n\n**Кратко (RU):** сильный суточный и недельный ритм; резкое падение в марте 2020 началось **до** паузы Google; восстановление неполное и очень неоднородное."),
])

nb4 = nb([
    ("md", "# 04 · Research analysis: COVID impact, clustering, hypothesis tests, ML (Phases 5–7)"),
    ("code", SETUP + "\nimport analysis\nres = analysis.run()\nm = pd.read_csv(TAB / 'series_level_metrics.csv', index_col=0)"),
    ("md", "## 1. Hypothesis tests"),
    ("code", "pd.read_csv(TAB / 'hypothesis_tests_summary.csv')"),
    ("code", "{k: res[k] for k in ['H1_its_level_change_pct','H1_its_ci95_pct','its_series_sig_negative_fdr05',\n  'H5_prepause_median_ratio','H5_placebo_early_march_median_ratio','H2_dip_p','H2_gmm_bic_k1_k2_k3',\n  'H4_recovery_median_index','H4_share_below_100','recovery90_reached_n']}"),
    ("md", "* **H1 supported:** level change −74% (95% CI −84% to −58%); all 235 series show a significant drop after FDR correction.\n* **H5 supported:** on 16–19 March the median series was at 39% of its weekday baseline. In the placebo window (2–5 March) it was at 109%, so this was not a pre-existing trend.\n* **H2 not supported** by the dip test (p = 0.88): depth is skewed rather than clearly bimodal. The GMM BIC prefers 2 components, but the robust conclusion is *heterogeneous, not two clean modes in depth*.\n* **H4 supported:** median Sep–Dec 2020 level 72% of baseline; 89% of series below baseline."),
    ("md", "## 2. Trajectory clustering"),
    ("code", "show('fig12_k_selection_silhouette.png'); pd.read_csv(TAB / 'cluster_k_selection.csv')"),
    ("code", "show('fig09_trajectory_heatmap_by_cluster.png'); show('fig10_trajectory_cluster_curves.png'); show('fig11_depth_vs_recovery_scatter.png', 600)\npd.read_csv(TAB / 'trajectory_cluster_profiles.csv')"),
    ("md", "Two trajectory types (silhouette 0.48; k-means vs Ward ARI 0.88; bootstrap ARI 0.96):\n* **T1 \"rebound\" (n = 139):** median trough −81%; 94% regained ≥ 90% of baseline; back to about 98% in Jan–Apr 2021.\n* **T2 \"lasting decline\" (n = 96):** median trough −94%; only 16% regained 90%; stuck around 53–60%.\n\nThe groups differ **more in recovery than in depth**, which matches the dip-test result."),
    ("md", "## 3. Rhythm clustering (baseline only) and comparison"),
    ("code", "show('fig13_rhythm_cluster_profiles.png'); show('fig20_rhythm_cluster_covid_curves.png')\npd.read_csv(TAB / 'rhythm_cluster_profiles.csv')"),
    ("code", "show('fig15_crosstab_trajectory_vs_rhythm.png', 450); show('fig14_weekend_ratio_vs_shock_depth.png', 600); show('fig16_depth_recovery_by_rhythm_cluster.png')\n{k: res[k] for k in ['compare_cramers_v','compare_chi2_perm_p','compare_ARI','compare_NMI','H3_kruskal_p','H3_weekend_ratio_vs_depth_rho']}"),
    ("md", "* **R1 weekend/evening-heavy (n = 192)** and **R2 weekday/afternoon-heavy (n = 43)**.\n* 42 of 43 R2 series belong to the rebound type T1; 95 of 96 'lasting decline' series are R1. Cramér's V = 0.36 (moderate), permutation p = 0.0002. The ARI is low (0.01) because the two partitions have very different cluster sizes: the relationship is one-directional rather than a one-to-one match.\n* Weekend ratio vs shock depth: Spearman ρ = 0.72.\n\n**Interpretation (a hypothesis, not a finding):** weekend- and evening-heavy rhythms are typical of leisure and in-person visits, which lockdowns and the Google pause affected most. Weekday-afternoon rhythms may reflect online purchases or work-hours services. **We cannot verify this, because category identities are not published.**"),
    ("md", "## 4. Predictive check (machine learning)\nIs ML appropriate? Only as a **check**: can rhythm measured *before* the pandemic predict a severe shock (≥ 80% drop)? n = 235, so simple models with repeated stratified 5-fold CV and a permutation test are used."),
    ("code", "show('fig17_ml_severe_shock_prediction.png')\npd.read_csv(TAB / 'ml_severe_shock_cv_results.csv')"),
    ("code", "{k: res[k] for k in ['ml_class_balance_severe_share','ml_logreg_perm_auc','ml_logreg_perm_p']}"),
    ("md", "Logistic regression reaches AUC 0.93 and random forest 0.96, versus 0.50 for the baseline; permutation p = 0.002. Pre-pandemic rhythm carries real predictive signal. Mid-week day shares are the most informative features. A train/validation/test split was **not** used because with 235 samples a single held-out test set would be too small and unstable; repeated cross-validation is the standard alternative.\n\n**Кратко (RU):** два типа траекторий (быстрое восстановление и затяжной спад). Ряды с «выходным/вечерним» ритмом до пандемии упали сильнее и восстановились хуже. Это корреляция, а не доказанная причинность."),
    ("md", "## 5. Robustness"),
    ("code", "{k: res[k] for k in ['outlier_sensitivity_depth_spearman','outlier_sensitivity_max_abs_depth_change','kA_bootstrap_ARI_p5','kB_bootstrap_ARI_p5','kA_kmeans_vs_ward_ARI','kB_kmeans_vs_ward_ARI']}"),
])

for name, n in [("01_dataset_understanding", nb1), ("02_data_cleaning", nb2),
                ("03_exploratory_data_analysis", nb3), ("04_research_analysis", nb4)]:
    nbf.write(n, NB / f"{name}.ipynb")
print("ok")
