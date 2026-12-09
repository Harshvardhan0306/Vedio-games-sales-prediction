# Data Story — Video Game Sales Prediction

## What is the dataset, and what are we predicting?

The [Video Game Sales](https://www.kaggle.com/datasets/gregorut/videogamesales) dataset (~16.6k titles) reports sales above 100k copies. We predict **Global_Sales** (millions of units) from **Platform**, **Year**, **Genre**, and **Publisher**.

Regional columns are excluded — they nearly sum to the target and would leak the answer.

## What's messy, and how did we handle it?

- Missing **Year** (~271) and **Publisher** (~58) → imputed in the sklearn pipeline (median / most frequent).
- High-cardinality publishers → top-40 kept, remainder mapped to **Other**.
- Extremely right-skewed sales (Wii Sports at 82M vs long tail near 0.01M) → evaluate with R² / RMSE / MAE, not “accuracy”.

## Patterns worth acting on

1. Platform and publisher dominate average sales (Nintendo / major consoles).
2. Genre alone is weaker than platform × publisher combinations.
3. Year captures console-era cycles and belongs as a numeric feature.

## Baseline vs final model

- Notebook baseline (LabelEncoder + Ridge) established a weak but honest floor.
- Production comparison of six regressors selected **GradientBoosting** (CV R² ≈ 0.141, test R² ≈ 0.096, RMSE ≈ 1.95).
- Low R² is informative: metadata alone cannot fully explain hit vs flop variance — and inventing a higher score would be dishonest.
