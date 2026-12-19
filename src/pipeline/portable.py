"""Read the repository's compact inference data without deserializing Python objects."""
import json
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[2] / "artifacts"
BUNDLE = ROOT / "portable"
SCORERS = {"Linear Regression": "linear_regression", "Decision Tree": "decision_tree",
           "Gradient Boosting": "gradient_boosting", "Random Forest": "random_forest",
           "XGBoost": "xgboost"}


def fingerprint():
    digest = sha256()
    for filename in ("metrics.json", "publisher_map.json"):
        digest.update((ROOT / filename).read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


@lru_cache(maxsize=1)
def manifest():
    info = json.loads((BUNDLE / "manifest.json").read_text(encoding="utf8"))
    if info["fingerprint"] != fingerprint():
        raise ValueError("Regenerate the portable models after training")
    return info


def available():
    try:
        manifest()
        return all((BUNDLE / (slug + ".npz")).is_file() for slug in
                   ("decision_tree", "random_forest", "gradient_boosting")) and (BUNDLE / "xgboost.json").is_file()
    except (OSError, ValueError, KeyError):
        return False


@lru_cache(maxsize=2)
def vectorizer(key):
    data = manifest()[key]
    tf = TfidfVectorizer(vocabulary=data["vocabulary"], ngram_range=(1, 2),
                         strip_accents="unicode", sublinear_tf=True, dtype=np.float32)
    tf.idf_ = np.asarray(data["idf"], dtype=np.float32)
    return tf


def transform(frame, key="features"):
    data = manifest()[key]
    year = frame.Year.astype(float).fillna(data["median"]).to_numpy()
    cols = [((year - data["center"]) / data["scale"])[:, None]]
    for name, values in zip(["Platform", "Genre", "Publisher"], data["categories"]):
        cols.append(frame[name].to_numpy()[:, None] == np.array(values))
    cols.append(vectorizer(key).transform(frame.Name).toarray())
    return np.hstack(cols)


@lru_cache(maxsize=5)
def load(name):
    slug = SCORERS[name]
    if name == "XGBoost":
        from xgboost import XGBRegressor
        model = XGBRegressor(n_jobs=1)
        model.load_model(str(BUNDLE / "xgboost.json"))
        return model
    if name == "Linear Regression":
        return manifest()["linear"]
    with np.load(BUNDLE / (slug + ".npz"), allow_pickle=False) as arrays:
        return dict(arrays)


def score(name, frame):
    model = load(name)
    x = transform(frame)
    if name == "Linear Regression":
        raw = x @ np.asarray(model[0]) + model[1]
    elif name == "XGBoost":
        from scipy.sparse import csr_matrix
        raw = model.predict(csr_matrix(x))
    else:
        # Traverse all trees together. Each row starts at every tree's root.
        x = x.astype(np.float32)
        nodes = np.tile(model["roots"], (len(frame), 1))
        while True:
            features = model["feature"][nodes]
            rows, cols = np.nonzero(features >= 0)
            if not len(rows):
                break
            current = nodes[rows, cols]
            left = x[rows, features[rows, cols]] <= model["threshold"][current]
            nodes[rows, cols] = np.where(left, model["left"][current], model["right"][current])
        leaves = model["value"][nodes]
        if name == "Gradient Boosting":
            base, rate = manifest()["boost"]
            raw = base + rate * leaves.sum(axis=1)
        else:
            raw = leaves.mean(axis=1)
    return np.maximum(0, np.expm1(raw)).tolist()


def milestone(frame):
    coef, intercept, brier = manifest()["logistic"]
    logit = (transform(frame, "milestone") @ np.asarray(coef))[0] + intercept
    return float(1 / (1 + np.exp(-logit))), brier
