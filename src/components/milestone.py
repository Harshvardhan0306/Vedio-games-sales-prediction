"""Estimate the chance of reaching one million copies using training titles only."""
import pickle
from pathlib import Path

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

from src.components.data_transformation import DataTransformation


def train_milestone(features, sales, transformer):
    labels = sales >= 1.0
    classifier = make_pipeline(transformer, LogisticRegression(max_iter=600, C=1.0))
    splits = GroupKFold(5).split(features, labels, groups=features.Name)
    probabilities = cross_val_predict(classifier, features, labels, cv=splits, method="predict_proba")[:, 1]
    score = brier_score_loss(labels, probabilities)
    baseline = labels.mean() * (1 - labels.mean())
    print(f"Million-copy grouped Brier score {score:.4f}, constant benchmark {baseline:.4f}")
    if score >= baseline:
        raise ValueError("Milestone model failed to beat the constant benchmark")
    classifier.fit(features, labels)
    with Path("artifacts/milestone.pkl").open("wb") as stream:
        pickle.dump((classifier, float(score)), stream)


if __name__ == "__main__":
    X, y, _, _, prep = DataTransformation().initiate_data_transformation(
        "artifacts/train.csv", "artifacts/test.csv"
    )
    train_milestone(X, y, prep)
