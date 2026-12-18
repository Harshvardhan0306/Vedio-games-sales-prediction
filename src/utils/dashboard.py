"""Full catalog access and exact single-reference Shapley explanations."""
import json
from math import comb
from pathlib import Path

import pandas as pd
from flask import Blueprint, Response, jsonify, send_file

from src.utils.data_service import load_dataset, RAW_PATH, neutral_baseline

dashboard = Blueprint("dashboard", __name__)


@dashboard.get("/api/catalog")
def catalog():
    return Response(load_dataset().to_json(orient="values"), mimetype="application/json")


@dashboard.get("/catalog.csv")
def download():
    return send_file(Path(RAW_PATH).resolve(), as_attachment=True, download_name="Game Pulse - Full catalog.csv")


@dashboard.get("/api/experiments")
def history():
    path = Path("artifacts/experiments.jsonl")
    return jsonify([json.loads(s) for s in path.read_text().splitlines() if s.strip()] if path.exists() else [])


def shapley(frame, pipeline):
    base = neutral_baseline()
    fields = list(base)
    n = len(fields)
    row = frame.iloc[0]
    # Every coalition of input fields is evaluated in one prediction batch.
    variants = [{k: row[k] if mask & (1 << i) else base[k] for i,k in enumerate(fields)}
                for mask in range(1 << n)]
    scores = pipeline.predict_many(pd.DataFrame(variants, columns=frame.columns))
    items = []
    for i,key in enumerate(fields):
        bit = 1 << i
        effect = sum((scores[m | bit] - scores[m]) / (n * comb(n - 1, m.bit_count()))
                     for m in range(1 << n) if not m & bit)
        items.append(dict(feature=key, label=key, effect=effect))
    return sorted(items, key=lambda v: -abs(v["effect"])), {"inputs":base, "prediction":scores[0]}
