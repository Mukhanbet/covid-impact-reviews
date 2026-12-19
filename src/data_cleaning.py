"""
data_cleaning.py
================
Step 2 of the research pipeline: cleaning and preprocessing.

Dataset: "Amazon Product and Google Locations Reviews" (UCI ML Repository #1276,
DOI 10.24432/C5SP7K). Hourly counts of reviews for 235 anonymous category series.

Main decisions (each one is explained in the README and the paper):
  * The original CSV is NEVER modified. All outputs go to data/processed/.
  * `Unnamed: 0` is a leftover row index -> dropped (carries no information).
  * `ds` text -> datetime; `y` float -> integer count (all values are whole numbers).
  * No missing values or duplicates exist, so nothing is imputed or removed;
    this is verified, not assumed.
  * The first calendar day (2020-01-01) starts at 08:00, so it is a partial day
    and is excluded from DAILY aggregates.
  * The last weeks of the file show an uninterrupted decline to the end of the
    data (likely a data-collection / right-truncation artefact). We detect it
    with a transparent rule and exclude it from the analysis window, while
    keeping it in the cleaned file with a flag.
  * Outliers are FLAGGED, not deleted: large spikes in review counts are
    plausible real events (e.g. sales, viral items). Sensitivity is checked later.

Run:  python src/data_cleaning.py   (from the project root)
"""
from pathlib import Path
import json

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# Paths and study-design constants (shared with the other modules)
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "original" / "y_amazon-google-large.csv"
PROC_DIR = ROOT / "data" / "processed"
TABLE_DIR = ROOT / "results" / "tables"
FIG_DIR = ROOT / "results" / "figures"

# Pre-pandemic baseline: full weeks before any COVID-19 disruption in the data.
BASELINE_START = pd.Timestamp("2020-01-06")   # first Monday with full days
BASELINE_END = pd.Timestamp("2020-02-29")
# Reference date for the start of the US pandemic response (national emergency
# declared 13 March 2020). Used as the interruption point in segmented regression.
INTERVENTION_DATE = pd.Timestamp("2020-03-13")
# Reported start of Google's pause on publishing new local reviews (trade press,
# see research/references.md). Used to split the decline into two stages.
GOOGLE_PAUSE_DATE = pd.Timestamp("2020-03-20")
# Window in which we search for each series' trough.
TROUGH_SEARCH = (pd.Timestamp("2020-03-01"), pd.Timestamp("2020-06-30"))
# Window used to measure the "new normal" after the first wave.
RECOVERY_WINDOW = (pd.Timestamp("2020-09-01"), pd.Timestamp("2020-12-31"))


def load_raw(path: Path = RAW_FILE) -> pd.DataFrame:
    """Load the original CSV exactly as delivered."""
    return pd.read_csv(path)


def quality_report(raw: pd.DataFrame) -> dict:
    """Collect the data-quality facts that justify each cleaning step."""
    ds = pd.to_datetime(raw["ds"])
    tmp = raw.assign(ds=ds).sort_values(["unique_id", "ds"])
    steps = tmp.groupby("unique_id")["ds"].diff().dropna()
    per_series = tmp.groupby("unique_id").size()
    ids = sorted(raw["unique_id"].unique())
    rep = {
        "rows": int(len(raw)),
        "columns": list(raw.columns),
        "n_series": int(raw["unique_id"].nunique()),
        "id_min": int(min(ids)), "id_max": int(max(ids)),
        "missing_ids_in_range": sorted(set(range(min(ids), max(ids) + 1)) - set(ids)),
        "missing_values": {c: int(v) for c, v in raw.isna().sum().items()},
        "duplicate_rows": int(raw.duplicated().sum()),
        "duplicate_id_timestamp": int(raw.duplicated(["unique_id", "ds"]).sum()),
        "rows_per_series_min": int(per_series.min()),
        "rows_per_series_max": int(per_series.max()),
        "start": str(ds.min()), "end": str(ds.max()),
        "all_steps_one_hour": bool((steps == pd.Timedelta("1h")).all()),
        "y_all_integer": bool((raw["y"] % 1 == 0).all()),
        "y_negative": int((raw["y"] < 0).sum()),
        "y_zero_share": float((raw["y"] == 0).mean()),
        "y_min": float(raw["y"].min()), "y_median": float(raw["y"].median()),
        "y_mean": float(raw["y"].mean()), "y_max": float(raw["y"].max()),
        "index_column_contiguous": bool(
            (raw["Unnamed: 0"].diff().dropna() == 1).all()) if "Unnamed: 0" in raw else None,
    }
    return rep


def basic_clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Fix types, drop the meaningless index, sort."""
    df = raw.drop(columns=["Unnamed: 0"], errors="ignore").copy()
    df["ds"] = pd.to_datetime(df["ds"])
    df["y"] = df["y"].astype("int32")          # verified to be whole numbers
    df["unique_id"] = df["unique_id"].astype("int16")
    df = df.sort_values(["unique_id", "ds"]).reset_index(drop=True)
    return df


def detect_truncation(df: pd.DataFrame) -> tuple[pd.Timestamp, pd.Series]:
    """
    Detect the end-of-file decline.
    Rule: walk backwards from the last complete week while every week is lower
    than the week before it. The first week of that uninterrupted decline marks
    the start of unreliable data. Returns (last reliable timestamp, weekly totals).
    """
    weekly = df.set_index("ds")["y"].resample("W-SUN").sum()
    weekly = weekly.iloc[1:-1]          # drop partial first/last weeks
    i = len(weekly) - 1
    while i > 0 and weekly.iloc[i - 1] > weekly.iloc[i]:
        i -= 1
    peak_week_end = weekly.index[i]      # last week before the monotonic decline
    last_reliable = peak_week_end + pd.Timedelta(hours=23)
    return last_reliable, weekly


def flag_outliers(df: pd.DataFrame, window: int = 169, z_thresh: float = 6.0) -> pd.Series:
    """
    Flag hourly spikes with a robust (median/MAD) z-score on log1p(y) relative to a
    centred one-week rolling median within each series. Log scale is used because
    counts are strongly right-skewed. Flags only -- nothing is deleted.
    """
    logy = np.log1p(df["y"].astype(float))
    g = logy.groupby(df["unique_id"])
    med = g.transform(lambda s: s.rolling(window, center=True, min_periods=24).median())
    resid = logy - med
    mad = resid.groupby(df["unique_id"]).transform(lambda s: (s - s.median()).abs().median())
    z = 0.6745 * resid / mad.replace(0, np.nan)
    return (z.abs() > z_thresh).fillna(False)


def daily_aggregate(df: pd.DataFrame) -> pd.DataFrame:
    """Sum hourly counts to full calendar days (partial first day excluded)."""
    d = df[df["ds"] >= df["ds"].min().normalize() + pd.Timedelta(days=1)]
    daily = (d.groupby(["unique_id", d["ds"].dt.normalize()])["y"].sum()
               .rename("y").reset_index().rename(columns={"ds": "date"}))
    return daily


def add_baseline_index(daily: pd.DataFrame) -> pd.DataFrame:
    """
    Normalisation: express each day as % of the series' own pre-pandemic baseline
    mean. Series differ ~270x in size, so raw counts cannot be compared; the
    baseline index (100 = normal) makes COVID-19 effects comparable across series.
    """
    base = (daily[(daily["date"] >= BASELINE_START) & (daily["date"] <= BASELINE_END)]
            .groupby("unique_id")["y"].mean().rename("baseline_daily_mean"))
    out = daily.merge(base, on="unique_id")
    out["index_vs_baseline"] = 100 * out["y"] / out["baseline_daily_mean"]
    return out


def run() -> dict:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    raw = load_raw()
    rep = quality_report(raw)

    df = basic_clean(raw)
    last_reliable, weekly = detect_truncation(df)
    df["in_analysis_window"] = df["ds"] <= last_reliable
    df["outlier_flag"] = flag_outliers(df)

    # Hourly cleaned data (parquet = compact, keeps dtypes)
    df.to_parquet(PROC_DIR / "reviews_hourly_clean.parquet", index=False)

    # Daily data, analysis window only, with baseline index
    daily = daily_aggregate(df[df["in_analysis_window"]])
    daily = add_baseline_index(daily)
    daily.to_csv(PROC_DIR / "reviews_daily_clean.csv", index=False)

    rep.update({
        "truncation_last_reliable_timestamp": str(last_reliable),
        "rows_excluded_truncation": int((~df["in_analysis_window"]).sum()),
        "share_excluded_truncation": float((~df["in_analysis_window"]).mean()),
        "outliers_flagged": int(df["outlier_flag"].sum()),
        "outlier_share": float(df["outlier_flag"].mean()),
        "series_with_outliers": int(df.loc[df["outlier_flag"], "unique_id"].nunique()),
        "daily_rows": int(len(daily)),
        "daily_first_date": str(daily["date"].min().date()),
        "daily_last_date": str(daily["date"].max().date()),
    })
    # Longest run of zero hours per series (possible outages)
    z = df["y"].eq(0)
    runs = z.groupby([df["unique_id"], (~z).groupby(df["unique_id"]).cumsum()]).sum()
    longest = runs.groupby(level=0).max()
    rep["max_zero_run_hours"] = int(longest.max())
    rep["series_with_zero_run_ge_12h"] = int((longest >= 12).sum())

    with open(TABLE_DIR / "data_quality_report.json", "w") as f:
        json.dump(rep, f, indent=2)
    pd.Series({k: (json.dumps(v) if isinstance(v, (list, dict)) else v)
               for k, v in rep.items()}, name="value").to_csv(
        TABLE_DIR / "data_quality_report.csv", index_label="check")
    weekly.rename("weekly_total_reviews").to_csv(TABLE_DIR / "weekly_totals_all_series.csv")
    return rep


if __name__ == "__main__":
    report = run()
    for k, v in report.items():
        print(f"{k:40s} {v}")
