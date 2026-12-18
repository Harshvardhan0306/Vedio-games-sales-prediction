import sys

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.exception import CustomException
from src.logger import logging

TARGET_COL = "Global_Sales"


class DataTransformation:
    def get_data_transformer(self):
        try:
            logging.info("Building numeric, categorical, and title-text preprocessing")
            numeric_pipeline = Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler()),
                ]
            )

            categorical_pipeline = Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    (
                        "onehot",
                        OneHotEncoder(
                            handle_unknown="ignore",
                            sparse_output=True,
                            dtype=np.float32,
                        ),
                    ),
                ]
            )

            preprocessor = ColumnTransformer(
                [
                    ("num", numeric_pipeline, ["Year"]),
                    ("cat", categorical_pipeline, ["Platform", "Genre", "Publisher"]),
                    (
                        "title",
                        TfidfVectorizer(
                            max_features=500,
                            ngram_range=(1, 2),
                            min_df=2,
                            strip_accents="unicode",
                            sublinear_tf=True,
                            dtype=np.float32,
                        ),
                        "Name",
                    ),
                ],
                sparse_threshold=0.8,
            )
            return preprocessor

        except Exception as e:
            raise CustomException(e, sys) from e

    def initiate_data_transformation(self, train_path, test_path):
        try:
            train_df = pd.read_csv(train_path)
            test_df = pd.read_csv(test_path)
            logging.info(
                f"Loaded train={train_df.shape}, test={test_df.shape} for transformation"
            )

            feature_cols = ["Name", "Platform", "Year", "Genre", "Publisher"]
            X_train = train_df[feature_cols].copy()
            y_train = train_df[TARGET_COL]
            X_test = test_df[feature_cols].copy()
            y_test = test_df[TARGET_COL]
            X_train["Name"] = X_train["Name"].fillna("Unknown Title").astype(str)
            X_test["Name"] = X_test["Name"].fillna("Unknown Title").astype(str)
            preprocessor = self.get_data_transformer()

            logging.info(
                f"Prepared raw feature frames — train={X_train.shape}, test={X_test.shape}"
            )
            return X_train, y_train, X_test, y_test, preprocessor

        except Exception as e:
            logging.error("Data transformation failed")
            raise CustomException(e, sys) from e
