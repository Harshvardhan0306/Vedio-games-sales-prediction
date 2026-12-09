import os
import sys
import pickle

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.exception import CustomException
from src.logger import logging

TARGET_COL = "Global_Sales"


class DataTransformation:
    def __init__(self):
        self.preprocessor_path = os.path.join("artifacts", "preprocessor.pkl")

    def get_data_transformer(self, numeric_cols, categorical_cols):
        try:
            logging.info("Building numeric and categorical preprocessing pipelines")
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
                        OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                    ),
                ]
            )

            preprocessor = ColumnTransformer(
                [
                    ("num", numeric_pipeline, numeric_cols),
                    ("cat", categorical_pipeline, categorical_cols),
                ]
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

            drop_cols = [TARGET_COL]
            feature_df = train_df.drop(columns=drop_cols)

            numeric_cols = feature_df.select_dtypes(
                include=["int64", "float64", "int32", "float32"]
            ).columns.tolist()
            categorical_cols = feature_df.select_dtypes(
                include=["object", "category", "bool"]
            ).columns.tolist()

            logging.info(f"Numeric columns: {numeric_cols}")
            logging.info(f"Categorical columns: {categorical_cols}")

            preprocessor = self.get_data_transformer(numeric_cols, categorical_cols)

            X_train = train_df.drop(columns=drop_cols)
            y_train = train_df[TARGET_COL]
            X_test = test_df.drop(columns=drop_cols)
            y_test = test_df[TARGET_COL]

            # Fit on train only — transform on test (no leakage)
            X_train_arr = preprocessor.fit_transform(X_train)
            X_test_arr = preprocessor.transform(X_test)

            os.makedirs("artifacts", exist_ok=True)
            with open(self.preprocessor_path, "wb") as f:
                pickle.dump(preprocessor, f)

            logging.info("Saved preprocessing object to artifacts/preprocessor.pkl")
            logging.info(
                f"Transformed shapes — train={X_train_arr.shape}, test={X_test_arr.shape}"
            )

            return X_train_arr, y_train, X_test_arr, y_test, preprocessor

        except Exception as e:
            logging.error("Data transformation failed")
            raise CustomException(e, sys) from e
