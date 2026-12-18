"""Compute a grouped learning curve without reading holdout outcomes."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupKFold

from src.components.data_transformation import DataTransformation
from src.components.model_trainer import ModelTrainer
from src.config.allowed_models import ALLOWED_MODELS


def main():
    root = Path("artifacts")
    train = root / "train.csv"
    metrics = json.loads((root / "metrics.json").read_text(encoding="utf8"))
    winner = metrics["winner"]
    params = metrics["best_params"]
    estimator = clone(ALLOWED_MODELS[winner]["estimator"]).set_params(**params)
    data = pd.read_csv(train)
    x = data[["Name", "Platform", "Year", "Genre", "Publisher"]].copy()
    x["Name"] = x["Name"].fillna("Unknown Title")
    y = data["Global_Sales"]
    pipeline = ModelTrainer._pipeline(DataTransformation().get_data_transformer(), estimator)
    splits = list(GroupKFold(5).split(x, y, x.Name))
    points = []
    for pct in (10, 25, 50, 75, 100):
        scores = []
        for fold, (pool, valid) in enumerate(splits):
            groups = np.random.default_rng(42 + fold).permutation(x.Name.iloc[pool].unique())
            selected = groups[:max(1, round(len(groups) * pct / 100))]
            subset = pool[x.Name.iloc[pool].isin(selected).to_numpy()]
            fitted = clone(pipeline).fit(x.iloc[subset], y.iloc[subset])
            def error(idx):
                pred = np.maximum(0, fitted.predict(x.iloc[idx]))
                return mean_absolute_error(y.iloc[idx], pred)
            scores.append((len(subset), error(subset), error(valid)))
        rows, training, validation = np.mean(scores, axis=0)
        points.append(dict(percent=pct, rows=round(rows), training=training, validation=validation))
        print(points[-1], flush=True)
    result = dict(train_hash=sha256(train.read_bytes()).hexdigest(), winner=winner,
                  params=params, points=points)
    (root / "learning_curve.json").write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
