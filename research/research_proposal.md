# Research design / proposal

## 1. Research title
**COVID-19 Impact on Online Review Activity: Time-Series Analysis and Clustering**

## 2. Research background
Online reviews are a large, continuous record of consumer activity, and researchers have used review counts as a near-real-time signal of local economic activity [6]. The COVID-19 pandemic caused a sudden collapse in consumer activity. Evidence from phone-location data shows that most of the drop came from voluntary behaviour, which started **before** lockdown orders [5], while demand for some online services rose [10]. Studies of reviews during the pandemic have focused on content, sentiment and ratings in single sectors [7, 8, 9]. Online activity also follows stable daily and weekly rhythms linked to work and leisure schedules [11].

## 3. Problem statement
We do not know how review activity in many different categories reacted to the pandemic, whether categories fall into distinct response types, or whether a category's normal activity rhythm before the pandemic is associated with how hard it was hit and how well it recovered. Review-count data may also be distorted by platform policy (Google's pause on publishing local reviews in spring 2020 [G1–G3]), which threatens the validity of using such counts as behavioural measures.

## 4. Research gap
See `research_gap.md`. We found no study that (a) clusters review-activity trajectories across many categories during COVID-19, or (b) links pre-pandemic time-of-day and day-of-week activity rhythms to the depth of the shock and the recovery.

## 5. Research aim
To describe, group and explain the variation in COVID-19 shock and recovery across 235 online review-activity series, using time-series analysis and clustering.

## 6. Research objectives
1. Clean and validate the dataset and define a reliable analysis window.
2. Measure the aggregate and series-level shock (interrupted time series) and recovery.
3. Group series by their COVID-19 trajectories (trajectory clusters).
4. Group series by their pre-pandemic rhythm only (rhythm clusters).
5. Test the association between rhythm and COVID-19 response.
6. Test whether the decline began before the reported Google review pause.

## 7. Research questions
- **RQ1.** How large and how sudden was the drop in review activity at the start of the US pandemic response?
- **RQ2.** Do the series form distinct groups of COVID-19 trajectories, and how do the groups differ?
- **RQ3.** Is a series' pre-pandemic activity rhythm associated with its shock depth and recovery?
- **RQ4.** Had activity recovered to baseline by late 2020?
- **RQ5.** Had activity already declined before Google's reported review-publishing pause?

## 8. Hypotheses
| ID | Hypothesis | Test |
|---|---|---|
| H1 | Total activity shows a negative level change at 13 Mar 2020 | Segmented regression with HAC SE [14, 15] |
| H2 | Shock depth is multimodal across series | Hartigan dip test [17]; Gaussian-mixture BIC |
| H3 | Rhythm clusters differ in shock depth; weekend ratio correlates with depth | Kruskal–Wallis; Spearman with Benjamini–Hochberg FDR [18] |
| H4 | Activity in Sep–Dec 2020 remained below baseline | One-sided Wilcoxon signed-rank |
| H5 | Activity on 16–19 Mar (before the pause) was below baseline | One-sided Wilcoxon signed-rank on matched weekdays |
| C1 | Trajectory clusters are associated with rhythm clusters | χ² with permutation p-value; Cramér's V; ARI/NMI |

## 9. Research methodology
Quantitative, observational and retrospective design on secondary data. Descriptive statistics → interrupted time series → series-level shock and recovery metrics → two independent clusterings (k-means with Ward cross-check, k chosen by silhouette [16], bootstrap stability) → non-parametric tests → a cross-validated classifier as a predictive check.

## 10. Dataset description
235 series × 13,000 hourly observations (2020-01-01 08:00 to 2021-06-25 23:00). Variables: `ds` (time), `y` (count of reviews in that hour), `unique_id` (anonymous category). No missing values, no duplicate rows.

## 11. Data collection (original source)
Secondary data from the UCI ML Repository [1], created by Adler et al. for [2]. The data were derived from the Amazon Reviews 2023 corpus [3] and the Google Local 2021 review data [4] by counting reviews per hour per category. The source does not publish which ID belongs to which platform or category, or the time zone.

## 12. Data preprocessing methods
Types fixed; meaningless index removed; completeness and duplicates **checked** (none found). End-of-file decline (from 12 Apr 2021) excluded by a stated rule but kept with a flag. Extreme hourly spikes flagged with a robust z-score (31 hours) and kept; a sensitivity check confirms they do not affect results. Daily aggregation; each series normalised to its own Jan–Feb 2020 baseline. No encoding needed (IDs are labels, not features). Class balance is reported for the classifier (72% severe).

## 13. Data analysis methods
See Section 9 and `src/analysis.py`. Significance level α = 0.05; FDR correction across families of tests.

## 14. Expected contributions
- A documented, reproducible analysis of the COVID-19 period of a new public dataset.
- A data-driven typology of review-activity trajectories.
- Evidence on whether pre-pandemic rhythm is a warning sign of vulnerability to a shock.
- A methodological warning about platform-policy artefacts in review-count measures.

## 15. Research limitations
1. **No category labels.** We cannot say which series are Google or Amazon, or which sectors they cover.
2. **No control group or prior year.** Seasonality cannot be separated from the pandemic effect.
3. **Platform confounder.** Google's review pause overlaps the shock.
4. **Observational data.** All results are associations, not causal effects.
5. **Unknown time zone.** Hour-of-day interpretations are relative.
6. **Truncation.** The last ~11 weeks are unreliable and were excluded.
