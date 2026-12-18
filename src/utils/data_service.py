"""Cached dataset helpers for the analytics dashboard."""

from __future__ import annotations

import json
import os
from functools import lru_cache

import pandas as pd

RAW_PATH = os.path.join("data", "raw", "vgsales.csv")
METRICS_PATH = os.path.join("artifacts", "metrics.json")
PUBLISHER_MAP_PATH = os.path.join("artifacts", "publisher_map.json")


@lru_cache(maxsize=1)
def load_raw_missing() -> dict[str, int]:
    raw = pd.read_csv(RAW_PATH)
    missing = raw.isnull().sum()
    return {c: int(v) for c, v in missing.items() if v > 0}


@lru_cache(maxsize=1)
def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(RAW_PATH)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    for col in ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["Publisher"] = df["Publisher"].fillna("Unknown")
    return df


def reload_dataset() -> pd.DataFrame:
    load_raw_missing.cache_clear()
    load_dataset.cache_clear()
    return load_dataset()


def load_metrics() -> dict:
    if not os.path.exists(METRICS_PATH):
        return {}
    with open(METRICS_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_publisher_choices() -> list[str]:
    if os.path.exists(PUBLISHER_MAP_PATH):
        with open(PUBLISHER_MAP_PATH, encoding="utf-8") as f:
            mapping = json.load(f)
        publishers = list(mapping.get("top_publishers", []))[:30]
    else:
        publishers = load_dataset()["Publisher"].value_counts().head(30).index.tolist()
    return publishers + ["Other"]


def filter_frame(
    df: pd.DataFrame,
    year_min=None,
    year_max=None,
    platform=None,
    genre=None,
    publisher=None,
    include_unknown_year: bool = True,
) -> pd.DataFrame:
    out = df
    if platform:
        out = out[out["Platform"] == platform]
    if genre:
        out = out[out["Genre"] == genre]
    if publisher:
        out = out[out["Publisher"] == publisher]
    has_year_bounds = year_min is not None or year_max is not None
    if has_year_bounds or not include_unknown_year:
        known = out["Year"].notna()
        cond = known.copy()
        if year_min is not None:
            cond &= out["Year"] >= float(year_min)
        if year_max is not None:
            cond &= out["Year"] <= float(year_max)
        if include_unknown_year:
            out = out[cond | ~known]
        else:
            out = out[cond]
    return out


def overview_kpis(df: pd.DataFrame | None = None) -> dict:
    df = load_dataset() if df is None else df
    if df is None or len(df) == 0:
        return {
            "total_games": 0,
            "total_global_sales": 0.0,
            "avg_global_sales": 0.0,
            "platforms": 0,
            "genres": 0,
            "publishers": 0,
            "year_min": None,
            "year_max": None,
        }
    return {
        "total_games": int(len(df)),
        "total_global_sales": float(df["Global_Sales"].sum()),
        "avg_global_sales": float(df["Global_Sales"].mean()),
        "platforms": int(df["Platform"].nunique()),
        "genres": int(df["Genre"].nunique()),
        "publishers": int(df["Publisher"].nunique()),
        "year_min": int(df["Year"].min()) if df["Year"].notna().any() else None,
        "year_max": int(df["Year"].max()) if df["Year"].notna().any() else None,
    }


def overview_charts(df: pd.DataFrame | None = None) -> dict:
    df = load_dataset() if df is None else df

    yearly_df = df.dropna(subset=["Year"]).copy()
    yearly_df["Year"] = yearly_df["Year"].astype(int)
    yearly = (
        yearly_df.groupby("Year", as_index=False)["Global_Sales"]
        .sum()
    )

    top_games = (
        df.nlargest(10, "Global_Sales")[
            ["Rank", "Name", "Platform", "Year", "Publisher", "Global_Sales", "NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"]
        ]
        .assign(Year=lambda x: x["Year"].apply(lambda y: int(y) if pd.notna(y) else None))
        .to_dict(orient="records")
    )

    by_genre = (
        df.groupby("Genre")["Global_Sales"].sum().sort_values(ascending=False).head(12)
    )
    by_platform = (
        df.groupby("Platform")["Global_Sales"]
        .sum()
        .sort_values(ascending=False)
        .head(12)
    )
    by_publisher = (
        df.groupby("Publisher")["Global_Sales"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )

    regional = {
        "NA_Sales": float(df["NA_Sales"].sum()),
        "EU_Sales": float(df["EU_Sales"].sum()),
        "JP_Sales": float(df["JP_Sales"].sum()),
        "Other_Sales": float(df["Other_Sales"].sum()),
    }

    recent_years = (
        yearly_df[yearly_df["Year"] <= 2016]
        .groupby("Year")
        .agg(games=("Name", "size"), sales=("Global_Sales", "sum"), avg=("Global_Sales", "mean"))
        .sort_index()
        .tail(12)
    )
    sparklines = {
        "games": recent_years["games"].astype(int).tolist(),
        "sales": recent_years["sales"].round(2).tolist(),
        "avg": recent_years["avg"].round(3).tolist(),
    }

    return {
        "yearly": {
            "years": yearly["Year"].tolist(),
            "sales": yearly["Global_Sales"].round(2).tolist(),
        },
        "top_games": top_games,
        "top_games_chart": {
            "labels": [g["Name"] for g in top_games],
            "values": [round(float(g["Global_Sales"]), 2) for g in top_games],
            "platforms": [g["Platform"] for g in top_games],
        },
        "spark_years": recent_years.index.tolist(),
        "sparklines": sparklines,
        "genre": {"labels": by_genre.index.tolist(), "values": by_genre.round(2).tolist()},
        "platform": {
            "labels": by_platform.index.tolist(),
            "values": by_platform.round(2).tolist(),
        },
        "publisher": {
            "labels": by_publisher.index.tolist(),
            "values": by_publisher.round(2).tolist(),
        },
        "regional": regional,
    }


def _distribution_bins(series: pd.Series) -> dict:
    edges = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 7.5, 10.0]
    labels = [
        "0–0.5M", "0.5–1M", "1–1.5M", "1.5–2M", "2–2.5M",
        "2.5–3M", "3–4M", "4–5M", "5–7.5M", "7.5–10M", "10M+",
    ]
    counts = [0] * len(labels)
    if len(series):
        vals = series.to_numpy(dtype=float)
        for idx in range(len(edges) - 1):
            lo, hi = edges[idx], edges[idx + 1]
            if idx == 0:
                counts[idx] = int(((vals >= lo) & (vals <= hi)).sum())
            else:
                counts[idx] = int(((vals > lo) & (vals <= hi)).sum())
        counts[-1] = int((vals > 10.0).sum())
    return {"labels": labels, "counts": counts}


def analytics_payload(
    year_min=None,
    year_max=None,
    platform=None,
    genre=None,
    publisher=None,
    include_unknown_year: bool = True,
) -> dict:
    source = load_dataset()
    df = filter_frame(source, year_min, year_max, platform, genre, publisher, include_unknown_year)
    genre_frame = filter_frame(source, year_min, year_max, platform, None, publisher, include_unknown_year)
    platform_frame = filter_frame(source, year_min, year_max, None, genre, publisher, include_unknown_year)
    unknown_base = filter_frame(source, None, None, platform, genre, publisher, True)
    unknown_year_total = int(unknown_base["Year"].isna().sum())
    unknown_year_hidden = 0 if include_unknown_year else unknown_year_total

    yearly_df = df.dropna(subset=["Year"]).copy()
    if len(yearly_df):
        yearly_df["Year"] = yearly_df["Year"].astype(int)
        yearly = yearly_df.groupby("Year")["Global_Sales"].sum().sort_index()
    else:
        yearly = pd.Series(dtype=float)

    landscape_platforms = (
        df.groupby("Platform")["Global_Sales"].sum().sort_values(ascending=False).index.tolist()
    )
    landscape_df = df[df["Platform"].isin(landscape_platforms)]
    landscape = (
        landscape_df.groupby(["Platform", "Genre"], as_index=False)
        .agg(sales=("Global_Sales", "sum"), games=("Name", "size"))
        .to_dict(orient="records")
    )
    all_genres = (
        df.groupby("Genre")["Global_Sales"].sum().sort_values(ascending=False).index.tolist()
        if len(df)
        else sorted(source["Genre"].dropna().unique().tolist())
    )
    return {
        "kpis": overview_kpis(df),
        "count": int(len(df)),
        "unknown_year_total": unknown_year_total,
        "unknown_year_hidden": unknown_year_hidden,
        "platform": _group_sum(platform_frame, "Platform"),
        "genre": _group_sum(genre_frame, "Genre"),
        "publisher": _publisher_sales(df),
        "landscape": landscape,
        "landscape_platforms": landscape_platforms,
        "all_genres": all_genres,
        "yearly": {
            "years": yearly.index.tolist(),
            "sales": yearly.round(2).tolist(),
        },
        "regional": {
            "NA_Sales": float(df["NA_Sales"].sum()),
            "EU_Sales": float(df["EU_Sales"].sum()),
            "JP_Sales": float(df["JP_Sales"].sum()),
            "Other_Sales": float(df["Other_Sales"].sum()),
        },
        "distribution": df["Global_Sales"].round(3).tolist(),
        "distribution_binned": _distribution_bins(df["Global_Sales"]),
    }


def _group_sum(df: pd.DataFrame, col: str, top: int | None = None) -> dict:
    series = df.groupby(col)["Global_Sales"].sum().sort_values(ascending=False)
    if top:
        series = series.head(top)
    return {"labels": series.index.tolist(), "values": series.round(2).tolist()}


def _publisher_sales(df: pd.DataFrame) -> dict:
    grouped = (
        df.groupby("Publisher")
        .agg(games=("Publisher", "size"), sales=("Global_Sales", "sum"))
        .sort_values("sales", ascending=False)
        .head(10)
    )
    return {
        "labels": grouped.index.tolist(),
        "values": grouped["sales"].round(2).tolist(),
        "counts": grouped["games"].astype(int).tolist(),
    }


def explore_games(
    q: str = "",
    platform: str | None = None,
    genre: str | None = None,
    publisher: str | None = None,
    year_min=None,
    year_max=None,
    include_unknown_year: bool = True,
    favorites: list[int] | None = None,
    sort_by: str = "Global_Sales",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 25,
) -> dict:
    source = load_dataset()
    base = filter_frame(source, None, None, platform, genre, publisher, True)
    if q:
        base = base[base["Name"].str.contains(q, case=False, na=False, regex=False)]
    if favorites is not None:
        fav_set = set(favorites)
        base = base[base["Rank"].isin(fav_set)]

    unknown_year_total = int(base["Year"].isna().sum())
    df = filter_frame(base, year_min, year_max, None, None, None, include_unknown_year)
    unknown_year_hidden = 0 if include_unknown_year else unknown_year_total

    allowed = {
        "Name",
        "Platform",
        "Year",
        "Genre",
        "Publisher",
        "NA_Sales",
        "EU_Sales",
        "JP_Sales",
        "Other_Sales",
        "Global_Sales",
    }
    if sort_by not in allowed:
        sort_by = "Global_Sales"
    ascending = sort_dir.lower() == "asc"
    df = df.sort_values(by=sort_by, ascending=ascending, na_position="last")

    total = len(df)
    page = max(1, int(page))
    page_size = min(max(5, int(page_size)), 100)
    start = (page - 1) * page_size
    end = start + page_size
    chunk = df.iloc[start:end].copy()
    chunk["Year"] = chunk["Year"].astype("Int64").astype(object).where(chunk["Year"].notna(), None)

    return {
        "sales_summary": {
            "titles": int(df["Name"].nunique()),
            "global": round(float(df["Global_Sales"].sum()), 2),
            "regions": [round(float(df[c].sum()), 2) for c in ("NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales")],
        },
        "total": int(total),
        "unknown_year_hidden": unknown_year_hidden,
        "unknown_year_total": unknown_year_total,
        "page": page,
        "page_size": page_size,
        "pages": int((total + page_size - 1) // page_size) if total else 0,
        "rows": chunk[
            [
                "Rank",
                "Name",
                "Platform",
                "Year",
                "Genre",
                "Publisher",
                "NA_Sales",
                "EU_Sales",
                "JP_Sales",
                "Other_Sales",
                "Global_Sales",
            ]
        ].to_dict(orient="records"),
    }


def game_detail(rank: int | None = None, name: str | None = None, platform: str | None = None) -> dict | None:
    df = load_dataset()
    match = pd.DataFrame()
    if rank is not None:
        match = df[df["Rank"] == int(rank)]
    if match.empty and name:
        sub = df[df["Name"].str.lower() == str(name).strip().lower()]
        if platform and not sub.empty:
            plat_sub = sub[sub["Platform"] == platform]
            if not plat_sub.empty:
                sub = plat_sub
        match = sub.nlargest(1, "Global_Sales")
    if match.empty:
        return None
    row = match.iloc[0]
    genre_pool = df[df["Genre"] == row["Genre"]]
    platform_pool = df[df["Platform"] == row["Platform"]]
    genre_rank = int((genre_pool["Global_Sales"] > row["Global_Sales"]).sum() + 1)
    platform_rank = int((platform_pool["Global_Sales"] > row["Global_Sales"]).sum() + 1)
    return {
        "Rank": int(row["Rank"]),
        "Name": str(row["Name"]),
        "Platform": str(row["Platform"]),
        "Year": int(row["Year"]) if pd.notna(row["Year"]) else None,
        "Genre": str(row["Genre"]),
        "Publisher": str(row["Publisher"]),
        "NA_Sales": float(row["NA_Sales"]),
        "EU_Sales": float(row["EU_Sales"]),
        "JP_Sales": float(row["JP_Sales"]),
        "Other_Sales": float(row["Other_Sales"]),
        "Global_Sales": float(row["Global_Sales"]),
        "genre_rank": genre_rank,
        "genre_total": int(len(genre_pool)),
        "platform_rank": platform_rank,
        "platform_total": int(len(platform_pool)),
    }


def find_actual_game(name: str, platform: str | None = None) -> dict | None:
    df = load_dataset()
    clean = str(name or "").strip().lower()
    if not clean:
        return None
    sub = df[df["Name"].str.lower() == clean]
    if sub.empty:
        return None
    if platform:
        plat_sub = sub[sub["Platform"] == platform]
        if plat_sub.empty:
            return None
        sub = plat_sub
    row = sub.nlargest(1, "Global_Sales").iloc[0]
    return {
        "Rank": int(row["Rank"]),
        "Name": str(row["Name"]),
        "Platform": str(row["Platform"]),
        "Year": int(row["Year"]) if pd.notna(row["Year"]) else None,
        "Global_Sales": float(row["Global_Sales"]),
    }


def neutral_baseline() -> dict:
    df = load_dataset()
    return {
        "Name": "Untitled Game",
        "Platform": str(df["Platform"].mode().iloc[0]),
        "Year": int(df["Year"].median()),
        "Genre": str(df["Genre"].mode().iloc[0]),
        "Publisher": str(df["Publisher"].mode().iloc[0]),
    }


def dataset_profile() -> dict:
    df = load_dataset()
    raw_missing = load_raw_missing()
    total_cells = int(df.shape[0] * df.shape[1])
    total_missing = int(sum(raw_missing.values()))
    completeness = round(((total_cells - total_missing) / max(1, total_cells)) * 100, 2)
    raw_df = pd.read_csv(RAW_PATH)
    examples = {}
    for col in raw_df.columns:
        samples = raw_df[col].dropna().unique()[:3].tolist()
        examples[col] = ", ".join(
            str(int(v)) if col in ("Rank", "Year") and isinstance(v, (int, float)) else str(v)
            for v in samples
        )
    yearly_counts = (
        df.dropna(subset=["Year"])
        .assign(Year=lambda x: x["Year"].astype(int))
        .groupby("Year")
        .size()
        .sort_index()
    )
    platform_counts = df["Platform"].value_counts()
    genre_counts = df["Genre"].value_counts()
    corr_cols = ["Year", "NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]
    corr = df[corr_cols].corr().round(2)

    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing": raw_missing,
        "total_missing": total_missing,
        "completeness": completeness,
        "examples": examples,
        "duplicates": int(df.duplicated().sum()),
        "describe": json.loads(
            df[["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales", "Year"]]
            .describe()
            .round(3)
            .to_json()
        ),
        "distributions": {
            "year": {"labels": yearly_counts.index.tolist(), "values": yearly_counts.astype(int).tolist()},
            "platform": {"labels": platform_counts.index.tolist(), "values": platform_counts.astype(int).tolist()},
            "genre": {"labels": genre_counts.index.tolist(), "values": genre_counts.astype(int).tolist()},
            "sales_binned": _distribution_bins(df["Global_Sales"]),
        },
        "correlation": {
            "labels": corr_cols,
            "z": corr.values.tolist(),
        },
        "source": "Kaggle — Video Game Sales (Gregory Smith / VGChartz)",
        "license": "Open public research dataset (VGChartz scrape; educational & analytical use)",
        "target": "Global_Sales",
        "model_features": ["Name", "Platform", "Year", "Genre", "Publisher"],
        "leakage_excluded": ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"],
    }


def comparable_history(platform: str, genre: str, publisher: str, year: int) -> dict:
    df = load_dataset()
    same = df[
        (df["Platform"] == platform)
        & (df["Genre"] == genre)
        & (df["Publisher"] == publisher)
    ]
    near_year = same[same["Year"].between(year - 3, year + 3, inclusive="both")]
    pool = near_year if len(near_year) >= 3 else same
    if pool.empty:
        pool = df[(df["Platform"] == platform) & (df["Genre"] == genre)]
    if pool.empty:
        return {"count": 0, "mean": None, "median": None, "p75": None, "top": []}

    top_games = pool.nlargest(5, "Global_Sales")
    return {
        "count": int(len(pool)),
        "mean": float(pool["Global_Sales"].mean()),
        "median": float(pool["Global_Sales"].median()),
        "p75": float(pool["Global_Sales"].quantile(0.75)),
        "top": [
            {
                "Name": row["Name"],
                "Year": int(row["Year"]) if pd.notna(row["Year"]) else None,
                "Global_Sales": float(row["Global_Sales"]),
            }
            for _, row in top_games.iterrows()
        ],
    }
