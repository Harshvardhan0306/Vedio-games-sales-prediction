"""Cached dataset helpers for the analytics dashboard."""

from __future__ import annotations

import json
import os
from functools import lru_cache

import pandas as pd

RAW_PATH = os.path.join("data", "raw", "vgsales.csv")
METRICS_PATH = os.path.join("artifacts", "model_metrics.json")
PUBLISHER_MAP_PATH = os.path.join("artifacts", "publisher_map.json")


@lru_cache(maxsize=1)
def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(RAW_PATH)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    for col in ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["Publisher"] = df["Publisher"].fillna("Unknown")
    return df


def reload_dataset() -> pd.DataFrame:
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
        pubs = list(mapping.get("top_publishers", []))
        other = mapping.get("other_label", "Other")
        if other not in pubs:
            pubs.append(other)
        return pubs
    df = load_dataset()
    return df["Publisher"].value_counts().head(40).index.tolist()


def filter_frame(
    df: pd.DataFrame,
    year_min=None,
    year_max=None,
    platform=None,
    genre=None,
    publisher=None,
) -> pd.DataFrame:
    out = df
    if year_min is not None:
        out = out[out["Year"].fillna(-1) >= float(year_min)]
    if year_max is not None:
        out = out[out["Year"].fillna(9999) <= float(year_max)]
    if platform:
        out = out[out["Platform"] == platform]
    if genre:
        out = out[out["Genre"] == genre]
    if publisher:
        out = out[out["Publisher"] == publisher]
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
            ["Name", "Platform", "Year", "Publisher", "Global_Sales"]
        ]
        .fillna({"Year": 0})
        .assign(Year=lambda x: x["Year"].astype(int))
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

    return {
        "yearly": {
            "years": yearly["Year"].tolist(),
            "sales": yearly["Global_Sales"].round(2).tolist(),
        },
        "top_games": top_games,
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


def analytics_payload(
    year_min=None,
    year_max=None,
    platform=None,
    genre=None,
    publisher=None,
) -> dict:
    df = filter_frame(
        load_dataset(), year_min, year_max, platform, genre, publisher
    )
    yearly_df = df.dropna(subset=["Year"]).copy()
    if len(yearly_df):
        yearly_df["Year"] = yearly_df["Year"].astype(int)
        yearly = yearly_df.groupby("Year")["Global_Sales"].sum().sort_index()
    else:
        yearly = pd.Series(dtype=float)
    return {
        "kpis": overview_kpis(df),
        "count": int(len(df)),
        "platform": _group_sum(df, "Platform"),
        "genre": _group_sum(df, "Genre"),
        "publisher": _group_sum(df, "Publisher", 15),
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
        "distribution": df["Global_Sales"].clip(upper=10).round(3).tolist()[:5000],
    }


def _group_sum(df: pd.DataFrame, col: str, top: int | None = None) -> dict:
    series = df.groupby(col)["Global_Sales"].sum().sort_values(ascending=False)
    if top:
        series = series.head(top)
    return {"labels": series.index.tolist(), "values": series.round(2).tolist()}


def explore_games(
    q: str = "",
    platform: str | None = None,
    genre: str | None = None,
    publisher: str | None = None,
    year_min=None,
    year_max=None,
    sort_by: str = "Global_Sales",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    df = filter_frame(
        load_dataset(), year_min, year_max, platform, genre, publisher
    )
    if q:
        mask = df["Name"].str.contains(q, case=False, na=False)
        df = df[mask]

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
    chunk["Year"] = chunk["Year"].apply(lambda x: int(x) if pd.notna(x) else None)

    return {
        "total": int(total),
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


def dataset_profile() -> dict:
    df = load_dataset()
    missing = df.isnull().sum()
    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing": {c: int(v) for c, v in missing.items() if v > 0},
        "duplicates": int(df.duplicated().sum()),
        "describe": json.loads(
            df[["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales", "Year"]]
            .describe()
            .round(3)
            .to_json()
        ),
        "source": "Kaggle — Video Game Sales (Gregory Smith / VGChartz)",
        "target": "Global_Sales",
        "model_features": ["Platform", "Year", "Genre", "Publisher"],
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

    return {
        "count": int(len(pool)),
        "mean": float(pool["Global_Sales"].mean()),
        "median": float(pool["Global_Sales"].median()),
        "p75": float(pool["Global_Sales"].quantile(0.75)),
        "top": pool.nlargest(5, "Global_Sales")[
            ["Name", "Year", "Global_Sales"]
        ]
        .assign(Year=lambda x: x["Year"].apply(lambda v: int(v) if pd.notna(v) else None))
        .to_dict(orient="records"),
    }
