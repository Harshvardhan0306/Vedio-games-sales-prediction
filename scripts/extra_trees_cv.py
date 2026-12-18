"""Additional training-fold benchmark. Never changes the live model ranking."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from src.components.data_transformation import DataTransformation
from src.components.model_trainer import ModelTrainer


def main():
    train = Path("artifacts/train.csv")
    x, y, _, _, prep = DataTransformation().initiate_data_transformation(train, "artifacts/test.csv")
    folds = list(GroupKFold(5).split(x, y, x.Name))
    model = ModelTrainer._pipeline(prep, ExtraTreesRegressor(n_estimators=80, n_jobs=3, random_state=42))
    pred = np.maximum(0, cross_val_predict(model, x, y, cv=folds))
    result = dict(
        train_hash=sha256(train.read_bytes()).hexdigest(),
        r2=float(np.mean([r2_score(y.iloc[i], pred[i]) for _, i in folds])),
        mae=mean_absolute_error(y, pred),
        rmse=mean_squared_error(y, pred)**0.5,
    )
    Path("artifacts/extra_trees_cv.json").write_text(json.dumps(result), encoding="utf8")


if __name__ == "__main__":
    main()
