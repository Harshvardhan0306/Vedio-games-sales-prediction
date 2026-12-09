import json
from pathlib import Path


def md(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source.splitlines(keepends=True),
    }


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


cells = [
    md(
        """# 01 — Exploratory Data Analysis & Baseline

**Project:** Video Game Sales Prediction  
**Target:** `Global_Sales` (millions of units)  
**Features used later:** Platform, Year, Genre, Publisher  

Regional sales (`NA_Sales`, `EU_Sales`, `JP_Sales`, `Other_Sales`) are **not** used as predictors — they leak the target."""
    ),
    code(
        """import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

sns.set_theme(style="whitegrid")
df = pd.read_csv("../data/raw/vgsales.csv")
df.head()"""
    ),
    md("## Shape of the data"),
    code(
        """print("Shape:", df.shape)
df.info()
df.describe()"""
    ),
    md(
        """## Target distribution

Sales are heavily right-skewed — a few blockbusters, many low sellers. That is why R² / RMSE / MAE matter more than a single "accuracy" number."""
    ),
    code(
        """print(df["Global_Sales"].describe())
fig, ax = plt.subplots(figsize=(8, 4))
sns.histplot(df["Global_Sales"].clip(upper=5), bins=40, ax=ax)
ax.set_title("Global Sales distribution (clipped at 5M for readability)")
ax.set_xlabel("Global_Sales (millions)")
plt.tight_layout()
plt.show()"""
    ),
    md("## Missing values & data quality"),
    code(
        """missing = df.isnull().sum().sort_values(ascending=False)
print(missing[missing > 0])

# Year comes in as float because of NaNs
df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
print("Missing Year after coerce:", df["Year"].isnull().sum())
print("Missing Publisher:", df["Publisher"].isnull().sum())"""
    ),
    md("## Visual patterns"),
    code(
        """fig, ax = plt.subplots(figsize=(10, 4))
top_platforms = df.groupby("Platform")["Global_Sales"].mean().sort_values(ascending=False).head(12)
sns.barplot(x=top_platforms.index, y=top_platforms.values, ax=ax, color="#2a9d8f")
ax.set_title("Average Global Sales by Platform (top 12)")
ax.set_ylabel("Mean Global_Sales (M)")
plt.xticks(rotation=30)
plt.tight_layout()
plt.show()"""
    ),
    code(
        """fig, ax = plt.subplots(figsize=(10, 4))
genre_sales = df.groupby("Genre")["Global_Sales"].mean().sort_values(ascending=False)
sns.barplot(x=genre_sales.index, y=genre_sales.values, ax=ax, color="#264653")
ax.set_title("Average Global Sales by Genre")
ax.set_ylabel("Mean Global_Sales (M)")
plt.xticks(rotation=30)
plt.tight_layout()
plt.show()"""
    ),
    code(
        """numeric_cols = ["Year", "NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]
fig, ax = plt.subplots(figsize=(7, 5))
sns.heatmap(df[numeric_cols].corr(), annot=True, cmap="coolwarm", fmt=".2f", ax=ax)
ax.set_title("Correlation among numeric columns")
plt.tight_layout()
plt.show()
print("Note: regional sales correlate strongly with Global_Sales — leakage if used as features.")"""
    ),
    md(
        """## Quick-and-dirty baseline (Unit 3)

Crude LabelEncoder on categoricals + Ridge. This is a **benchmark only** — Unit 4 replaces it with a proper ColumnTransformer pipeline."""
    ),
    code(
        """df_baseline = df.copy()
df_baseline["Year"] = df_baseline["Year"].fillna(df_baseline["Year"].median())
df_baseline["Publisher"] = df_baseline["Publisher"].fillna("Unknown")

# Features without leakage / IDs
feature_cols = ["Platform", "Year", "Genre", "Publisher"]
target = "Global_Sales"

le = LabelEncoder()
for col in ["Platform", "Genre", "Publisher"]:
    df_baseline[col] = le.fit_transform(df_baseline[col].astype(str))

X = df_baseline[feature_cols]
y = df_baseline[target]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = Ridge(alpha=1.0)
model.fit(X_train, y_train)
preds = model.predict(X_test)

r2 = r2_score(y_test, preds)
rmse = mean_squared_error(y_test, preds) ** 0.5
mae = mean_absolute_error(y_test, preds)

print(f"Baseline R²:   {r2:.4f}")
print(f"Baseline RMSE: {rmse:.4f}")
print(f"Baseline MAE:  {mae:.4f}")"""
    ),
    md(
        """## Observations for later units

1. Platform and publisher separate hits from the long tail.
2. Genre alone is weaker than platform × genre combinations.
3. Year captures console-era effects and should stay numeric.
4. Do **not** feed regional sales into the model — correlation with the target is leakage, not signal."""
    ),
]

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.14.7"},
    },
    "cells": cells,
}

path = Path("notebooks/01_eda.ipynb")
path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print("Wrote", path)
