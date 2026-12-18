import json
import os
import pickle
import re
import sys
import time

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, GroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline

from src.config.allowed_models import ALLOWED_MODELS
from src.exception import CustomException
from src.logger import logging


def _metrics(y_true, y_pred):
    return {
        "r2": float(r2_score(y_true, y_pred)),
        "rmse": float(mean_squared_error(y_true, y_pred) ** 0.5),
        "mae": float(mean_absolute_error(y_true, y_pred)),
    }


def _model_slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


class ModelTrainer:
    def __init__(self):
        self.model_path = os.path.join("artifacts", "model.pkl")
        self.preprocessor_path = os.path.join("artifacts", "preprocessor.pkl")
        self.metrics_path = os.path.join("artifacts", "metrics.json")

    @staticmethod
    def _pipeline(preprocessor, estimator):
        target_model = TransformedTargetRegressor(
            regressor=clone(estimator),
            func=np.log1p,
            inverse_func=np.expm1,
        )
        return Pipeline(
            [
                ("preprocessor", clone(preprocessor)),
                ("regressor", target_model),
            ]
        )

    @staticmethod
    def _extract_feature_signals(fitted_pipeline):
        try:
            names = fitted_pipeline.named_steps["preprocessor"].get_feature_names_out()
            target_model = fitted_pipeline.named_steps["regressor"]
            estimator = target_model.regressor_
            if hasattr(estimator, "feature_importances_"):
                values = np.asarray(estimator.feature_importances_)
            elif hasattr(estimator, "coef_"):
                values = np.abs(np.ravel(estimator.coef_))
            else:
                return []
            ranked = sorted(
                (
                    {"feature": str(name), "importance": float(value)}
                    for name, value in zip(names, values)
                ),
                key=lambda item: item["importance"],
                reverse=True,
            )
            return ranked[:25]
        except Exception as exc:
            logging.warning("Could not calculate feature signals: %s", exc)
            return []

    def _save_model(self, model, path):
        with open(path, "wb") as model_file:
            pickle.dump(model, model_file)

    def initiate_model_trainer(self, X_train, y_train, X_test, y_test, preprocessor=None):
        try:
            if preprocessor is None:
                raise ValueError("A shared fitted-per-fold preprocessor is required.")

            groups = X_train["Name"].fillna("Unknown Title").astype(str)
            cv = GroupKFold(n_splits=5)
            folds = list(cv.split(X_train, y_train, groups=groups))
            comparison = {}
            cv_predictions = {}

            logging.info("Starting identical 5-fold title-grouped CV for %d allowed models", len(ALLOWED_MODELS))
            for name, config in ALLOWED_MODELS.items():
                started = time.perf_counter()
                logging.debug("Evaluating %s with %d folds", name, len(folds))
                estimator = self._pipeline(preprocessor, config["estimator"])
                try:
                    predictions = np.maximum(
                        0.0,
                        cross_val_predict(
                        estimator,
                        X_train,
                        y_train,
                        cv=folds,
                        n_jobs=1,
                        method="predict",
                        ),
                    )
                    fold_r2 = [
                        float(r2_score(y_train.iloc[valid_indices], predictions[valid_indices]))
                        for _, valid_indices in folds
                    ]
                    elapsed = time.perf_counter() - started
                    cv_predictions[name] = predictions
                    comparison[name] = {
                        "name": name,
                        "description": config["description"],
                        "icon": config["icon"],
                        "cv_r2_mean": float(np.mean(fold_r2)),
                        "cv_r2_std": float(np.std(fold_r2)),
                        "cv_rmse": float(mean_squared_error(y_train, predictions) ** 0.5),
                        "cv_mae": float(mean_absolute_error(y_train, predictions)),
                        "training_time_seconds": float(elapsed),
                        "status": "ok",
                    }
                    logging.info(
                        "%s CV complete: R2=%.4f +/- %.4f, RMSE=%.4f, time=%.1fs",
                        name,
                        comparison[name]["cv_r2_mean"],
                        comparison[name]["cv_r2_std"],
                        comparison[name]["cv_rmse"],
                        elapsed,
                    )
                except Exception as exc:
                    model_error = CustomException(exc, sys)
                    logging.warning("Model %s failed during grouped CV: %s", name, model_error)
                    comparison[name] = {
                        "name": name,
                        "description": config["description"],
                        "icon": config["icon"],
                        "status": "error",
                        "error": str(model_error),
                        "training_time_seconds": float(time.perf_counter() - started),
                    }

            successful = [item for item in comparison.values() if item["status"] == "ok"]
            if not successful:
                raise RuntimeError("Every configured model failed grouped cross-validation.")
            ranked = sorted(
                successful,
                key=lambda item: (
                    -item["cv_r2_mean"],
                    item["cv_rmse"],
                    item["training_time_seconds"],
                ),
            )
            winner_name = ranked[0]["name"]
            winner_config = ALLOWED_MODELS[winner_name]
            logging.info("Automatic winner by CV R2 ranking: %s", winner_name)

            grid = {
                f"regressor__regressor__{parameter}": values
                for parameter, values in winner_config["param_grid"].items()
            }
            search = GridSearchCV(
                estimator=self._pipeline(preprocessor, winner_config["estimator"]),
                param_grid=grid,
                scoring="r2",
                cv=folds,
                refit=True,
                n_jobs=1,
                error_score="raise",
            )
            try:
                search.fit(X_train, y_train)
                winner_train_model = search.best_estimator_
                best_params = {
                    key.removeprefix("regressor__regressor__"): value
                    for key, value in search.best_params_.items()
                }
                logging.info("Winner parameter search complete: %s", best_params)
            except Exception as exc:
                logging.error("Winner grid search failed; retaining its default estimator: %s", CustomException(exc, sys))
                winner_train_model = self._pipeline(preprocessor, winner_config["estimator"])
                winner_train_model.fit(X_train, y_train)
                best_params = {"grid_search_warning": str(CustomException(exc, sys))}

            holdout_predictions = {}
            holdout_metrics = {}
            for item in ranked:
                name = item["name"]
                if name == winner_name:
                    model_for_holdout = winner_train_model
                else:
                    model_for_holdout = self._pipeline(
                        preprocessor, ALLOWED_MODELS[name]["estimator"]
                    )
                    model_for_holdout.fit(X_train, y_train)
                predictions = np.maximum(0.0, model_for_holdout.predict(X_test))
                holdout_predictions[name] = predictions
                holdout_metrics[name] = _metrics(y_test, predictions)
                item["holdout_metrics"] = holdout_metrics[name]
                item["cv_holdout_gap"] = float(
                    item["cv_r2_mean"] - holdout_metrics[name]["r2"]
                )

            y_test_values = np.asarray(y_test, dtype=float)
            full_X = pd.concat([X_train, X_test], ignore_index=True)
            full_y = pd.concat([y_train, y_test], ignore_index=True)
            model_details = {}
            for item in ranked:
                name = item["name"]
                if name == winner_name and not any(
                    key == "grid_search_warning" for key in best_params
                ):
                    final_estimator = clone(winner_config["estimator"]).set_params(**best_params)
                    model_params = dict(best_params)
                else:
                    final_estimator = clone(ALLOWED_MODELS[name]["estimator"])
                    estimator_params = final_estimator.get_params()
                    model_params = {
                        key: estimator_params.get(key)
                        for key in ALLOWED_MODELS[name]["param_grid"]
                    }
                production_model = self._pipeline(preprocessor, final_estimator)
                production_model.fit(full_X, full_y)
                model_path = os.path.join("artifacts", f"model_{_model_slug(name)}.pkl")
                self._save_model(production_model, model_path)
                feature_signals = self._extract_feature_signals(production_model)
                item["params"] = model_params
                item["feature_importance"] = feature_signals
                item["prediction_interval"] = {
                    "level": 0.9,
                    "absolute_error": float(
                        np.quantile(
                            np.abs(np.asarray(y_train, dtype=float) - cv_predictions[name]),
                            0.9,
                            method="higher",
                        )
                    ),
                }
                item["actual_vs_predicted"] = {
                    "actual": y_test_values.tolist(),
                    "predicted": holdout_predictions[name].astype(float).tolist(),
                }
                item["residuals"] = (
                    y_test_values
                    - holdout_predictions[name]
                ).astype(float).tolist()
                item["artifact"] = model_path.replace("\\", "/")
                model_details[name] = item

                if name == winner_name:
                    self._save_model(production_model, self.model_path)
                    fitted_preprocessor = production_model.named_steps["preprocessor"]
                    with open(self.preprocessor_path, "wb") as preprocessor_file:
                        pickle.dump(fitted_preprocessor, preprocessor_file)

            winner_metrics = model_details[winner_name]
            runner_up = ranked[1] if len(ranked) > 1 else None
            reason = (
                f"{winner_name} ranked first with grouped CV R2 "
                f"{winner_metrics['cv_r2_mean']:.3f} and CV RMSE "
                f"{winner_metrics['cv_rmse']:.3f}M copies; holdout R2 was "
                f"{winner_metrics['holdout_metrics']['r2']:.3f}."
            )
            if runner_up:
                reason += (
                    f" It led {runner_up['name']} by "
                    f"{winner_metrics['cv_r2_mean'] - runner_up['cv_r2_mean']:.3f} CV R2."
                )

            oof_errors = np.abs(np.asarray(y_train, dtype=float) - cv_predictions[winner_name])
            interval_error = float(np.quantile(oof_errors, 0.9, method="higher"))
            metrics = {
                "winner": winner_name,
                "selected_model": winner_name,
                "best_params": best_params,
                "holdout_metrics": winner_metrics["holdout_metrics"],
                "test_metrics": winner_metrics["holdout_metrics"],
                "best_cv_r2": winner_metrics["cv_r2_mean"],
                "best_cv_rmse": winner_metrics["cv_rmse"],
                "best_cv_mae": winner_metrics["cv_mae"],
                "ranked_models": ranked,
                "models": model_details,
                "feature_importance": winner_metrics["feature_importance"],
                "actual_vs_predicted": winner_metrics["actual_vs_predicted"],
                "residuals": winner_metrics["residuals"],
                "cv_holdout_gap": winner_metrics["cv_holdout_gap"],
                "reason": reason,
                "validation_strategy": "20% GroupShuffleSplit and 5-fold GroupKFold by exact game title; identical preprocessor and log1p target for every candidate",
                "prediction_interval": {
                    "level": 0.9,
                    "absolute_error": interval_error,
                    "method": "90th percentile absolute out-of-fold error; approximate, not a guarantee",
                },
            }
            os.makedirs("artifacts", exist_ok=True)
            with open(self.metrics_path, "w", encoding="utf-8") as metrics_file:
                json.dump(metrics, metrics_file, indent=2)
            from datetime import datetime, timezone
            experiment = {"time": datetime.now(timezone.utc).isoformat(), "winner": winner_name,
                          "rows": len(full_X), "cv": {m["name"]: m["cv_r2_mean"] for m in ranked},
                          "test": metrics["test_metrics"], "params": best_params}
            with open("artifacts/experiments.jsonl", "a", encoding="utf8") as history:
                history.write(json.dumps(experiment) + "\n")
            logging.info("Saved ranked model metrics; winner=%s", winner_name)
            return metrics
        except Exception as exc:
            logging.critical("Model training failed", exc_info=True)
            raise CustomException(exc, sys) from exc