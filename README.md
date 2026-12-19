# COVID-19 Impact on Online Review Activity: Time-Series Analysis and Clustering

University research project for the course **Basics of Science of Research**.
Data: *Amazon Product and Google Locations Reviews*, UCI ML Repository #1276, https://doi.org/10.24432/C5SP7K (CC BY 4.0).

Before running the scripts or notebooks, download the dataset from the UCI link above. Create `data/original/` and place the extracted file at `data/original/y_amazon-google-large.csv`. Git ignores this directory.

All results come from running the code on the real data. No data, results, charts or sources were invented.

---

## Main findings

| # | Finding | Evidence |
|---|---|---|
| 1 | Total review activity dropped by about **74%** at the start of the US pandemic response, and **all 235 series** fell significantly | Interrupted time series, 95% CI −84% to −58%, p < 0.001; per-series FDR |
| 2 | The fall **began before** Google's reported pause on publishing local reviews (~20 Mar 2020) | 16–19 Mar: median series at 39% of its normal weekday level (p < 0.001); placebo 2–5 Mar ≈ 109% |
| 3 | Recovery was **incomplete**: in Sep–Dec 2020 the median series was at 72% of baseline, and 89% of series were below baseline | Wilcoxon p < 0.001 |
| 4 | Two stable **trajectory types**: *Rebound* (n = 139) and *Lasting decline* (n = 96). They differ more in **recovery** than in depth | k-means + Ward, silhouette 0.48, bootstrap ARI 0.96; dip test p = 0.88 |
| 5 | **Pre-pandemic rhythm predicts vulnerability.** Weekend- and evening-heavy series fell further and recovered less; 95 of 96 lasting-decline series were weekend-heavy | Spearman ρ = 0.72; Kruskal–Wallis p < 0.001; Cramér's V = 0.36 |
| 6 | Baseline rhythm alone predicts a severe (≥ 80%) shock | Cross-validated AUC 0.93 (logistic regression) / 0.96 (random forest); permutation p = 0.002 |

**These results are associations, not causal effects.** Categories are anonymous (the platform per ID is not published), there is no 2019 comparison year, and Google's review pause overlaps the shock.

---

## Project structure

```
research_project/
├── data/
│   ├── original/y_amazon-google-large.csv      ← untouched original (110 MB)
│   └── processed/
│       ├── reviews_hourly_clean.parquet         ← typed, flagged (in_analysis_window, outlier_flag)
│       └── reviews_daily_clean.csv              ← daily sums + % of own baseline, analysis window only
├── notebooks/                                   ← executed, with explanations (EN + short RU)
│   ├── 01_dataset_understanding.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_exploratory_data_analysis.ipynb
│   └── 04_research_analysis.ipynb
├── src/
│   ├── data_cleaning.py     ← Phase 2 (also defines study-design dates)
│   ├── analysis.py          ← Phases 5–7: ITS, metrics, clustering, tests, ML check
│   └── visualization.py     ← Phases 3–4: all 20 figures
├── results/
│   ├── figures/             ← 20 PNG charts (200 dpi)
│   └── tables/              ← 17 CSV/JSON tables (key_results.json = every number used in text)
├── research/
│   ├── research_gap.md      ← literature comparison table, 4 candidate gaps, recommendation
│   ├── research_proposal.md ← 15-section research design
│   └── references.md        ← 18 checked academic sources + 4 grey-literature items
├── paper/research_paper.docx            ← full research paper (15 pages)
├── presentation/research_presentation.pptx  ← 18 slides with speaker notes
├── tools/                   ← scripts that build the notebooks, paper and slides
├── requirements.txt
└── README.md
```

## How to reproduce

```bash
pip install -r requirements.txt
python src/data_cleaning.py     # ~10 s  → data/processed/, data-quality tables
python src/analysis.py          # ~1 min → results/tables/
python src/visualization.py     # ~30 s  → results/figures/
jupyter notebook notebooks/     # optional: step-by-step walkthrough
# optional, needs Node.js with the npm packages docx and pptxgenjs:
node tools/build_paper.js ; node tools/build_deck.js
```
Paths are relative to the project root. The random seed is 42, so results are deterministic.

## Key methodological decisions

| Decision | Reason |
|---|---|
| Original file never modified | Reproducibility; required by the brief |
| Nothing imputed or deleted | No missing values or duplicates were found (checked) |
| Data after 11 Apr 2021 excluded (13.8% of rows; kept and flagged) | Uninterrupted decline to the end of the file, typical of incomplete data collection |
| 31 outlier hours flagged, not removed | Spikes can be real; a sensitivity test changed depth by at most 0.6 points |
| Each series indexed to its own Jan–Feb 2020 mean | Series differ about 475× in size |
| Rhythm features from the baseline only | Avoids circular reasoning and data leakage |
| Repeated stratified 5-fold CV instead of a single train/val/test split | n = 235 is too small for a stable single hold-out |
| No pie charts | No variable is a meaningful part-of-whole |
| No claims about Amazon vs Google | The publisher does not provide this mapping |

## Honest reporting notes

- **H2 (shock depth is bimodal) was not supported** (dip test p = 0.88); this is reported as a negative result.
- The dates of the Google review pause come from **trade-press sources** (Search Engine Land, Search Engine Roundtable, Birdeye), clearly labelled as grey literature.
- The shell could not reach the Crossref API directly, so DOIs were checked through the web fetch tool and publisher, PubMed, NBER and arXiv pages instead.
- The time zone of the timestamps is not documented; hours are relative.

---

### Кратко по-русски

Проект изучает, как активность онлайн-отзывов (235 почасовых рядов Amazon/Google) изменилась во время COVID-19. Основные выводы: общая активность упала примерно на 74%, причём падение началось **до** паузы Google в публикации отзывов. Восстановление неполное (медиана в конце 2020 года — 72% от нормы). Найдены два типа траекторий: «восстановление» и «затяжной спад». Ряды с высокой активностью в выходные и вечером **до** пандемии упали сильнее и восстановились хуже; ритм до пандемии предсказывает сильный спад (AUC 0,93–0,96). Это корреляции, а не доказанная причинность: категории анонимны, нет данных за 2019 год, а пауза Google совпадает по времени с шоком.
