# Data Story — Video Game Sales Prediction

## What is the dataset, and what are we predicting?

The [Video Game Sales](https://www.kaggle.com/datasets/gregorut/videogamesales) dataset (16,598 titles) reports sales above 100k copies. We predict **Global_Sales** from title text, **Platform**, **Year**, **Genre**, and **Publisher**. Sales are measured and displayed in M copies, not currency.

Regional columns are excluded — they nearly sum to the target and would leak the answer.

## What's messy, and how did we handle it?

- Missing **Year** (~271) and **Publisher** (~58) → imputed in the sklearn pipeline (median / most frequent).
- Identical game titles stay together across train/holdout splits to prevent title leakage.
- High-cardinality publishers → top-30 learned from training rows, remainder mapped to **Other**.
- Extremely right-skewed sales (Wii Sports at 82M vs long tail near 0.01M) → evaluate with R² / RMSE / MAE, not “accuracy”.

## Patterns worth acting on

1. Franchise and sequel terms in title text carry the strongest fitted signals.
2. Platform and publisher add useful context for an unfamiliar title.
3. Year and genre refine era and audience patterns but do not determine blockbuster outcomes on their own.

## Baseline vs final model

- Notebook baseline (preprocessed Linear Regression) establishes a simple reference point.
- The model arena compares five approved estimators with shared title/metadata features, shared log-target handling, and title-grouped CV. It selects by CV R², then CV RMSE and training time, and reports a separate title-grouped holdout.
- Title text materially improves held-out accuracy, but the dataset is still noisy and sparse. Performance claims are based on held-out titles, not training fit.
