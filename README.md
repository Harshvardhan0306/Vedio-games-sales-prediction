# Game Pulse

**Try it first.** In Sales Prediction, press Predict global sales with the fictional sample already filled in. Switch PS3 to X360 to compare the estimates. Reset sample returns the form to its starting values. Every page has expandable instructions.

**Viva practice.** Open [the six-unit study guide](docs/Game_Pulse_Viva.html) locally in a browser for a walkthrough, code references and practice questions.


End-to-end ML application that predicts **global video game sales** from title text, **Platform**, **Year**, **Genre**, and **Publisher**. Sales are displayed in millions of copies (`M copies`), not currency or revenue.

## Live local app

On Windows with dependencies installed, double-click **Start.cmd** and open http://127.0.0.1:8123/. The launcher uses the local virtual environment and trains missing models automatically. Keep the window open while using the app. Press Ctrl+C to stop it.

For first-time setup use Python 3.11 or newer. After training, run `python -m unittest -v` to verify the app.

```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.pipeline.train_pipeline
python app.py
```

Open **http://127.0.0.1:8123/**

## Current status

The app loads all 16,598 catalog rows, compares the five approved regressors with title-grouped cross-validation, and reports a separate title-grouped holdout. The active winner and metrics are read from `artifacts/metrics.json`.

## Dataset

| Item | Detail |
|------|--------|
| Source | [Kaggle Video Game Sales](https://www.kaggle.com/datasets/gregorut/videogamesales) (Gregory Smith / VGChartz) |
| File | `data/raw/vgsales.csv` |
| Target | `Global_Sales` |
| Features | `Name` (TF-IDF title text), `Platform`, `Year`, `Genre`, `Publisher` |
| Excluded | `NA_Sales`, `EU_Sales`, `JP_Sales`, `Other_Sales` (**target leakage**) |

All 16,598 source rows are retained (the source file contains no duplicate rows). Train/test splitting groups identical game titles together to prevent cross-platform title leakage. Missing year and publisher values are handled during preprocessing. `Rank` is an identifier derived from sales, and regional sales nearly sum to `Global_Sales`, so those columns are not model inputs. Title text is tokenized with TF-IDF; publisher categories are learned from training rows only. A point estimate is accompanied by an approximate error band calibrated from grouped out-of-fold residuals. This is not a revenue forecast.

## Model selection

The model arena compares the five estimators declared in `src/config/allowed_models.py`: Linear Regression, Decision Tree, Random Forest, Gradient Boosting, and XGBoost. Every estimator uses the same preprocessing, log-target transformation, and title-grouped five-fold CV. Ranking uses CV R², with CV RMSE and training duration as tie-breakers. The winner alone receives grid search; holdout metrics and the generated selection rationale are in `artifacts/metrics.json`.

Identical game titles stay together in the 20% holdout and five-fold CV, preventing cross-platform title leakage. The winning model is fit on all rows after evaluation. Metrics use millions of copies internally; the UI displays `M copies`.

## Application pages

1. **Overview** — catalog highlights and expandable bestselling releases with regional sales
2. **Sales Analytics** with rivalries, regional preferences, and market saturation — Plotly charts and 3D sales landscape with year, platform, and genre filters
3. **Game Explorer** — search, filters, sortable paginated table
4. **Sales Prediction** — live `model.pkl` predictions + historical comparison
5. **Model Performance** — real metrics, residuals, feature importance
6. **Dataset Information** — schema, missingness, and descriptive statistics

7. **Market Studio** — linked regional globe, release timeline, filters and searchable rankings


## Coverage and interpretation

The original file contains 16,598 platform releases for 11,493 distinct names. Download the original 11 columns at `/catalog.csv`. Undated rows (271) are counted in totals and searchable. Time plots require known years. All 58 missing publisher entries are labeled Unknown for exploration. Predictions group less frequent publishers into Other. Sales are lifetime copies grouped by release year. Franchise searches use keywords and may overlap.

All five sales models are refitted on every release after evaluation. The performance plots use the entire separate evaluation set of 3,287 rows. Training appends a run summary to `artifacts/experiments.jsonl`. The prediction page computes exact single-reference Shapley values over all 32 combinations of its five inputs. Changing an input measures model sensitivity and does not prove a causal effect.

The expanded title vocabulary experiment (2,500 title terms, up to three-word phrases) scored 0.3072 mean grouped R² with MAE 0.3985M. Random Forest retained the lead by the preselected R² criterion (0.3087, MAE 0.4073M). This small difference does not establish a statistically significant win.

Use the toolbar to export CSV, print to PDF or enter presentation mode. Alt+1 through Alt+7 navigate pages. Ctrl+K searches them. Favorites and the five most recent predictions stay in browser storage. Explorer cards and forecasts use locally drawn, title-specific artwork. After the first forecast, editing release details refreshes the estimate and compares it with the first scenario for that title. Restore original returns to that scenario. Market Studio playback compares the ranks of groups present in consecutive displayed years. Load cover art sends the displayed page's catalog titles to English Wikipedia for optional article thumbnails. Availability varies. The guided demo is in the toolbar. The globe uses [Plotly world boundaries](https://cdn.plot.ly/world_110m.json).

The separate million-copy classifier uses logistic regression on the training partition. Its five-fold title-grouped Brier score was 0.0845 against a constant-rate benchmark of 0.1101. The sales regressor remains Random Forest. Run `python -m scripts.evaluate_candidate` after training to reproduce the regularized XGBoost experiment (mean grouped R² 0.212 versus 0.309 for Random Forest).

## Project structure

```
├── app.py
├── data/raw/vgsales.csv
├── notebooks/01_eda.ipynb
├── src/
│   ├── logger.py / exception.py
│   ├── components/   # ingestion, transformation, trainer
│   ├── pipeline/     # train + predict
│   └── utils/        # dashboard data service
├── artifacts/        # model.pkl, preprocessor.pkl, metrics.json
├── templates/ + static/
├── Procfile / render.yaml
└── requirements.txt
```

## Render deployment

Use the included render.yaml blueprint. The build installs dependencies only. The app uses the compact trained models in `artifacts/portable/` when local pickle files are absent. Verify `/health` reports `artifacts_ready: true`, then run a sample forecast. For a manual Render service use `pip install -r requirements.txt` and `gunicorn --workers 1 --threads 2 --timeout 120 app:app`.

After retraining locally, run `python -m scripts.export_portable` with trusted local model files and commit the updated portable directory, metrics and publisher map together. Rebuild optional benchmark and curve reports for a changed training split. The portable loader checks the metrics and mapping fingerprint and uses numeric tree arrays, learned feature parameters and native XGBoost JSON.

### Learning curve

After retraining, run `python -m scripts.learning_curve` from the project root to refresh `artifacts/learning_curve.json`. This uses nested title subsets at five sizes within five grouped folds. The tuned winner stays fixed. The curve is diagnostic and the final holdout stays separate. The app checks the training file hash, winner and parameters before showing the curve.
