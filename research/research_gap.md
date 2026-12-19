# Research gap analysis

**Project:** COVID-19 Impact on Online Review Activity: Time-Series Analysis and Clustering
**Status:** Written *after* the data analysis was finished, as required. Each claim about previous work comes from the checked sources in `references.md`. "We did not find" means *in the sources we reviewed*. It does not mean that no such study exists anywhere.

---

## 1. Research area

The dataset [1] holds hourly **counts** of online reviews for 235 anonymous categories, built from Google Local (local businesses) and Amazon (products) review logs [3, 4]. It touches three research areas:

1. **Effect of COVID-19 on consumer behaviour.** How did activity fall and recover, and was the fall driven by rules or by voluntary choices? [5, 10]
2. **Online reviews as data.** Review content and ratings during the pandemic [7, 8, 9], and review counts used as a signal of economic activity [6].
3. **Methods for time-series analysis.** Interrupted time series [14] and time-series clustering [12, 13].

## 2. What previous research studied

| # | Previous research | What was studied | Limitations / unanswered questions | Identified gap |
|---|---|---|---|---|
| [5] | Goolsbee & Syverson (2021), *J. Public Economics* | Phone-location records of customer visits to ~2.25 M US businesses. Visits fell by about 60 points; legal orders explain only ~7 of them; traffic fell **before** orders took effect | Measures physical visits, not online activity; no typology of how different sectors recovered | Does online review activity show the same "fell before the rules" pattern, and how do categories differ in recovery? |
| [6] | Glaeser, Kim & Luca (2022), NBER volume | Yelp review and business counts used to nowcast local economic statistics | Before the pandemic; one platform; no shock dynamics; assumes review volume reflects activity without checking for platform policy changes | Review counts as a measure need a check for platform-policy artefacts (e.g. moderation pauses) |
| [7] | Cao et al. (2021), ACL workshop | Text of Yelp restaurant reviews (NYC, LA); COVID-related topics over time | One sector, two cities, text only; review **volume** dynamics not modelled | Cross-category, volume-based view of the shock is missing |
| [8] | Kutlubay, Cicek & Yayla (2023), *JPBM* | Ratings, tone and length of reviews for 321 products before, early in and later in COVID; product type (experience vs search) moderated the effect | Small sample of products; looks at ratings and text, not how much reviewing happened | Whether *activity levels* also differ systematically between kinds of products or services |
| [9] | Wang et al. (2022), *IJERPH* | Restaurant review **volume** in early 2020 explained by case counts, delivery/takeout options and emotions | One sector; only Jan–Apr 2020; monthly resolution; no recovery phase | Recovery after the first wave and finer time resolution (daily/hourly) not studied |
| [10] | Chang & Meyerhoefer (2021), *AJAE* | Demand on a Taiwanese online food platform increased with COVID cases | Sales, not reviews; one platform; Taiwan had no stay-at-home order | Contrast between online-shopping and local-business activity in the same dataset |
| [11] | Golder & Macy (2011), *Science* | Daily and weekly rhythms of online activity (Twitter) reflect work and sleep schedules | Not about COVID; mood, not reviews | Can the **timing pattern** of activity before the pandemic act as a fingerprint that predicts how a category reacts to a shock? |
| [12, 13] | Aghabozorgi et al. (2015); Nielsen et al. (2021) | Time-series clustering methods; clustering of COVID mobility and case trajectories across US cities | Applied to mobility and epidemiology, not to online review activity | Time-series clustering of review-activity trajectories |
| [2] | Adler et al. (2026), ICLR | Introduces this dataset; evaluates calibration of forecasting models | Uses the data as a forecasting benchmark; no substantive analysis of the COVID period | The dataset's COVID-19 period has not been analysed as an object of study |
| [G1–G3] | Trade press (2020) | Google stopped publishing new local reviews from about 20 Mar 2020 and brought them back gradually until about 3 Jun 2020 | Not scientific; exact effect on timestamps (backfilling) unknown | We did not find academic studies of review volume that account for this pause |

## 3. Proposed research gaps

### Gap A: Do pre-pandemic activity rhythms predict how a category was hit and how it recovered? ✅ **Recommended**

- **Why it matters.** If an easily observed "rhythm fingerprint" (weekend-heavy, evening-peaking activity versus weekday, afternoon activity) predicts vulnerability, platforms and analysts could anticipate which segments a future shock will hit hardest, using only data from before the shock.
- **What previous research missed.** Studies of COVID and reviews look at content or ratings in single sectors [7, 8, 9]. Rhythm research [11] does not study shocks. Studies of mobility shocks [5, 13] do not use online reviews. We found no study that links the time-of-day and day-of-week profile before a shock to the depth of the shock and the speed of recovery.
- **How the dataset helps.** It has hourly resolution, 235 categories, two months of pre-pandemic baseline and 13 months afterwards. Rhythm can be measured **only from the baseline**, so the analysis is not circular.
- **Testable?** Yes. Clustering, rank correlations, Kruskal–Wallis tests and a cross-validated classifier. This study carries it out.

### Gap B: A typology of review-activity trajectories during COVID-19 (time-series clustering) ✅ **Supported, combined with A**

- **Why it matters.** Using one aggregate curve hides very different paths, such as quick rebound versus lasting decline.
- **What previous research missed.** Trajectory clustering has been applied to mobility and case curves [13], not to review activity across many categories.
- **How the dataset helps.** It has 235 aligned series of identical length and no missing values.
- **Testable?** Yes. k-means and Ward clustering, silhouette scores and bootstrap stability.

### Gap C: Separating a platform-policy artefact from behavioural change in review-count measures ⚠️ **Only partly testable**

- **Why it matters.** Review counts are used as economic signals [6, 9]. A moderation pause such as Google's [G1–G3] would make the pandemic look worse in the data than it really was.
- **What this dataset can do.** It can test whether activity had already fallen **before** the reported pause date (16–19 Mar vs baseline). It **cannot** fully separate the two causes, because series are not labelled Google or Amazon and how backfilled reviews were timestamped is unknown.
- **Verdict.** We treat this as a secondary analysis and a key limitation, not as the main gap.

### Gap D: Changes in sentiment or review content ❌ **Not supported by this dataset**

There is no review text or rating in the data, so this gap is out of scope.

## 4. Recommended gap

**Gaps A and B together.** The research question becomes:

> *Do online review-activity series share a small number of COVID-19 trajectory types, and are those types associated with each series' **pre-pandemic** weekly and daily activity rhythm?*

This is the strongest choice because:

1. Previous studies leave it unanswered (Section 2).
2. The dataset can test it fully, at a resolution earlier studies did not have.
3. The design avoids circular reasoning (rhythm comes from Jan–Feb 2020; outcomes come from Mar 2020 onwards).
4. It is honest about causation. It finds associations and does not claim mechanisms.

Gap C is reported as a supporting test (H5) and as a limitation.
