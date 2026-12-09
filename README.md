# Video Game Sales Prediction

Predicts global video game sales from features such as platform, genre, publisher, and release year — helping publishers and analysts estimate commercial performance before or after launch.

## Dataset

- **Source:** [Video Game Sales (Kaggle)](https://www.kaggle.com/datasets/gregorut/videogamesales) — compiled by Gregory Smith from VGChartz
- **File:** place the CSV at `data/raw/vgsales.csv`
- **Target:** typically `Global_Sales` (millions of units)

## Environment setup

**Requirements:** Python 3.10+

```bash
# Create and activate a virtual environment
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Windows (Command Prompt)
venv\Scripts\activate.bat

# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Project structure

```
video-game-sales-prediction/
├── data/raw/           # Raw dataset (not committed if large)
├── notebooks/          # Exploratory analysis
├── src/                # Reusable pipeline code
│   ├── components/     # Ingestion, transformation, training
│   └── pipeline/       # Train & predict orchestration
├── artifacts/          # Saved models and intermediate outputs
├── requirements.txt
└── README.md
```

## How to run

Exploration (Unit 2+):

```bash
jupyter notebook notebooks/01_eda.ipynb
```

Training and prediction pipelines will be wired in later units (`src/pipeline/`).

## Current status

| Unit | Focus                         | Status      |
|------|-------------------------------|-------------|
| 1    | Environment & repo setup      | Complete    |
| 2    | Logging, exceptions, EDA      | Not started |
| 3+   | Modeling & deployment         | Not started |
