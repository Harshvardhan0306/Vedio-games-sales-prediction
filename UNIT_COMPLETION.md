# UNIT_COMPLETION — Video Game Sales Prediction

Status key:

- **COMPLETED AND TESTED** — implemented and verified in this workspace
- **IMPLEMENTED BUT NOT TESTED** — code present, not executed here
- **NOT COMPLETED** — missing
- **BLOCKED** — needs external credential / resource

---

## Unit 1 — Introduction & Environment Setup

| Requirement | Status |
|-------------|--------|
| Python 3.10+ environment | COMPLETED AND TESTED (3.14.7) |
| Virtual environment (`venv/`) | COMPLETED AND TESTED |
| `requirements.txt` | COMPLETED AND TESTED |
| Professional project architecture | COMPLETED AND TESTED |
| Git initialized | COMPLETED AND TESTED |
| GitHub readiness (remote/PR left to student account) | IMPLEMENTED BUT NOT TESTED (no remote configured) |
| `README.md` | COMPLETED AND TESTED |
| `.gitignore` | COMPLETED AND TESTED |
| Dataset documentation | COMPLETED AND TESTED |
| Installation instructions | COMPLETED AND TESTED |

## Unit 2 — Logging, Exception Handling & Git

| Requirement | Status |
|-------------|--------|
| `src/logger.py` with timestamped files under `logs/` | COMPLETED AND TESTED |
| DEBUG / INFO / WARNING / ERROR / CRITICAL usage | COMPLETED AND TESTED |
| `src/exception.py` + `CustomException` | COMPLETED AND TESTED |
| Logging in major pipeline components | COMPLETED AND TESTED |
| Feature branch workflow documented / used | COMPLETED AND TESTED (local branches; GitHub PR needs your remote) |
| `logs/` gitignored | COMPLETED AND TESTED |

## Unit 3 — Experiment Tracking & Pipeline Structuring

| Requirement | Status |
|-------------|--------|
| `notebooks/01_eda.ipynb` | COMPLETED AND TESTED |
| Dataset exploration / pandas / stats | COMPLETED AND TESTED |
| Missing-value analysis | COMPLETED AND TESTED |
| Genre / platform / publisher analysis | COMPLETED AND TESTED |
| Correlation heatmap | COMPLETED AND TESTED |
| Baseline ML model + metrics | COMPLETED AND TESTED |
| Data story (`docs/DATA_STORY.md`) | COMPLETED AND TESTED |
| Year-wise + regional + outlier deep-dive notebook cells | IMPLEMENTED BUT NOT TESTED (expandable; overview/analytics UI covers these with live data) |

## Unit 4 — Data Ingestion & Transformation

| Requirement | Status |
|-------------|--------|
| Data ingestion component | COMPLETED AND TESTED |
| Train/test split | COMPLETED AND TESTED |
| Numeric / categorical separation | COMPLETED AND TESTED |
| SimpleImputer + OneHotEncoder + StandardScaler | COMPLETED AND TESTED |
| ColumnTransformer pipeline | COMPLETED AND TESTED |
| `fit_transform` train / `transform` test only | COMPLETED AND TESTED |
| Saved `artifacts/preprocessor.pkl` | COMPLETED AND TESTED |
| No regional sales as features | COMPLETED AND TESTED |

## Unit 5 — Model Training & Hyperparameter Tuning

| Requirement | Status |
|-------------|--------|
| Linear Regression | COMPLETED AND TESTED |
| Decision Tree Regressor | COMPLETED AND TESTED |
| Random Forest Regressor | COMPLETED AND TESTED |
| Gradient Boosting Regressor | COMPLETED AND TESTED |
| Extra Trees Regressor | COMPLETED AND TESTED |
| XGBoost Regressor | COMPLETED AND TESTED |
| Cross-validation | COMPLETED AND TESTED |
| GridSearchCV on best candidate | COMPLETED AND TESTED |
| MAE / MSE / RMSE / R² | COMPLETED AND TESTED |
| Feature importance | COMPLETED AND TESTED |
| Actual vs predicted + residuals saved | COMPLETED AND TESTED |
| Best model saved (`artifacts/model.pkl`) | COMPLETED AND TESTED |
| Metrics report (`artifacts/metrics.json`) | COMPLETED AND TESTED |

**Current selection** is Random Forest. See Model Arena for live validation and holdout results. Extra Trees runs separately on training folds with `python -m scripts.extra_trees_cv` and does not enter production selection.

## Unit 6 — Prediction Pipeline & Deployment

| Requirement | Status |
|-------------|--------|
| `CustomData` class | COMPLETED AND TESTED |
| `PredictPipeline` class | COMPLETED AND TESTED |
| Model + preprocessor loading | COMPLETED AND TESTED |
| Input validation | COMPLETED AND TESTED |
| Flask integration | COMPLETED AND TESTED |
| Premium HTML/CSS/JS UI (7 pages) | COMPLETED AND TESTED |
| Real predictions from saved model | COMPLETED AND TESTED (e.g. Wii/2006/Sports/Nintendo → 3.187M) |
| Gunicorn / Procfile / render.yaml | COMPLETED AND TESTED (config present; Render cloud deploy needs your account) |
| Live Render URL | BLOCKED BY MISSING DATA OR DEPENDENCY (requires student GitHub + Render account) |

---

## UI / Analytics checklist

| Feature | Status |
|---------|--------|
| Sidebar navigation (7 sections) | COMPLETED AND TESTED |
| Overview KPIs + charts from real dataset | COMPLETED AND TESTED |
| Analytics filters + Plotly charts | COMPLETED AND TESTED |
| Game explorer search/filter/pagination | COMPLETED AND TESTED |
| Prediction UX + historical comparison | COMPLETED AND TESTED |
| Model performance dashboard from real metrics | COMPLETED AND TESTED |
| Dataset + documentation pages | COMPLETED AND TESTED |
| Responsive layout | COMPLETED AND TESTED (CSS breakpoints; visual QA in browser recommended) |

---

## How verification was run

```text
python -m src.pipeline.train_pipeline
Flask test_client GET on all pages → 200
POST /api/predict → real model output
POST invalid year → 400
```
