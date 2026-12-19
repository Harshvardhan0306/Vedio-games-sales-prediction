"""Export the fitted production pipelines for low-memory, training-free deployments."""
import json
import pickle
from hashlib import sha256

import numpy as np

from src.pipeline.portable import ROOT, BUNDLE, SCORERS, fingerprint


def trees(estimators):
    nodes = [est.tree_ for est in estimators]
    offsets = np.cumsum([0] + [tree.node_count for tree in nodes[:-1]])
    return dict(
        roots=offsets.astype("int32"),
        feature=np.concatenate([t.feature for t in nodes]).astype("int16"),
        threshold=np.concatenate([t.threshold for t in nodes]),
        left=np.concatenate([t.children_left + o for t, o in zip(nodes, offsets)]).astype("int32"),
        right=np.concatenate([t.children_right + o for t, o in zip(nodes, offsets)]).astype("int32"),
        value=np.concatenate([t.value.ravel() for t in nodes]),
    )


def describe(parts):
    num = parts["num"].named_steps
    cat = parts["cat"].named_steps
    tf = parts["title"]
    return dict(median=float(num["imputer"].statistics_[0]),
                center=float(num["scaler"].mean_[0]), scale=float(num["scaler"].scale_[0]),
                categories=[a.tolist() for a in cat["onehot"].categories_],
                vocabulary=tf.get_feature_names_out().tolist(), idf=tf.idf_.tolist())


def export():
    BUNDLE.mkdir(exist_ok=True)
    manifest = {"fingerprint": fingerprint()}
    for name, slug in SCORERS.items():
        with (ROOT / ("model_" + slug + ".pkl")).open("rb") as stream:
            fitted = pickle.load(stream)
        parts = fitted.named_steps["preprocessor"].named_transformers_
        spec = describe(parts)
        if manifest.setdefault("features", spec) != spec:
            raise ValueError("Production pipelines have different input transformations")
        model = fitted.named_steps["regressor"].regressor_
        if name == "XGBoost":
            model.save_model(str(BUNDLE / "xgboost.json"))
        elif name == "Linear Regression":
            manifest["linear"] = [model.coef_.ravel().tolist(), float(model.intercept_)]
        else:
            if name == "Gradient Boosting":
                manifest["boost"] = [float(model.init_.constant_.ravel()[0]), model.learning_rate]
                forest = model.estimators_.ravel()
            elif name == "Random Forest":
                forest = model.estimators_
            else:
                forest = [model]
            np.savez_compressed(BUNDLE / (slug + ".npz"), **trees(forest))
            del forest
        del model, fitted
    manifest["train_hash"] = sha256((ROOT / "train.csv").read_bytes()).hexdigest()
    with (ROOT / "milestone.pkl").open("rb") as stream:
        classifier, brier = pickle.load(stream)
    clf = classifier.steps[-1][1]
    manifest["milestone"] = describe(classifier.steps[0][1].named_transformers_)
    manifest["logistic"] = [clf.coef_.ravel().tolist(), float(clf.intercept_[0]), float(brier)]
    (BUNDLE / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")


if __name__ == "__main__":
    export()
