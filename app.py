import os

from flask import Flask, jsonify, render_template, request

from src.logger import logging
from src.pipeline.predict_pipeline import CustomData, PredictPipeline
from src.utils.data_service import (
    analytics_payload,
    comparable_history,
    dataset_profile,
    explore_games,
    load_dataset,
    load_metrics,
    load_publisher_choices,
    overview_charts,
    overview_kpis,
)

app = Flask(__name__)


def _filter_options():
    df = load_dataset()
    years = sorted(int(y) for y in df["Year"].dropna().unique())
    return {
        "platforms": sorted(df["Platform"].dropna().unique().tolist()),
        "genres": sorted(df["Genre"].dropna().unique().tolist()),
        "publishers": load_publisher_choices(),
        "all_publishers": sorted(df["Publisher"].dropna().unique().tolist())[:200],
        "years": years,
        "year_min": years[0] if years else 1980,
        "year_max": years[-1] if years else 2020,
    }


@app.context_processor
def inject_globals():
    return {"app_name": "Aether Sales Lab", "app_tagline": "Video Game Sales Intelligence"}


# ─── Pages ───────────────────────────────────────────────────────────────────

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
        "predict.html",
        active="predict",
        model_name=metrics.get("selected_model", "—"),
        **opts,
    )


@app.route("/performance")
def performance():
    metrics = load_metrics()
    return render_template(
        "performance.html",
        active="performance",
        metrics=metrics,
        has_metrics=bool(metrics),
    )


@app.route("/dataset")
def dataset_page():
    return render_template(
        "dataset.html",
        active="dataset",
        profile=dataset_profile(),
    )


@app.route("/documentation")
def documentation():
    return render_template("documentation.html", active="documentation")


# ─── APIs ────────────────────────────────────────────────────────────────────

@app.route("/api/overview")
def api_overview():
    return jsonify({"kpis": overview_kpis(), "charts": overview_charts()})


@app.route("/api/analytics")
def api_analytics():
    payload = analytics_payload(
        year_min=request.args.get("year_min", type=float),
        year_max=request.args.get("year_max", type=float),
        platform=request.args.get("platform") or None,
        genre=request.args.get("genre") or None,
        publisher=request.args.get("publisher") or None,
    )
    return jsonify(payload)


@app.route("/api/games")
def api_games():
    return jsonify(
        explore_games(
            q=request.args.get("q", ""),
            platform=request.args.get("platform") or None,
            genre=request.args.get("genre") or None,
            publisher=request.args.get("publisher") or None,
            year_min=request.args.get("year_min", type=float),
            year_max=request.args.get("year_max", type=float),
            sort_by=request.args.get("sort_by", "Global_Sales"),
            sort_dir=request.args.get("sort_dir", "desc"),
            page=request.args.get("page", 1, type=int),
            page_size=request.args.get("page_size", 20, type=int),
        )
    )


@app.route("/api/metrics")
def api_metrics():
    return jsonify(load_metrics())


@app.route("/api/predict", methods=["POST"])
def api_predict():
    try:
        data = request.get_json(silent=True) or {}
        platform = (data.get("Platform") or "").strip()
        genre = (data.get("Genre") or "").strip()
        publisher = (data.get("Publisher") or "").strip()
        year = data.get("Year")

        if not platform or not genre or not publisher:
            return jsonify({"error": "Platform, Genre, and Publisher are required."}), 400
        try:
            year = int(year)
        except (TypeError, ValueError):
            return jsonify({"error": "Year must be a valid integer."}), 400
        if year < 1980 or year > 2025:
            return jsonify({"error": "Year must be between 1980 and 2025."}), 400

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

        frame = CustomData(platform, year, genre, publisher).to_dataframe()
        prediction = PredictPipeline().predict(frame)
        history = comparable_history(platform, genre, publisher, year)
        metrics = load_metrics()
        importance = (metrics.get("feature_importance") or [])[:8]

        logging.info(f"API prediction={prediction:.4f} for {platform}/{year}/{genre}")
        return jsonify(
            {
                "prediction": round(float(prediction), 3),
                "units": "millions of copies",
                "inputs": {
                    "Platform": platform,
                    "Year": year,
                    "Genre": genre,
                    "Publisher": frame.iloc[0]["Publisher"],
                },
                "model": metrics.get("selected_model"),
                "history": history,
                "feature_importance": importance,
            }
        )
    except Exception as exc:
        logging.error(f"API predict error: {exc}")
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
