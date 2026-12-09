import os
import sys
import pickle

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, cross_val_score
from xgboost import XGBRegressor

from src.exception import CustomException
from src.logger import logging


class ModelTrainer:
    def __init__(self):
        self.model_path = os.path.join("artifacts", "model.pkl")

    def initiate_model_trainer(self, X_train, y_train, X_test, y_test):
        try:
            candidates = {
                "Ridge": Ridge(),
                "RandomForest": RandomForestRegressor(random_state=42),
                "XGBoost": XGBRegressor(
                    objective="reg:squarederror",
                    random_state=42,
                    n_jobs=-1,
                ),
            }

            scores = {}
            for name, model in candidates.items():
                cv_scores = cross_val_score(
                    model, X_train, y_train, cv=5, scoring="r2", n_jobs=-1
                )
                scores[name] = float(cv_scores.mean())
                logging.info(f"{name}: mean CV R² = {cv_scores.mean():.4f}")
                print(f"{name}: CV R² = {cv_scores.mean():.4f}")

            param_grids = {
                "Ridge": {"alpha": [0.1, 1.0, 10.0, 100.0]},
                "RandomForest": {
                    "n_estimators": [100, 200],
                    "max_depth": [10, 20, None],
                },
                "XGBoost": {
                    "max_depth": [3, 5, 7],
                    "learning_rate": [0.01, 0.1, 0.3],
                    "n_estimators": [100, 200],
                },
            }

            best_name = max(scores, key=scores.get)
            logging.info(f"Tuning strongest candidate: {best_name}")

            search = GridSearchCV(
                candidates[best_name],
                param_grids[best_name],
                cv=5,
                scoring="r2",
                n_jobs=-1,
            )
            search.fit(X_train, y_train)

            print("Best params:", search.best_params_)
            print("Best CV R²:", search.best_score_)
            logging.info(f"Best params: {search.best_params_}")
            logging.info(f"Best CV R²: {search.best_score_:.4f}")

            best_model = search.best_estimator_
            preds = best_model.predict(X_test)

            test_r2 = r2_score(y_test, preds)
            test_rmse = mean_squared_error(y_test, preds) ** 0.5
            test_mae = mean_absolute_error(y_test, preds)

            print(f"Final test R²: {test_r2:.4f}")
            print(f"Final test RMSE: {test_rmse:.4f}")
            print(f"Final test MAE: {test_mae:.4f}")
            logging.info(
                f"Test R²={test_r2:.4f}, RMSE={test_rmse:.4f}, MAE={test_mae:.4f}"
            )

            os.makedirs("artifacts", exist_ok=True)
            with open(self.model_path, "wb") as f:
                pickle.dump(best_model, f)
            logging.info(f"Saved model to {self.model_path}")

            comparison = {
                "cv_scores": scores,
                "selected_model": best_name,
                "best_params": search.best_params_,
                "best_cv_r2": float(search.best_score_),
                "test_r2": float(test_r2),
                "test_rmse": float(test_rmse),
                "test_mae": float(test_mae),
            }
            return comparison

        except Exception as e:
            raise CustomException(e, sys) from e
