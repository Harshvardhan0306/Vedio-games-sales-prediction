# Video Game Sales Prediction

Predicts **global video game sales** (millions of units) from platform, release year, genre, and publisher — helping publishers and analysts estimate commercial performance without relying on regional sales figures that would leak the answer.

## Dataset

- **Source:** [Video Game Sales (Kaggle)](https://www.kaggle.com/datasets/gregorut/videogamesales) — compiled by Gregory Smith from VGChartz
- **File:** `data/raw/vgsales.csv`
- **Target:** `Global_Sales`
- **Features:** `Platform`, `Year`, `Genre`, `Publisher`  
  (`NA_Sales` / `EU_Sales` / `JP_Sales` / `Other_Sales` are excluded to avoid leakage)

## Environment setup

**Requirements:** Python 3.10+

```bash
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## How to run

**EDA / baseline (Unit 3):**

```bash
jupyter notebook notebooks/01_eda.ipynb
```

**Train the full pipeline (Units 4–5):**

```bash
python -m src.pipeline.train_pipeline
```

This writes `artifacts/train.csv`, `artifacts/test.csv`, `artifacts/preprocessor.pkl`, and `artifacts/model.pkl`, and creates a timestamped file under `logs/`.

**Local web app (Unit 6):**

```bash
python app.py
```

Open http://localhost:5000

**Production-style start (Render / gunicorn):**

```bash
gunicorn app:app
```

## Model comparison

| Model        | CV R² (before tuning) | Test metrics (after tuning)      |
|--------------|-----------------------|----------------------------------|
| Ridge        | 0.133                 | R² 0.090 · RMSE 1.96 · MAE 0.55 ← selected |
| RandomForest | −0.096                | —                                |
| XGBoost      | −0.098                | —                                |

**Why Ridge:** With one-hot publisher/platform features (~579 columns), linear regularization beat untuned tree models on CV R². Trees underperformed on this sparse high-cardinality encoding; Ridge with `alpha=10` was the honest winner. Test R² is close to CV R² (no dramatic overfit gap).

## Project structure

```
├── app.py                 # Flask web app
├── templates/             # Prediction form UI
├── data/raw/              # Raw CSV
├── notebooks/01_eda.ipynb # EDA + baseline
├── docs/DATA_STORY.md     # Checkpoint 3 narrative
├── src/
│   ├── logger.py
│   ├── exception.py
│   ├── components/        # Ingestion, transformation, training
│   └── pipeline/          # Train & predict orchestration
├── artifacts/             # Generated CSVs, preprocessor, model
├── logs/                  # Timestamped run logs (gitignored)
└── requirements.txt
```

## Current status

| Unit | Focus                                      | Status   |
|------|--------------------------------------------|----------|
| 1    | Environment & repo setup                   | Complete |
| 2    | Logging, exceptions, Git branching         | Complete |
| 3    | EDA, baseline, data story                  | Complete |
| 4    | Data ingestion & transformation pipelines  | Complete |
| 5    | Model training & hyperparameter tuning     | Complete |
| 6    | Prediction pipeline & Flask deployment     | Complete |

## Live demo

_Add your Render URL here after deploying._
