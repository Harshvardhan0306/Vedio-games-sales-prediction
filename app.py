import json
from hashlib import sha256
from pathlib import Path
import os
from datetime import date
import secrets
import sys

import pandas as pd
from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from src.logger import logging
from src.utils.market import forecast_context
from src.config.allowed_models import ALLOWED_MODELS
from src.exception import CustomException
from src.pipeline.predict_pipeline import CustomData, PredictPipeline
from src.utils.data_service import (
    RAW_PATH,
    analytics_payload,
    comparable_history,
    dataset_profile,
    explore_games,
    filter_frame,
    find_actual_game,
    game_detail,
    load_dataset,
    load_metrics,
    load_publisher_choices,
    overview_charts,
    overview_kpis,
)

from src.utils.dashboard import dashboard, shapley

app = Flask(__name__)
app.register_blueprint(dashboard)


def _m_copies(million_copies: float, digits: int = 2) -> str:
    return f"{float(million_copies):,.{digits}f}M copies"


def _compact_copies(million_copies: float) -> str:
    val = float(million_copies)
    if val >= 1000:
        return f"{val / 1000:.2f}B copies"
    return f"{val:,.2f}M copies"


def _plain_year(year) -> str:
    if year is None or pd.isna(year):
        return "—"
    return str(int(round(float(year))))


def _plain_num(value: float, digits: int = 2) -> str:
    return f"{float(value):,.{digits}f}"


app.jinja_env.filters["m_copies"] = _m_copies
app.jinja_env.filters["compact_copies"] = _compact_copies
app.jinja_env.filters["plain_year"] = _plain_year
app.jinja_env.filters["plain_num"] = _plain_num


def _filter_options():
    df = load_dataset()
    years = sorted(int(y) for y in df["Year"].dropna().unique())
    top_pubs = [p for p in load_publisher_choices() if p != "Other"]
    top_set = set(top_pubs)
    other_pubs = sorted(p for p in df["Publisher"].dropna().unique() if p not in top_set)
    return {
        "platforms": sorted(df["Platform"].dropna().unique().tolist()),
        "genres": sorted(df["Genre"].dropna().unique().tolist()),
        "publishers": load_publisher_choices(),
        "all_publishers": top_pubs + other_pubs,
        "top_publishers": top_pubs,
        "unknown_year_count": int(df["Year"].isna().sum()),
        "years": years,
        "year_min": years[0] if years else 1980,
        "year_max": years[-1] if years else 2020,
    }


@app.context_processor
def inject_globals():
    return {
        "app_name": "Game Pulse",
        "app_tagline": "Global sales forecasting",
    }


# ─── Pages ───────────────────────────────────────────────────────────────────

@app.route("/studio")
def studio():
    return render_template("studio.html", active="studio")


@app.route("/")
def overview():
    return render_template(
        "overview.html",
        active="overview",
        kpis=overview_kpis(),
        charts=overview_charts(),
    )


@app.route("/analytics")
def analytics():
    opts = _filter_options()
    return render_template("analytics.html", active="analytics", **opts)


@app.route("/explorer")
def explorer():
    opts = _filter_options()
    return render_template("explorer.html", active="explorer", **opts)


@app.route("/predict", methods=["GET", "POST"])
def predict_page():
    opts = _filter_options()
    metrics = load_metrics()
    return render_template(
        "predict.html", max_year=date.today().year,
        active="predict",
        model_name=metrics.get("selected_model", "—"),
        model_choices=list(ALLOWED_MODELS),
        **opts,
    )


@app.route("/performance")
def performance():
    metrics = load_metrics()
    ranked = metrics.get("ranked_models") or []
    tied_with = None
    if len(ranked) >= 2:
        first, second = ranked[0], ranked[1]
        if (first.get("cv_r2_mean", 0) - second.get("cv_r2_mean", 0)) < first.get("cv_r2_std", 0):
            tied_with = second.get("name")
    benchmark = None
    root = Path(app.root_path) / "artifacts"
    report = root / "extra_trees_cv.json"
    train = root / "train.csv"
    curve = None
    curve_path = root / "learning_curve.json"
    if curve_path.exists() and train.exists():
        measured = json.loads(curve_path.read_text(encoding="utf8"))
        if (measured["train_hash"] == sha256(train.read_bytes()).hexdigest()
                and measured["winner"] == metrics.get("winner")
                and measured["params"] == metrics.get("best_params")):
            curve = measured
    if report.exists() and train.exists():
        candidate = json.loads(report.read_text(encoding="utf8"))
        if candidate["train_hash"] == sha256(train.read_bytes()).hexdigest():
            benchmark = candidate
    return render_template(
        "performance.html",
        active="performance",
        metrics=metrics,
        has_metrics=bool(metrics),
        tied_with=tied_with,
        benchmark=benchmark,
        curve=curve,
    )


@app.route("/dataset")
def dataset_page():
    return render_template(
        "dataset.html",
        active="dataset",
        profile=dataset_profile(),
    )


# ─── Health ──────────────────────────────────────────────────────────────────

@app.route("/health")
def health():
    artifacts_ok = (
        os.path.exists("artifacts/model.pkl")
        and os.path.exists("artifacts/preprocessor.pkl")
    )
    metrics = load_metrics()
    return jsonify(
        {
            "status": "ok",
            "artifacts_ready": artifacts_ok,
            "model": metrics.get("selected_model"),
            "test_r2": (metrics.get("test_metrics") or {}).get("r2"),
        }
    )


# ─── Analytics APIs ──────────────────────────────────────────────────────────

@app.route("/api/summary")
def api_summary():
    """Overview KPIs for count-up cards."""
    return jsonify(overview_kpis())


@app.route("/api/sales-over-time")
def api_sales_over_time():
    """Yearly global sales with optional filters."""
    df = load_dataset()
    year_min = request.args.get("year_min", type=float)
    year_max = request.args.get("year_max", type=float)
    platform = request.args.get("platform") or None
    genre = request.args.get("genre") or None
    df = filter_frame(df, year_min, year_max, platform, genre)

    yearly_df = df.dropna(subset=["Year"]).copy()
    if len(yearly_df):
        yearly_df["Year"] = yearly_df["Year"].astype(int)
        yearly = yearly_df.groupby("Year")["Global_Sales"].sum().sort_index()
    else:
        yearly = pd.Series(dtype=float)

    return jsonify(
        {
            "years": yearly.index.tolist(),
            "sales": yearly.round(2).tolist(),
        }
    )


@app.route("/api/genre-breakdown")
def api_genre_breakdown():
    """Sales by genre with optional filters."""
    df = load_dataset()
    year_min = request.args.get("year_min", type=float)
    year_max = request.args.get("year_max", type=float)
    platform = request.args.get("platform") or None
    genre = request.args.get("genre") or None
    df = filter_frame(df, year_min, year_max, platform, genre)

    by_genre = (
        df.groupby("Genre")["Global_Sales"]
        .sum()
        .sort_values(ascending=False)
    )
    return jsonify(
        {
            "labels": by_genre.index.tolist(),
            "values": by_genre.round(2).tolist(),
        }
    )


@app.route("/api/platform-leaderboard")
def api_platform_leaderboard():
    """Top platforms by global sales."""
    df = load_dataset()
    year_min = request.args.get("year_min", type=float)
    year_max = request.args.get("year_max", type=float)
    genre = request.args.get("genre") or None
    df = filter_frame(df, year_min, year_max, None, genre)

    by_platform = (
        df.groupby("Platform")["Global_Sales"]
        .sum()
        .sort_values(ascending=False)
    )
    return jsonify(
        {
            "labels": by_platform.index.tolist(),
            "values": by_platform.round(2).tolist(),
        }
    )


@app.route("/api/publishers")
def api_publishers():
    """Top publishers by global sales."""
    df = load_dataset()
    year_min = request.args.get("year_min", type=float)
    year_max = request.args.get("year_max", type=float)
    platform = request.args.get("platform") or None
    genre = request.args.get("genre") or None

    df = filter_frame(df, year_min, year_max, platform, genre, None)

    by_publisher = (
        df.groupby("Publisher")["Global_Sales"]
        .sum()
        .sort_values(ascending=False)
    )
    return jsonify(
        {
            "labels": by_publisher.index.tolist(),
            "values": by_publisher.round(2).tolist(),
        }
    )


@app.route("/api/whatif")
def api_whatif():
    """Predict sales across platforms for the same title and game config."""
    platform = request.args.get("platform") or ""
    genre = request.args.get("genre") or ""
    publisher = request.args.get("publisher") or ""
    name = request.args.get("name") or "Unknown Title"
    year = request.args.get("year", type=int)

    if not platform or not genre or not publisher or year is None:
        return jsonify({"error": "platform, genre, publisher, year required"}), 400

    if not os.path.exists("artifacts/model.pkl") or not os.path.exists(
        "artifacts/preprocessor.pkl"
    ):
        return jsonify({"error": "Model artifacts missing"}), 503

    df = load_dataset()
    platforms = sorted(df["Platform"].dropna().unique().tolist())
    frame = CustomData(platform, year, genre, publisher, name).to_dataframe()
    batch = pd.concat([frame] * len(platforms), ignore_index=True)
    batch["Platform"] = platforms
    predictions = PredictPipeline().predict_many(batch)
    results = [
        {"platform": p, "prediction": round(value, 3)}
        for p, value in zip(platforms, predictions, strict=True)
    ]

    results.sort(key=lambda x: x["prediction"], reverse=True)
    return jsonify(
        {
            "platform": platform,
            "name": name,
            "genre": genre,
            "publisher": publisher,
            "year": year,
            "results": results,
        }
    )


# ─── APIs ────────────────────────────────────────────────────────────────────

@app.route("/api/overview")
def api_overview():
    return jsonify({"kpis": overview_kpis(), "charts": overview_charts()})


@app.route("/api/analytics")
def api_analytics():
    include_unknown = request.args.get("include_unknown", "1") != "0"
    payload = analytics_payload(
        year_min=request.args.get("year_min", type=float),
        year_max=request.args.get("year_max", type=float),
        platform=request.args.get("platform") or None,
        genre=request.args.get("genre") or None,
        publisher=request.args.get("publisher") or None,
        include_unknown_year=include_unknown,
    )
    return jsonify(payload)


@app.route("/api/games")
def api_games():
    include_unknown = request.args.get("include_unknown", "1") != "0"
    fav_raw = request.args.get("favorites", "").strip()
    favorites = None
    if fav_raw:
        favorites = [int(x) for x in fav_raw.split(",") if x.strip().isdigit()]
    return jsonify(
        explore_games(
            q=request.args.get("q", ""),
            platform=request.args.get("platform") or None,
            genre=request.args.get("genre") or None,
            publisher=request.args.get("publisher") or None,
            year_min=request.args.get("year_min", type=float),
            year_max=request.args.get("year_max", type=float),
            include_unknown_year=include_unknown,
            favorites=favorites,
            sort_by=request.args.get("sort_by", "Global_Sales"),
            sort_dir=request.args.get("sort_dir", "desc"),
            page=request.args.get("page", 1, type=int),
            page_size=request.args.get("page_size", 25, type=int),
        )
    )


@app.route("/api/game-detail")
def api_game_detail():
    rank = request.args.get("rank", type=int)
    name = request.args.get("name") or None
    platform = request.args.get("platform") or None
    detail = game_detail(rank=rank, name=name, platform=platform)
    if not detail:
        return jsonify({"error": "Game not found."}), 404
    return jsonify(detail)


@app.route("/api/dataset-sample")
def api_dataset_sample():
    sample_df = pd.read_csv(RAW_PATH, nrows=100)
    csv_text = sample_df.to_csv(index=False)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=vgsales_sample_100.csv"},
    )


@app.route("/api/metrics")
def api_metrics():
    return jsonify(load_metrics())


@app.route("/api/random-game")
def api_random_game():
    df = load_dataset()
    row = df.iloc[secrets.randbelow(len(df))]
    publisher = str(row["Publisher"])
    return jsonify(
        {
            "Name": str(row["Name"]),
            "Platform": str(row["Platform"]),
            "Year": int(row["Year"]) if pd.notna(row["Year"]) else None,
            "Genre": str(row["Genre"]),
            "Publisher": publisher,
        }
    )


@app.route("/api/predict", methods=["POST"])
def api_predict():
    try:
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return jsonify({"error": "Prediction request must be a JSON object."}), 400
        text_fields = ("Name", "Platform", "Genre", "Publisher")
        if any(not isinstance(data.get(field), str) for field in text_fields):
            return jsonify({"error": "Title, Platform, Genre, and Publisher must be text."}), 400
        platform = data["Platform"].strip()
        genre = data["Genre"].strip()
        publisher = data["Publisher"].strip()
        name = data["Name"].strip()
        requested_model = data.get("model", data.get("model_name", "Best model"))
        if not isinstance(requested_model, str):
            return jsonify({"error": "Model choice must be a model name."}), 400
        requested_model = requested_model.strip() or "Best model"
        year = data.get("Year")

        if not name or not platform or not genre or not publisher:
            return jsonify({"error": "Game title, Platform, Genre, and Publisher are required."}), 400
        if len(name) > 160:
            return jsonify({"error": "Game title must be 160 characters or fewer."}), 400
        try:
            year = int(year)
        except (TypeError, ValueError):
            return jsonify({"error": "Year must be a valid integer."}), 400
        if year < 1980 or year > date.today().year:
            return jsonify({"error": f"Year must be between 1980 and {date.today().year}."}), 400

        compare_all = requested_model == "Compare all models"
        if not compare_all and requested_model not in {"Best model", *ALLOWED_MODELS.keys()}:
            allowed = ", ".join(["Best model", *ALLOWED_MODELS.keys(), "Compare all models"])
            return jsonify({"error": f"Unknown model selection. Choose one of: {allowed}."}), 400

        if not os.path.exists("artifacts/model.pkl") or not os.path.exists(
            "artifacts/preprocessor.pkl"
        ):
            return (
                jsonify(
                    {
                        "error": "Model artifacts missing. Run: python -m src.pipeline.train_pipeline"
                    }
                ),
                503,
            )

        frame = CustomData(platform, year, genre, publisher, name).to_dataframe()
        metrics = load_metrics()
        selected_model = metrics.get("winner", metrics.get("selected_model"))
        history = comparable_history(platform, genre, publisher, year)
        model_predictions = []
        if compare_all:
            for model_name in ALLOWED_MODELS:
                try:
                    model_prediction = PredictPipeline(model_name).predict(frame)
                    model_details = (metrics.get("models") or {}).get(model_name, {})
                    model_interval = model_details.get("prediction_interval", {}).get("absolute_error")
                    model_predictions.append(
                        {
                            "model": model_name,
                            "prediction": round(float(model_prediction), 3),
                            "prediction_interval": (
                                {
                                    "lower": round(max(0.0, model_prediction - model_interval), 3),
                                    "upper": round(model_prediction + model_interval, 3),
                                }
                                if model_interval is not None
                                else None
                            ),
                        }
                    )
                except Exception as model_error:
                    logging.warning("Skipping failed comparison for %s: %s", model_name, model_error)
            if not model_predictions:
                return jsonify({"error": "No configured model artifacts are available yet."}), 503
            prediction = next(
                (item["prediction"] for item in model_predictions if item["model"] == selected_model),
                model_predictions[0]["prediction"],
            )
            response_model = "Compare all models"
        else:
            response_model = selected_model if requested_model == "Best model" else requested_model
            prediction = PredictPipeline(
                None if requested_model == "Best model" else requested_model
            ).predict(frame)

        population = load_dataset()["Global_Sales"]
        percentile = round(float((population <= prediction).mean() * 100), 1)
        reference_values = {
            "releases": int(len(population)),
            "average": float(population.mean()),
            "top_10_percent": float(population.quantile(0.9)),
            "best_seller": float(population.max()),
        }
        selected_details = (metrics.get("models") or {}).get(response_model, {})
        if compare_all:
            selected_details = (metrics.get("models") or {}).get(selected_model, {})
        importance = (selected_details.get("feature_importance") or metrics.get("feature_importance") or [])[:8]
        interval_error = selected_details.get("prediction_interval", {}).get("absolute_error")
        if interval_error is None:
            interval_error = (metrics.get("prediction_interval") or {}).get("absolute_error")
        interval = None
        if interval_error is not None:
            interval = {
                "level": (metrics.get("prediction_interval") or {}).get("level", 0.9),
                "lower": round(max(0.0, float(prediction) - interval_error), 3),
                "upper": round(float(prediction) + interval_error, 3),
            }

        logging.info(f"API prediction={prediction:.4f} for {platform}/{year}/{genre}")

        reference = None
        contributions = []
        context = None
        try:
            active_pipeline = PredictPipeline(
                None if (compare_all or requested_model == "Best model") else requested_model
            )
            contributions, reference = shapley(frame, active_pipeline)
        except Exception as contrib_err:
            logging.warning("Skipping input contribution breakdown: %s", contrib_err)

        try:
            context = forecast_context(frame, active_pipeline)
        except Exception as exc:
            logging.warning("Scenario comparison unavailable: %s", exc)
        actual_match = find_actual_game(name, platform)

        return jsonify(
            {
                "prediction": round(float(prediction), 3),
                "units": "M copies",
                "prediction_interval": interval,
                "percentile": percentile,
                "references": reference_values,
                "comparisons": model_predictions,
                "contributions": contributions,
                "reference": reference,
                "context": context,
                "actual_in_dataset": actual_match,
                "inputs": {
                    "Name": name,
                    "Platform": platform,
                    "Year": year,
                    "Genre": genre,
                    "Publisher": publisher,
                    "PublisherGroup": frame.iloc[0]["Publisher"],
                },
                "model": response_model,
                "history": history,
                "feature_importance": importance,
            }
        )
    except Exception as exc:
        wrapped = CustomException(exc, sys)
        logging.error("API predict error: %s", wrapped)
        return jsonify({"error": "Prediction failed. Check the supplied game details and try again."}), 500


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return exc
    wrapped = CustomException(exc, sys)
    logging.error("Unhandled Flask request error: %s", wrapped)
    return jsonify({"error": "The request could not be completed."}), 500


if __name__ == "__main__":
    from werkzeug.serving import ThreadedWSGIServer

    class LocalServer(ThreadedWSGIServer):
        # Prevent multiple Windows listeners from sharing the same port.
        allow_reuse_address = False

    print("Dashboard http://127.0.0.1:8123/")
    with LocalServer("127.0.0.1", 8123, app) as server:
        server.serve_forever()
