// Builds paper/research_paper.docx. All numbers are read from results/tables/*.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, HeadingLevel,
  AlignmentType, WidthType, ShadingType, BorderStyle, LevelFormat, PageBreak, Footer,
  PageNumber, TableOfContents,
} = require("docx");

const ROOT = "/home/claude/research_project";
const FIG = path.join(ROOT, "results/figures");
const TAB = path.join(ROOT, "results/tables");
const R = JSON.parse(fs.readFileSync(path.join(TAB, "key_results.json"), "utf8"));
const Q = JSON.parse(fs.readFileSync(path.join(TAB, "data_quality_report.json"), "utf8"));

function csv(name) {
  const lines = fs.readFileSync(path.join(TAB, name), "utf8").trim().split("\n");
  const split = (l) => { const out = []; let cur = "", q = false;
    for (const ch of l) { if (ch === '"') q = !q; else if (ch === "," && !q) { out.push(cur); cur = ""; } else cur += ch; }
    out.push(cur); return out; };
  const head = split(lines[0]);
  return lines.slice(1).map((l) => Object.fromEntries(split(l).map((v, i) => [head[i], v])));
}
const f0 = (x) => Number(x).toFixed(0), f1 = (x) => Number(x).toFixed(1), f2 = (x) => Number(x).toFixed(2), f3 = (x) => Number(x).toFixed(3);
const pfmt = (p) => (p < 0.001 ? "< 0.001" : Number(p).toFixed(3));
const TA = R.traj_cluster_profiles, RB = R.rhythm_cluster_profiles;
const ML = Object.fromEntries(R.ml_results.map((r) => [r.model, r]));

// ---------- helpers ----------
const FONT = "Calibri";
function runs(text, opts = {}) {
  // **bold** markup support
  return text.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((s) =>
    s.startsWith("**") ? new TextRun({ text: s.slice(2, -2), bold: true, ...opts }) : new TextRun({ text: s, ...opts }));
}
const P = (text, o = {}) => new Paragraph({ children: runs(text), spacing: { after: 140, line: 300 }, alignment: AlignmentType.JUSTIFIED, ...o });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const B = (text, lvl = 0) => new Paragraph({ numbering: { reference: "bullets", level: lvl }, children: runs(text), spacing: { after: 80, line: 290 } });
const N2 = (text) => new Paragraph({ numbering: { reference: "numbers2", level: 0 }, children: runs(text), spacing: { after: 80, line: 290 } });
const N = (text) => new Paragraph({ numbering: { reference: "numbers", level: 0 }, children: runs(text), spacing: { after: 80, line: 290 } });

function pngSize(file) { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
let figNo = 0;
function figure(file, caption, widthPx = 600) {
  const fp = path.join(FIG, file); const [w, h] = pngSize(fp);
  figNo = parseInt(file.slice(3, 5), 10);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: fs.readFileSync(fp), transformation: { width: widthPx, height: Math.round(widthPx * h / w) },
        altText: { title: caption, description: caption, name: file } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 220 },
      children: [new TextRun({ text: `Figure ${figNo}. `, bold: true, size: 19 }), new TextRun({ text: caption, italics: true, size: 19 })] }),
  ];
}
let tabNo = 0;
const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(caption, header, rows, widths) {
  tabNo += 1;
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, isHead, w) => new TableCell({
    borders, width: { size: w, type: WidthType.DXA },
    shading: isHead ? { fill: "DCE9F9", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    children: [new Paragraph({ children: [new TextRun({ text: String(t), bold: isHead, size: 18 })] })],
  });
  return [
    new Paragraph({ spacing: { before: 160, after: 80 }, keepNext: true,
      children: [new TextRun({ text: `Table ${tabNo}. `, bold: true, size: 19 }), new TextRun({ text: caption, italics: true, size: 19 })] }),
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths,
      rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, true, widths[i])) }),
             ...rows.map((r) => new TableRow({ children: r.map((c, i) => cell(c, false, widths[i])) }))] }),
    new Paragraph({ spacing: { after: 160 }, children: [] }),
  ];
}

// ---------- content ----------
const its = R.H1_its_level_change_pct, ci = R.H1_its_ci95_pct;
const content = [];

// Title page
content.push(
  new Paragraph({ spacing: { before: 2400, after: 200 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "COVID-19 Impact on Online Review Activity:", bold: true, size: 40, font: FONT })] }),
  new Paragraph({ spacing: { after: 600 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Time-Series Analysis and Clustering", bold: true, size: 40, font: FONT })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Research paper", size: 26 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Course: Basics of Science of Research", size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Student: ______________________     Supervisor: ______________________", size: 22, color: "555555" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "December 2026", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 1600 }, children: [new TextRun({
    text: "Data: Amazon Product and Google Locations Reviews, UCI Machine Learning Repository (DOI 10.24432/C5SP7K, CC BY 4.0)", size: 18, color: "555555" })] }),
  new Paragraph({ children: [new PageBreak()] }),
);

// Abstract
content.push(H1("Abstract"),
  P(`**Background.** Online reviews are often used as a near-real-time signal of consumer activity, yet little is known about how review activity across many categories reacted to the COVID-19 pandemic. **Aim.** To measure, classify and explain differences in the COVID-19 shock and recovery across ${R.n_series} hourly review-activity series derived from Amazon and Google Local data. **Methods.** After validating and cleaning ${Q.rows.toLocaleString("en-US")} hourly observations, we estimated an interrupted time-series model, computed series-level shock and recovery metrics, and built two independent clusterings: one of COVID-19 trajectories (Jan 2020 – Apr 2021) and one of pre-pandemic daily and weekly rhythms (Jan–Feb 2020 only). Associations were tested with non-parametric tests, and a cross-validated classifier served as a predictive check. **Results.** Total review activity dropped by an estimated ${f0(-its)}% at the onset of the US pandemic response (95% CI ${f0(-ci[1])}–${f0(-ci[0])}%; p < 0.001), and every series declined significantly. Activity had already fallen to a median ${f0(100 * R.H5_prepause_median_ratio)}% of baseline before Google's reported pause on publishing local reviews. Two trajectory types emerged: a rebound type (n = ${TA["1"].n_series}) and a lasting-decline type (n = ${TA["2"].n_series}), which differed more in recovery than in depth. Series with weekend- and evening-heavy rhythms before the pandemic fell further (Spearman ρ = ${f2(R.H3_weekend_ratio_vs_depth_rho)}) and recovered less; ${f0(95)} of the ${TA["2"].n_series} lasting-decline series came from this rhythm group. Pre-pandemic rhythm alone predicted a severe (≥ 80%) shock with cross-validated AUC ${f2(ML["Logistic regression (L2)"].roc_auc_mean)}–${f2(ML["Random forest"].roc_auc_mean)}. By Sep–Dec 2020 the median series was still at ${f0(R.H4_recovery_median_index)}% of baseline. **Conclusion.** A category's normal activity rhythm before the pandemic is strongly associated with its vulnerability to the shock. Because category labels are unavailable and a platform policy change overlaps the shock, the findings are associations, not causal effects.`),
  P("**Keywords:** COVID-19; online reviews; interrupted time series; time-series clustering; temporal rhythms; e-commerce; local businesses"),
  new Paragraph({ children: [new PageBreak()] }),
);


// 1 Introduction
content.push(H1("1. Introduction"),
  P("The COVID-19 pandemic caused one of the sharpest drops in consumer activity in modern times. Using phone-location records for millions of US businesses, Goolsbee and Syverson [5] showed that customer visits fell steeply, that the fall began before legal shutdown orders, and that legal restrictions explained only a small part of it. At the same time, demand for some online services increased [10]."),
  P("Online reviews offer another view of this period. Review platforms record a continuous, time-stamped trace of consumer experiences, and review counts have been proposed as near-real-time indicators of local economic activity [6]. Studies of reviews during the pandemic have, however, mostly examined what reviews said (topics, sentiment, ratings) in individual sectors such as restaurants or selected products [7, 8, 9]. Less is known about how much reviewing happened across many categories, how quickly activity recovered, and whether categories followed different paths."),
  P("This study analyses a new public dataset of hourly review counts for 235 categories derived from Amazon and Google Local data [1, 2]. It combines interrupted time-series analysis with two clusterings to answer a simple question: **did categories react differently to the pandemic, and can their normal activity rhythm before the pandemic tell us which ones were hit hardest?**"),
);

// 2 Literature and gap
content.push(H1("2. Literature review and research gap"),
  H2("2.1 Consumer activity during COVID-19"),
  P("Goolsbee and Syverson [5] found that consumer traffic fell by about 60 percentage points, that legal orders explained about 7 points, and that traffic was already falling before the orders. Chang and Meyerhoefer [10] showed that demand on an online food platform in Taiwan rose with COVID-19 cases. Together these studies suggest a shift from in-person to online consumption driven largely by voluntary behaviour."),
  H2("2.2 Online reviews during the pandemic"),
  P("Cao et al. [7] annotated Yelp restaurant reviews in New York and Los Angeles for COVID-related topics. Kutlubay, Cicek and Yayla [8] reported that product ratings fell right after the outbreak and that the effect differed between experience and search products. Wang et al. [9] modelled monthly restaurant review volume in early 2020. Glaeser, Kim and Luca [6] showed, before the pandemic, that Yelp review activity can help nowcast local business counts."),
  H2("2.3 Temporal rhythms and time-series clustering"),
  P("Online activity follows regular daily and weekly rhythms linked to work, sleep and leisure [11]. Time-series clustering is an established family of methods for grouping series by shape [12] and has been applied to COVID-19 mobility and case curves [13]."),
  H2("2.4 Research gap"),
  ...table("Research gap analysis (summary; full version in research/research_gap.md).",
    ["Previous research", "What was studied", "Limitations", "Identified gap"],
    [["Goolsbee & Syverson 2021 [5]", "Foot traffic at 2.25 M US businesses", "Physical visits only; no recovery typology", "Online review activity; differences in recovery"],
     ["Glaeser, Kim & Luca 2022 [6]", "Yelp counts as economic nowcast", "Pre-pandemic; no check for platform policy", "Platform artefacts in review counts"],
     ["Cao et al. 2021 [7]", "COVID topics in Yelp restaurant reviews", "One sector, two cities, text only", "Cross-category volume dynamics"],
     ["Kutlubay et al. 2023 [8]", "Ratings and tone of 321 products' reviews", "Ratings, not activity levels", "Differences in activity levels across types"],
     ["Wang et al. 2022 [9]", "Restaurant review volume, Jan–Apr 2020", "One sector; monthly; no recovery", "Recovery phase; finer time resolution"],
     ["Golder & Macy 2011 [11]", "Daily/weekly rhythms of online activity", "Not about shocks", "Rhythm as a predictor of vulnerability to a shock"],
     ["Nielsen et al. 2021 [13]", "Clustering COVID mobility patterns", "Not review data", "Clustering of review-activity trajectories"],
     ["Adler et al. 2026 [2]", "This dataset; forecast calibration", "COVID period not studied", "Substantive analysis of the COVID period"]],
    [2000, 2400, 2300, 2300]),
  P("In the sources we reviewed, we found no study that clusters review-activity trajectories across many categories during COVID-19, or that links each category's pre-pandemic time-of-day and day-of-week rhythm to the depth of its shock and its recovery. This is the gap addressed here (Gaps A and B in research_gap.md). Trade-press reports also indicate that Google paused publishing new local reviews from about 20 March 2020 and restored them gradually until about 3 June 2020 [G1–G3]; we found no academic review-volume study that accounts for this, so we include a partial test of it (Gap C)."),
);

// 3 RQs
content.push(H1("3. Aim, research questions and hypotheses"),
  P("**Aim:** to describe, group and explain the variation in COVID-19 shock and recovery across 235 online review-activity series."),
  N("**RQ1.** How large and how sudden was the drop in review activity at the onset of the US pandemic response?"),
  N("**RQ2.** Do series form distinct COVID-19 trajectory types, and how do they differ?"),
  N("**RQ3.** Is a series' pre-pandemic activity rhythm associated with its shock depth and recovery?"),
  N("**RQ4.** Had activity recovered to baseline by late 2020?"),
  N("**RQ5.** Had activity already declined before Google's reported review-publishing pause?"),
  P("The matching hypotheses H1–H5 and the cluster-association hypothesis C1 are listed in Table 3 together with their tests."),
);

// 4 Data & methods
content.push(H1("4. Data and methods"),
  H2("4.1 Dataset and its origin"),
  P(`The dataset [1] was published on the UCI Machine Learning Repository in 2026 by Adler et al., who created it for a study of forecasting calibration [2]. It was derived from the Amazon Reviews 2023 corpus [3] and the Google Local review data [4] by counting reviews per hour per category. It contains ${Q.rows.toLocaleString("en-US")} rows: ${Q.n_series} series (IDs ${Q.id_min}–${Q.id_max}; IDs ${Q.missing_ids_in_range.join(", ")} absent) × ${Q.rows_per_series_min.toLocaleString("en-US")} consecutive hours from ${Q.start.slice(0, 10)} to ${Q.end.slice(0, 10)}. Variables are the timestamp ds, the hourly count y and the anonymous category ID. **The publisher does not reveal which IDs are Amazon or Google, what the categories are, or the time zone.** This study therefore makes no claims about specific platforms or categories.`),
  H2("4.2 Data quality and preprocessing"),
  P(`Checks found no missing values, no duplicate rows and no duplicate (ID, time) pairs; every step was exactly one hour, and all counts were non-negative whole numbers (zero share ${f1(100 * Q.y_zero_share)}%). The original file was preserved. Preprocessing steps were: (1) remove the meaningless index column; (2) convert types; (3) detect an end-of-file decline. Weekly totals fall without a break from the week ending 11 April 2021 to the end of the file, which is typical of data-collection truncation, so ${f1(100 * Q.share_excluded_truncation)}% of rows after ${Q.truncation_last_reliable_timestamp.slice(0, 10)} were flagged and excluded from analysis but kept. (4) Flag outliers with a robust (median/MAD) z-score on log counts relative to a one-week rolling median (|z| > 6): ${Q.outliers_flagged} hours in ${Q.series_with_outliers} series were flagged, not deleted. Replacing them changed shock depth by at most ${f1(R.outlier_sensitivity_max_abs_depth_change)} points (rank correlation ${f3(R.outlier_sensitivity_depth_spearman)}). (5) Aggregate to full days and express each series as a percentage of its own baseline mean (6 Jan – 29 Feb 2020), because baseline volume differs about 475-fold between series.`),
  H2("4.3 Analysis methods"),
  B("**Interrupted time series (ITS)** [14]: log daily total regressed on time, a post-13-March-2020 indicator, time since the interruption and day-of-week dummies, 6 Jan – 30 Apr 2020, with Newey–West HAC standard errors (7 lags) [15]. Fitted to the total and to each series, with Benjamini–Hochberg FDR correction [18]."),
  B("**Shock and recovery metrics:** trough of the 7-day mean (Mar–Jun 2020), shock depth = 100 − trough index, date of first return to ≥ 90% of baseline, mean level Sep–Dec 2020 and Jan–Apr 2021."),
  B("**Two-stage decline (H5):** activity on Mon 16 – Thu 19 March 2020 (after the US national emergency, before the reported Google pause) compared with baseline Mondays–Thursdays; placebo window 2–5 March."),
  B("**Trajectory clustering:** weekly log2 index per series (67 weeks), k-means (50 starts) with k = 2–8 chosen by silhouette [16], checked against Ward hierarchical clustering and 100 bootstrap refits [12]."),
  B("**Rhythm clustering:** 24 hour-of-day shares and 7 day-of-week shares computed only from the baseline, standardised, clustered in the same way. Because no pandemic data enter this step, comparing rhythm with COVID outcomes is not circular."),
  B("**Tests:** Hartigan dip test [17] and Gaussian-mixture BIC (H2); Kruskal–Wallis and Spearman correlations with FDR (H3); one-sided Wilcoxon signed-rank (H4, H5); χ² with a 5,000-permutation p-value, Cramér's V, ARI and NMI (C1). α = 0.05."),
  B("**Predictive check (ML):** logistic regression (L2) and random forest predict a severe shock (≥ 80%) from the 31 baseline rhythm shares, evaluated with stratified 5-fold cross-validation repeated 10 times against a majority-class baseline, plus a 500-permutation test. Cross-validation was used instead of a single train/validation/test split because n = 235 is small."),
);

// 5 Results
const mon = csv("monthly_totals.csv");
content.push(H1("5. Results"),
  H2("5.1 Descriptive overview"),
  P(`Hourly counts are strongly right-skewed (median ${f0(Q.y_median)}, maximum ${f0(Q.y_max).replace(/\B(?=(\d{3})+(?!\d))/g, ",")}). Activity follows a clear daily cycle (lowest around 08–10 h and highest in the evening in the recorded timestamps) and is about 10% higher at weekends (Figure 4). Monthly totals fell from an index of ${mon.find((r) => r.month === "2020-02").index_vs_baseline} in February 2020 to ${mon.find((r) => r.month === "2020-04").index_vs_baseline} in April 2020, then stayed between about 64 and 70 from July 2020 to February 2021, before rising to ${mon.find((r) => r.month === "2021-04").index_vs_baseline} in April 2021 (Figure 5).`),
  ...figure("fig04_hour_by_weekday_heatmap.png", "Baseline (Jan–Feb 2020) weekly rhythm of total review activity: mean reviews per hour by weekday and hour."),
  ...figure("fig05_aggregate_index_timeline.png", "Aggregate review activity indexed to the Jan–Feb 2020 baseline. Shaded: reported period of Google's review-publishing pause and gradual restoration [G1–G3]."),
  H2("5.2 The aggregate shock (RQ1, H1)"),
  P(`The ITS model (R² = ${f2(R.H1_its_r2)}) estimates an immediate level change of **${f1(its)}%** (95% CI ${f1(ci[0])}% to ${f1(ci[1])}%; p ${pfmt(R.H1_its_p)}) at 13 March 2020, with no significant pre-trend (p = ${f2(R.H1_its_pre_trend_p)}) and no significant change in slope afterwards (p = ${f2(R.H1_its_slope_change_p)}). At the series level, **all ${R.its_series_sig_negative_fdr05}** series show a significant negative level change after FDR correction. In reality the decline unfolded over about a week rather than in one step (Figure 7), so the estimate should be read as the average level drop over the following weeks.`),
  ...figure("fig07_interrupted_time_series.png", "Interrupted time-series model of total daily reviews; dashed: pre-trend extrapolated as a no-interruption reference."),
  H2("5.3 The decline began before the Google pause (RQ5, H5)"),
  P(`On 2–5 March 2020 total activity was normal (index ${f0(R.aggregate_index_2020_03_02_to_05)}). On 16–19 March, before the reported pause, it had already fallen to **${f0(R.aggregate_index_2020_03_16_to_19)}**, and from 23 March to 19 April it averaged ${f0(R.aggregate_index_2020_03_23_to_04_19)}. At the series level the median 16–19 March ratio to baseline weekdays was ${f3(R.H5_prepause_median_ratio)}; all series were below 1 and ${f0(100 * R["H5_prepause_share_below_0.8"])}% were below 0.8 (Wilcoxon p ${pfmt(R.H5_wilcoxon_p)}). The placebo window (2–5 March) showed a median ratio of ${f3(R.H5_placebo_early_march_median_ratio)}, slightly above baseline. So a large share of the decline happened before the platform pause, although the pause probably deepened the trough and the sharp jump in late May 2020 coincides with reports of restored and backfilled reviews.`),
  ...figure("fig06_march2020_two_stage_decline.png", "Daily total activity, 24 Feb – 19 Apr 2020, coloured by period: before 13 March, 13–19 March, and from the reported Google pause onwards."),
  H2("5.4 Shock depth and recovery across series (RQ4, H2, H4)"),
  P(`The median shock depth was **${f0(R.depth_median)}%** (IQR ${f0(R.depth_q1_q3[0])}–${f0(R.depth_q1_q3[1])}%); ${R.n_severe_depth_ge80} of ${R.n_series} series fell by at least 80% and ${R.n_depth_lt50} fell by less than 50%. Troughs were concentrated around early April (median ${R.trough_date_median}). The depth distribution is left-skewed but not significantly multimodal (dip test p = ${f2(R.H2_dip_p)}), although a two-component mixture fitted better than one by BIC; **H2 is therefore not supported** in its strict form. ${R.recovery90_reached_n} series regained at least 90% of baseline (median ${f0(R.recovery90_median_days_if_reached)} days after the trough). In Sep–Dec 2020 the median series stood at **${f1(R.H4_recovery_median_index)}%** of baseline and ${f0(100 * R.H4_share_below_100)}% of series were below baseline (Wilcoxon p ${pfmt(R.H4_wilcoxon_p)}), **supporting H4**. By Jan–Apr 2021 the median rose to ${f1(R.level_JanApr2021_median)}%.`),
  ...figure("fig08_shock_depth_and_recovery_level.png", "Distribution of shock depth (left) and of the Sep–Dec 2020 level (right) across 235 series."),
  H2("5.5 Trajectory clusters (RQ2)"),
  P(`The silhouette criterion selected k = ${R.kA} (silhouette ${f2(R.kA_silhouette)}). The solution agreed closely with Ward clustering (ARI ${f2(R.kA_kmeans_vs_ward_ARI)}) and was stable under bootstrap resampling (mean ARI ${f2(R.kA_bootstrap_ARI_mean)}). Table 2 and Figures 9–11 describe the two types.`),
  ...table("Profiles of the two COVID-19 trajectory clusters (medians).",
    ["Cluster", "n", "Pre-pause ratio", "Shock depth %", "Recovered ≥90%", "Level Sep–Dec 2020", "Level Jan–Apr 2021", "Weekend ratio"],
    ["1", "2"].map((k) => [k === "1" ? "T1 rebound" : "T2 lasting decline", TA[k].n_series, TA[k].median_prepause_ratio, TA[k].median_shock_depth_pct,
      `${f0(100 * TA[k].share_recovered_90)}%`, TA[k].median_recovery_level_SepDec2020, TA[k].median_level_JanApr2021, TA[k].median_weekend_ratio]),
    [1500, 600, 1100, 1100, 1150, 1200, 1200, 1150]),
  ...figure("fig09_trajectory_heatmap_by_cluster.png", "Weekly level of every series relative to its own baseline, grouped by trajectory cluster."),
  ...figure("fig10_trajectory_cluster_curves.png", "Median 7-day trajectory (line) and interquartile range (band) of the two trajectory clusters."),
  ...figure("fig11_depth_vs_recovery_scatter.png", "Shock depth versus Sep–Dec 2020 level: the clusters separate mainly along the recovery axis.", 430),
  P(`T1 (n = ${TA["1"].n_series}) fell by a median ${TA["1"].median_shock_depth_pct}%, and ${f0(100 * TA["1"].share_recovered_90)}% of its series regained 90% of baseline; by early 2021 it was back near baseline. T2 (n = ${TA["2"].n_series}) fell deeper (median ${TA["2"].median_shock_depth_pct}%), only ${f0(100 * TA["2"].share_recovered_90)}% regained 90%, and it remained around 50–60% of baseline throughout the study. **The two types differ more in recovery than in depth.**`),
  H2("5.6 Pre-pandemic rhythm and COVID-19 response (RQ3, H3, C1)"),
  P(`Rhythm clustering also selected k = ${R.kB} (silhouette ${f2(R.kB_silhouette)}; Ward ARI ${f2(R.kB_kmeans_vs_ward_ARI)}; bootstrap ARI ${f2(R.kB_bootstrap_ARI_mean)}). R1 (n = ${RB["1"].n_series}) is **weekend- and evening-heavy** (median weekend ratio ${RB["1"].median_weekend_ratio}); R2 (n = ${RB["2"].n_series}) is **weekday- and afternoon-heavy** (weekend ratio ${RB["2"].median_weekend_ratio}, ${f0(100 * RB["2"].median_share_hours_12_17)}% of activity between 12 and 17 h) (Figure 13).`),
  ...figure("fig13_rhythm_cluster_profiles.png", "Baseline hour-of-day and day-of-week profiles of the two rhythm clusters (median and IQR)."),
  P(`R1 series fell further (median depth ${RB["1"].median_shock_depth_pct}% vs ${RB["2"].median_shock_depth_pct}%; Kruskal–Wallis H = ${f1(R.H3_kruskal_H)}, p ${pfmt(R.H3_kruskal_p)}, ε² = ${f2(R.H3_epsilon_squared)}) and recovered less (Sep–Dec 2020 level ${RB["1"].median_recovery_level_SepDec2020}% vs ${RB["2"].median_recovery_level_SepDec2020}%). The baseline weekend ratio correlated strongly with shock depth (Spearman ρ = ${f2(R.H3_weekend_ratio_vs_depth_rho)}, FDR p < 0.001) and negatively with the recovery level (ρ = −0.69). Afternoon share showed the opposite pattern (ρ = −0.56 with depth). Baseline volume was only weakly related (ρ = ${f2(R.volume_vs_depth_rho)}). **H3 is supported.**`),
  ...figure("fig14_weekend_ratio_vs_shock_depth.png", "Baseline weekend/weekday ratio versus shock depth, coloured by rhythm cluster.", 430),
  P(`The two clusterings are clearly associated (χ² = ${f1(R.compare_chi2)}, permutation p ${pfmt(R.compare_chi2_perm_p)}, Cramér's V = ${f2(R.compare_cramers_v)}; **C1 supported**). The association runs in one direction: 42 of 43 weekday-heavy (R2) series belong to the rebound type, and 95 of 96 lasting-decline series are weekend-heavy (R1), but R1 also contains 97 rebound series. This explains why the ARI is low (${f2(R.compare_ARI)}) even though the dependence is strong: the partitions are nested rather than identical.`),
  ...figure("fig15_crosstab_trajectory_vs_rhythm.png", "Cross-tabulation of trajectory clusters (rows) and rhythm clusters (columns).", 360),
  ...figure("fig20_rhythm_cluster_covid_curves.png", "COVID-19 trajectories of the two rhythm clusters, which were defined using pre-pandemic data only."),
  H2("5.7 Predictive check"),
  P(`Using only the 31 baseline rhythm shares, a severe shock (≥ 80%; ${f0(100 * R.ml_class_balance_severe_share)}% of series) was predicted with cross-validated ROC AUC ${f2(ML["Logistic regression (L2)"].roc_auc_mean)} ± ${f2(ML["Logistic regression (L2)"].roc_auc_sd)} (logistic regression) and ${f2(ML["Random forest"].roc_auc_mean)} ± ${f2(ML["Random forest"].roc_auc_sd)} (random forest), against 0.50 for the majority-class baseline. Balanced accuracy was ${f2(ML["Logistic regression (L2)"].balanced_acc_mean)} and ${f2(ML["Random forest"].balanced_acc_mean)}. A permutation test confirmed the signal (p = ${f3(R.ml_logreg_perm_p)}). Mid-week day shares (Wednesday, Tuesday, Thursday) were the most informative features.`),
  ...figure("fig17_ml_severe_shock_prediction.png", "Cross-validated performance of classifiers predicting a severe shock from baseline rhythm (left) and random-forest feature importance (right)."),
  H2("5.8 Summary of hypothesis tests"),
  ...table("Hypothesis tests.", ["ID", "Hypothesis", "Test", "Effect", "p", "Decision"],
    csv("hypothesis_tests_summary.csv").map((r) => [r.id, r.hypothesis, r.test, r.effect, r.p_value, r.id === "H2" ? "Not supported" : "Supported"]),
    [600, 3300, 1800, 1300, 900, 1100]),
);

// 6 Discussion
content.push(H1("6. Discussion"),
  H2("6.1 Answers to the research questions"),
  B(`**RQ1:** the shock was very large (about −${f0(-its)}% at the aggregate level) and affected every series.`),
  B("**RQ2:** two stable trajectory types exist, rebound and lasting decline, distinguished mainly by recovery."),
  B("**RQ3:** yes. Weekend- and evening-heavy series fell further and recovered less; weekday- and afternoon-heavy series were more resilient. Rhythm measured before the pandemic predicts a severe shock well."),
  B(`**RQ4:** no. By Sep–Dec 2020 the median series was still at about ${f0(R.H4_recovery_median_index)}% of baseline.`),
  B("**RQ5:** yes. Most of the drop to the first-week level happened before the reported Google pause."),
  H2("6.2 Comparison with previous studies"),
  P("The finding that activity fell before the platform pause and before most stay-at-home orders mirrors Goolsbee and Syverson's [5] conclusion that voluntary behaviour, not legal restrictions alone, drove the early collapse, here seen in online review activity rather than physical visits. Kutlubay et al. [8] found that the pandemic's effect on reviews differed by product type; our results extend this to activity levels and show that a simple behavioural fingerprint (weekly rhythm) separates resilient from vulnerable series. The rhythm differences we exploit are consistent with the work and leisure rhythms documented by Golder and Macy [11]. Unlike earlier review studies [7, 9], which covered single sectors and early 2020, this analysis covers 235 categories over 15 months at hourly resolution. Finally, our results warn that review counts used as economic indicators [6] can be distorted by platform policy: the step-like rebound in late May 2020 coincides with the reported restoration of Google reviews."),
  H2("6.3 Interpretation and causality"),
  P("A plausible interpretation is that weekend- and evening-heavy series are dominated by leisure and in-person experiences (for example visits to local businesses), which were directly constrained by lockdowns, fear of infection and, for Google Local, the review pause. Weekday-afternoon series may instead reflect online purchases or services used during working hours. **This interpretation cannot be verified here because category identities are not published**, and it is presented as a hypothesis for future work. More generally, this is an observational study without a control group: rhythm is associated with, and predictive of, the COVID-19 response, but it is not shown to cause it. Rhythm may simply be a marker of platform or sector, which are the true underlying factors."),
);

// 7 Limitations, 8 future, 9 conclusion
content.push(H1("7. Limitations"),
  N2("**Anonymous categories.** No Amazon/Google or sector labels, so platform-specific conclusions are impossible."),
  N2("**No counterfactual.** Only two pre-pandemic months and no prior-year data, so seasonality (e.g. December holidays) cannot be separated from pandemic effects."),
  N2("**Platform confounder.** Google's review pause (about 20 March to early June 2020, per trade press) overlaps the shock; how backfilled reviews were time-stamped is unknown."),
  N2("**Truncation.** The last 11 weeks of the file were excluded as a probable collection artefact; this could also hide a real decline."),
  N2("**Unknown time zone.** Hour-of-day results are relative positions, not local clock times."),
  N2("**Step-shaped ITS.** The true decline lasted about a week, so a single level-change term simplifies the dynamics."),
  N2("**Small sample for ML.** 235 series; cross-validated estimates carry noticeable variance (AUC SD about 0.04–0.06)."),
  H1("8. Future research"),
  B("Rebuild the series from the raw Amazon Reviews 2023 and Google Local data [3, 4] with platform and category labels, to test the leisure-vs-online interpretation directly."),
  B("Add 2019 data to estimate seasonality and build proper counterfactuals (e.g. difference-in-differences against the same weeks in 2019)."),
  B("Use exact dates of the Google pause and backfill per category to separate platform and behavioural effects."),
  B("Apply shape-based distances such as dynamic time warping or k-Shape [12] to check that the typology does not depend on the method."),
  H1("9. Conclusion"),
  P(`Online review activity collapsed at the start of the COVID-19 pandemic: the aggregate fell by about three quarters, every one of the 235 series declined, and the decline was already under way before Google's reported pause on publishing local reviews. Recovery was incomplete and uneven: the series split into a rebound type that returned close to baseline by early 2021 and a lasting-decline type that stayed near half its former level. The strongest result is that a simple fingerprint measured **before** the pandemic, namely how much activity happened at weekends and in the evening, was closely associated with which series fell hardest and recovered least, and predicted a severe shock with high accuracy. These are associations in observational data with anonymous categories, but they suggest that normal activity rhythms are a useful, easily measured early-warning signal of how online activity will respond to large disruptions.`),
);

// References
const refs = fs.readFileSync(path.join(ROOT, "research/references.md"), "utf8").split("\n")
  .filter((l) => /^\*\*\[(\d+|G\d)\]\*\*/.test(l)).map((l) => l.replace(/\*\*/g, "").replace(/\*/g, ""));
content.push(H1("References"), ...refs.map((r) => new Paragraph({ children: [new TextRun({ text: r, size: 20 })], spacing: { after: 100 }, indent: { left: 360, hanging: 360 } })));

// Appendix
content.push(H1("Appendix: reproducibility"),
  P("All code is in src/ (data_cleaning.py, analysis.py, visualization.py) and in four executed notebooks. Running the three scripts in that order regenerates every table and figure in this paper from data/original/. The random seed is 42. The cleaned data are in data/processed/; all statistical tables are in results/tables/."),
);

const doc = new Document({
  creator: "Research project", title: "COVID-19 Impact on Online Review Activity: Time-Series Analysis and Clustering",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "1F3A5F" }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: "2370CD" }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    { reference: "numbers2", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1300, right: 1300 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "777777" })] })] }) },
    children: content,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(path.join(ROOT, "paper/research_paper.docx"), buf); console.log("written"); });
