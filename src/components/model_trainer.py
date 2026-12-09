import json
import os
import sys
import pickle

import numpy as np
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, cross_val_score
from sklearn.tree import DecisionTreeRegressor

from src.exception import CustomException
from src.logger import logging

try:
    from xgboost import XGBRegressor

    XGB_AVAILABLE = True
except ImportError:  # pragma: no cover
    XGB_AVAILABLE = False
    logging.warning("xgboost not installed — skipping XGBoostRegressor")


def _metrics(y_true, y_pred):
    mse = mean_squared_error(y_true, y_pred)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": float(mse),
        "rmse": float(mse**0.5),
        "r2": float(r2_score(y_true, y_pred)),
    }


class ModelTrainer:
    def __init__(self):
        self.model_path = os.path.join("artifacts", "model.pkl")
        self.metrics_path = os.path.join("artifacts", "model_metrics.json")

    def _candidates(self):
        models = {
            "LinearRegression": LinearRegression(),
            "DecisionTree": DecisionTreeRegressor(random_state=42),
            "RandomForest": RandomForestRegressor(
                n_estimators=120, random_state=42, n_jobs=-1
            ),
            "GradientBoosting": GradientBoostingRegressor(random_state=42),
            "ExtraTrees": ExtraTreesRegressor(
                n_estimators=120, random_state=42, n_jobs=-1
            ),
        }
        if XGB_AVAILABLE:
            models["XGBoost"] = XGBRegressor(
                objective="reg:squarederror",
                random_state=42,
                n_jobs=-1,
                n_estimators=120,
            )
        return models

    def _param_grids(self):
        grids = {
            "LinearRegression": {"fit_intercept": [True, False]},
            "DecisionTree": {
                "max_depth": [8, 16, None],
                "min_samples_leaf": [1, 5, 10],
            },
            "RandomForest": {
                "n_estimators": [100, 200],
                "max_depth": [12, 24, None],
                "min_samples_leaf": [1, 3],
            },
            "GradientBoosting": {
                "n_estimators": [100, 200],
                "learning_rate": [0.05, 0.1],
                "max_depth": [3, 5],
            },
            "ExtraTrees": {
                "n_estimators": [100, 200],
                "max_depth": [12, 24, None],
            },
            "XGBoost": {
                "n_estimators": [100, 200],
                "max_depth": [3, 5, 7],
                "learning_rate": [0.05, 0.1, 0.2],
            },
        }
        return grids

    def _feature_importance(self, model, preprocessor):
        try:
            names = preprocessor.get_feature_names_out()
            if hasattr(model, "feature_importances_"):
                values = model.feature_importances_
            elif hasattr(model, "coef_"):
                values = np.abs(np.ravel(model.coef_))
            else:
                return []
            pairs = sorted(
                (
                    {"feature": str(n), "importance": float(v)}
                    for n, v in zip(names, values)
                ),
                key=lambda x: x["importance"],
                reverse=True,
            )
            return pairs[:25]
        except Exception as exc:
            logging.warning(f"Could not extract feature importance: {exc}")
            return []

    def initiate_model_trainer(self, X_train, y_train, X_test, y_test, preprocessor=None):
        try:
            candidates = self._candidates()
            param_grids = self._param_grids()
            comparison = {}

            logging.info("Evaluating candidate regressors with 5-fold CV (R²)")
            for name, model in candidates.items():
                cv_scores = cross_val_score(
                    model, X_train, y_train, cv=5, scoring="r2", n_jobs=-1
                )
                model.fit(X_train, y_train)
                test_pred = model.predict(X_test)
                test_metrics = _metrics(y_test, test_pred)
                comparison[name] = {
                    "cv_r2_mean": float(cv_scores.mean()),
                    "cv_r2_std": float(cv_scores.std()),
                    "test_before_tuning": test_metrics,
                }
                logging.info(
                    f"{name}: CV R²={cv_scores.mean():.4f}±{cv_scores.std():.4f}, "
                    f"test R²={test_metrics['r2']:.4f}"
                )
                print(
                    f"{name}: CV R²={cv_scores.mean():.4f} | "
                    f"test R²={test_metrics['r2']:.4f} | "
                    f"RMSE={test_metrics['rmse']:.4f}"
                )

            best_name = max(
                comparison, key=lambda k: comparison[k]["cv_r2_mean"]
            )
            logging.info(f"Tuning strongest candidate: {best_name}")
            print(f"\nTuning {best_name} with GridSearchCV...")

            search = GridSearchCV(
                candidates[best_name],
                param_grids[best_name],
                cv=5,
                scoring="r2",
                n_jobs=-1,
                refit=True,
            )
            search.fit(X_train, y_train)
            best_model = search.best_estimator_
            tuned_pred = best_model.predict(X_test)
            tuned_metrics = _metrics(y_test, tuned_pred)

            print("Best params:", search.best_params_)
            print("Best CV R²:", search.best_score_)
            print(
                f"Tuned test — R²={tuned_metrics['r2']:.4f}, "
                f"RMSE={tuned_metrics['rmse']:.4f}, "
                f"MAE={tuned_metrics['mae']:.4f}, "
                f"MSE={tuned_metrics['mse']:.4f}"
            )

            # Residual / actual-vs-predicted sample for the dashboard
            y_test_arr = np.asarray(y_test)
            sample_n = min(800, len(y_test_arr))
            rng = np.random.default_rng(42)
            idx = rng.choice(len(y_test_arr), size=sample_n, replace=False)
            actual_vs_pred = {
                "actual": y_test_arr[idx].astype(float).tolist(),
                "predicted": np.asarray(tuned_pred)[idx].astype(float).tolist(),
            }
            residuals = (
                y_test_arr[idx] - np.asarray(tuned_pred)[idx]
            ).astype(float).tolist()

            feature_importance = []
            if preprocessor is not None:
                feature_importance = self._feature_importance(best_model, preprocessor)

            os.makedirs("artifacts", exist_ok=True)
            with open(self.model_path, "wb") as f:
                pickle.dump(best_model, f)
            logging.info(f"Saved best model ({best_name}) to {self.model_path}")

            report = {
                "selected_model": best_name,
                "best_params": search.best_params_,
                "best_cv_r2": float(search.best_score_),
                "test_metrics": tuned_metrics,
                "models": comparison,
                "feature_importance": feature_importance,
                "actual_vs_predicted": actual_vs_pred,
                "residuals": residuals,
                "notes": (
                    "Features used: Platform, Year, Genre, Publisher. "
                    "Regional sales excluded to prevent target leakage. "
                    "Rare publishers capped to 'Other'."
                ),
            }
            with open(self.metrics_path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
            logging.info(f"Saved metrics report to {self.metrics_path}")

            return report

        except Exception as e:
            logging.critical("Model training failed")
            raise CustomException(e, sys) from e
