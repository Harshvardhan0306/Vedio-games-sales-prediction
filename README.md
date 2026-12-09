# Aether Sales Lab — Video Game Sales Prediction

Premium end-to-end ML application that predicts **global video game sales** (millions of units) from **Platform**, **Year**, **Genre**, and **Publisher**. Built to satisfy Semester 7 Predictive Analytics Units 1–6 with a production-style analytics UI.

## Live local app

```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.pipeline.train_pipeline
python app.py
```

Open **http://127.0.0.1:5000/**

## Dataset

| Item | Detail |
|------|--------|
| Source | [Kaggle Video Game Sales](https://www.kaggle.com/datasets/gregorut/videogamesales) (Gregory Smith / VGChartz) |
| File | `data/raw/vgsales.csv` |
| Target | `Global_Sales` |
| Features | `Platform`, `Year`, `Genre`, `Publisher` |
| Excluded | `NA_Sales`, `EU_Sales`, `JP_Sales`, `Other_Sales` (**target leakage**) |

## Model results (measured on this machine)

| Model | CV R² | Test R² (pre-tune) | Test RMSE |
|-------|-------|--------------------|-----------|
| LinearRegression | 0.130 | 0.089 | 1.957 |
| DecisionTree | −0.518 | −0.103 | 2.153 |
| RandomForest | −0.099 | 0.023 | 2.026 |
| **GradientBoosting ★** | **0.141** | **0.096** | **1.949** |
| ExtraTrees | −0.458 | −0.074 | 2.124 |
| XGBoost | −0.163 | 0.079 | 1.967 |

**Selected:** GradientBoosting (`learning_rate=0.1`, `max_depth=3`, `n_estimators=100`)  
**Tuned test:** R² **0.096** · RMSE **1.949** · MAE **0.533** · MSE **3.797**

Why this model: highest mean CV R² among six candidates; test R² stays close to CV (no dramatic overfit gap). Catalog metadata alone is a weak signal for blockbuster-skewed sales — that difficulty is expected and documented.

## Application pages

1. **Overview** — KPIs, trends, top games, genre/platform/publisher charts  
2. **Sales Analytics** — Plotly charts with year/platform/genre/publisher filters  
3. **Game Explorer** — search, filters, sortable paginated table  
4. **Sales Prediction** — live `model.pkl` predictions + historical comparison  
5. **Model Performance** — real metrics, residuals, feature importance  
6. **Dataset Information** — schema, missingness, stats  
7. **Documentation** — units, stack, deploy guide  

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
├── artifacts/        # model.pkl, preprocessor.pkl, model_metrics.json
├── templates/ + static/
├── UNIT_COMPLETION.md
├── Procfile / render.yaml
└── requirements.txt
```

## Render deployment

1. Push repo to GitHub  
2. Render → New Web Service  
3. Build: `pip install -r requirements.txt`  
4. Start: `gunicorn app:app`  
5. Ensure dataset + artifacts are in the repo **or** add a build step that runs the training pipeline  

## Git workflow (Unit 2)

Feature branches used in this project:

- `feature/logging-exception`
- `feature/eda-baseline`
- `feature/ml-pipeline-deploy`

Create PRs into `main` on GitHub for grading evidence.
