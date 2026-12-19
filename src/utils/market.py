"""Compare one-input prediction scenarios."""
from pathlib import Path
import pickle

import pandas as pd

from src.utils.data_service import load_dataset, load_publisher_choices

def forecast_context(frame, pipeline):
    df = load_dataset()
    row = frame.iloc[0]
    cohort = df[(df.Platform == row.Platform) & (df.Genre == row.Genre)]
    cohort = cohort[cohort.Name != row.Name]
    result = {"sample": len(cohort), "hits": int((cohort.Global_Sales >= 1).sum()), "options": []}
    milestone = Path("artifacts/milestone.pkl")
    if milestone.exists():
        with milestone.open("rb") as stream:
            model, score = pickle.load(stream)
        result["probability"] = float(model.predict_proba(frame)[0, 1])
        result["brier"] = score
    else:
        from src.pipeline import portable
        if portable.available():
            result["probability"], result["brier"] = portable.milestone(frame)
    variants = []
    for field in ["Platform", "Genre", "Publisher"]:
        values = load_publisher_choices() if field == "Publisher" else df[field].unique()
        for value in values:
            if value not in (row[field], "Other"):
                variants.append((field, value, frame.assign(**{field: value})))
    predictions = pipeline.predict_many(pd.concat([item[2] for item in variants], ignore_index=True))
    for field in ["Platform", "Genre", "Publisher"]:
        score, label = max((score, label) for (key, label, _), score in zip(variants, predictions) if key == field)
        result["options"].append({"field": field, "value": label, "score": round(score, 3)})
    return result
