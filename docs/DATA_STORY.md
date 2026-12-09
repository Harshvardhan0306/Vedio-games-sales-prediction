# Data Story — Video Game Sales Prediction

## What is the dataset, and what are we predicting?

The [Video Game Sales](https://www.kaggle.com/datasets/gregorut/videogamesales) dataset (Gregory Smith / VGChartz) lists ~16.6k titles with sales above 100k copies. We predict **Global_Sales** (worldwide units sold, in millions) from **Platform**, **Year**, **Genre**, and **Publisher**.

Regional sales columns (`NA_Sales`, `EU_Sales`, `JP_Sales`, `Other_Sales`) are excluded on purpose — they nearly sum to the target and would leak the answer.

## What's messy, and how did we handle it?

- **Missing `Year` (~271 rows)** and **missing `Publisher` (~58 rows)** — imputed in the transformation pipeline (median for Year, most frequent for Publisher).
- **High-cardinality Publisher (~578 values)** — one-hot encoded with `handle_unknown="ignore"` so unseen publishers at prediction time do not crash the app.
- **Skewed target** — most games sell little; a few blockbusters dominate. That makes raw accuracy-style thinking useless; we track **R²**, **RMSE**, and **MAE**.

## Patterns worth acting on

1. Platform and publisher strongly separate hits from the long tail (Nintendo / major console titles sit far above the median).
2. Genre matter less alone than in combination with platform (e.g. shooters on Xbox/PS generations).
3. Release year captures era effects (console cycles), so keeping Year as a numeric feature is useful.

## Baseline and what it told us

A quick LabelEncoder + Ridge / linear-style baseline in the EDA notebook establishes a floor. The proper ColumnTransformer + tuned tree/boosting models in Units 4–5 are expected to beat that floor; if they do not, the “improvements” are not real improvements.
