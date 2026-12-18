"""The only estimators supported by training and live prediction."""

from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor


ALLOWED_MODELS = {
    "Linear Regression": {
        "estimator": LinearRegression(),
        "param_grid": {"fit_intercept": [True, False]},
        "description": "A transparent linear baseline across title and release metadata.",
        "icon": "fa-chart-line",
    },
    "Decision Tree": {
        "estimator": DecisionTreeRegressor(random_state=42),
        "param_grid": {"max_depth": [5, 10, None]},
        "description": "A compact set of nonlinear decision rules.",
        "icon": "fa-code-branch",
    },
    "Random Forest": {
        "estimator": RandomForestRegressor(random_state=42, n_jobs=-1),
        "param_grid": {
            "n_estimators": [100, 200],
            "max_depth": [10, 20, None],
        },
        "description": "An ensemble of randomized trees for varied feature interactions.",
        "icon": "fa-tree",
    },
    "Gradient Boosting": {
        "estimator": GradientBoostingRegressor(random_state=42),
        "param_grid": {
            "n_estimators": [100, 200],
            "learning_rate": [0.05, 0.1],
        },
        "description": "Sequential trees that refine errors from earlier stages.",
        "icon": "fa-arrow-trend-up",
    },
    "XGBoost": {
        "estimator": XGBRegressor(random_state=42, n_jobs=-1),
        "param_grid": {
            "max_depth": [3, 5, 7],
            "learning_rate": [0.05, 0.1],
        },
        "description": "Regularized gradient-boosted trees for tabular data.",
        "icon": "fa-bolt",
    },
}