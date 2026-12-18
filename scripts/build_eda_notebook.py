import json
from pathlib import Path
from uuid import uuid4


def md(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {"id": uuid4().hex[:8], "language": "markdown"},
        "source": source.splitlines(keepends=True),
    }


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {"id": uuid4().hex[:8], "language": "python"},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


cells = [
    md(
        """# 01 — EDA & Baseline · Video Game Sales Prediction

**Target:** `Global_Sales` (millions of units)  
**Model features:** Platform, Year, Genre, Publisher  
**Excluded (leakage):** NA_Sales, EU_Sales, JP_Sales, Other_Sales"""
    ),
    code(
        """import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sns.set_theme(style="whitegrid", context="notebook")
df = pd.read_csv("../data/raw/vgsales.csv")
df.head()"""
    ),
    md("## Inspection"),
    code(
        """print("Shape:", df.shape)
print("Duplicates:", df.duplicated().sum())
df.info()
df.describe()"""
    ),
    md("## Missing values"),
    code(
        """missing = df.isnull().sum().sort_values(ascending=False)
print(missing[missing > 0])
fig, ax = plt.subplots(figsize=(8, 3.5))
missing[missing > 0].plot(kind="bar", ax=ax, color="#2a9d8f")
ax.set_title("Missing value counts")
plt.tight_layout(); plt.show()
df["Year"] = pd.to_numeric(df["Year"], errors="coerce")"""
    ),
    md("## Target distribution & outliers"),
    code(
        """print(df["Global_Sales"].describe())
q1, q3 = df["Global_Sales"].quantile([0.25, 0.75])
iqr = q3 - q1
outliers = df[df["Global_Sales"] > q3 + 1.5 * iqr]
print(f"IQR upper fence: {q3 + 1.5 * iqr:.2f}M | outlier rows: {len(outliers)}")
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
sns.histplot(df["Global_Sales"].clip(upper=5), bins=40, ax=axes[0], color="#264653")
axes[0].set_title("Global_Sales (clipped at 5M)")
sns.boxplot(x=df["Global_Sales"].clip(upper=10), ax=axes[1], color="#2a9d8f")
axes[1].set_title("Boxplot (clipped at 10M)")
plt.tight_layout(); plt.show()"""
    ),
    md("## Genre, platform, publisher, year trends"),
    code(
        """fig, axes = plt.subplots(2, 2, figsize=(12, 8))
df.groupby("Genre")["Global_Sales"].sum().sort_values(ascending=False).plot(kind="bar", ax=axes[0,0], color="#2a9d8f")
axes[0,0].set_title("Total sales by genre")
df.groupby("Platform")["Global_Sales"].sum().sort_values(ascending=False).head(12).plot(kind="bar", ax=axes[0,1], color="#264653")
axes[0,1].set_title("Total sales by platform (top 12)")
df.groupby("Publisher")["Global_Sales"].sum().sort_values(ascending=False).head(10).plot(kind="bar", ax=axes[1,0], color="#e76f51")
axes[1,0].set_title("Total sales by publisher (top 10)")
yearly = df.dropna(subset=["Year"]).assign(Year=lambda x: x["Year"].astype(int)).groupby("Year")["Global_Sales"].sum()
yearly.plot(ax=axes[1,1], color="#457b9d")
axes[1,1].set_title("Year-wise global sales")
plt.tight_layout(); plt.show()"""
    ),
    md("## Regional sales (descriptive only — not used as model features)"),
    code(
        """regional = df[["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"]].sum()
fig, ax = plt.subplots(figsize=(6, 6))
ax.pie(regional, labels=regional.index, autopct="%1.1f%%", colors=sns.color_palette("Set2"))
ax.set_title("Regional sales share")
plt.show()
print(regional)"""
    ),
    md("## Correlation (shows why regional features leak)"),
    code(
        """cols = ["Year", "NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]
fig, ax = plt.subplots(figsize=(7, 5))
sns.heatmap(df[cols].corr(), annot=True, cmap="coolwarm", fmt=".2f", ax=ax)
ax.set_title("Correlation heatmap")
plt.tight_layout(); plt.show()"""
    ),
    md("## Baseline model (quick Linear Regression)"),
    code(
        """df_b = df.copy()
df_b["Year"] = pd.to_numeric(df_b["Year"], errors="coerce")
df_b["Publisher"] = df_b["Publisher"].fillna("Unknown")
features = ["Platform", "Year", "Genre", "Publisher"]
X = df_b[features]
y = df_b["Global_Sales"]
numeric = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
categorical = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))])
preprocessor = ColumnTransformer([("num", numeric, ["Year"]), ("cat", categorical, ["Platform", "Genre", "Publisher"])])
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = Pipeline([("preprocessor", preprocessor), ("regressor", LinearRegression())])
model.fit(X_train, y_train)
preds = model.predict(X_test)
print(f"Baseline R²:   {r2_score(y_test, preds):.4f}")
print(f"Baseline RMSE: {mean_squared_error(y_test, preds) ** 0.5:.4f}M copies")
print(f"Baseline MAE:  {mean_absolute_error(y_test, preds):.4f}M copies")"""
    ),
    md(
        """## Takeaways for the pipeline

1. Drop regional sales from features (leakage).
2. Impute Year / Publisher inside a sklearn pipeline.
3. Cap rare publishers; prefer proper ColumnTransformer over LabelEncoder.
4. Compare the five approved models with title-grouped CV and holdout metrics."""
    ),
]

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.14.7"},
    },
    "cells": cells,
}
path = Path("notebooks/01_eda.ipynb")
path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print("Wrote", path)
