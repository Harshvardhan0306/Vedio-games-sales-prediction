import os
import sys

import pandas as pd
from sklearn.model_selection import train_test_split

from src.exception import CustomException
from src.logger import logging

# Regional sales sum to Global_Sales — never use them as features (leakage).
LEAKAGE_COLS = ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"]
DROP_COLS = ["Rank", "Name", *LEAKAGE_COLS]
TARGET_COL = "Global_Sales"
RAW_SOURCE = os.path.join("data", "raw", "vgsales.csv")


def load_raw_data(path: str = RAW_SOURCE) -> pd.DataFrame:
    """Unit 2 helper: load the CSV with logging and custom exceptions."""
    try:
        logging.info("Starting data ingestion for Video Game Sales dataset")
        df = pd.read_csv(path)
        logging.info(f"Loaded {df.shape[0]} rows and {df.shape[1]} columns")
        return df
    except Exception as e:
        raise CustomException(e, sys) from e


class DataIngestion:
    def __init__(self):
        self.raw_data_path = os.path.join("artifacts", "raw.csv")
        self.train_data_path = os.path.join("artifacts", "train.csv")
        self.test_data_path = os.path.join("artifacts", "test.csv")

    def initiate_data_ingestion(self):
        try:
            logging.info("Starting data ingestion")
            df = load_raw_data(RAW_SOURCE)

            # Year is float in CSV because of missing values; coerce cleanly.
            df["Year"] = pd.to_numeric(df["Year"], errors="coerce")

            # Keep only modeling columns + target for the pipeline artifacts.
            keep_cols = [
                c for c in df.columns if c not in DROP_COLS
            ]
            df = df[keep_cols].copy()

            os.makedirs(os.path.dirname(self.raw_data_path), exist_ok=True)
            df.to_csv(self.raw_data_path, index=False, header=True)

            logging.info("Splitting data into train and test sets")
            train_set, test_set = train_test_split(
                df, test_size=0.2, random_state=42
            )

            train_set.to_csv(self.train_data_path, index=False, header=True)
            test_set.to_csv(self.test_data_path, index=False, header=True)

            logging.info(
                f"Data ingestion completed — "
                f"train={train_set.shape}, test={test_set.shape}"
            )
            return self.train_data_path, self.test_data_path

        except Exception as e:
            raise CustomException(e, sys) from e


if __name__ == "__main__":
    DataIngestion().initiate_data_ingestion()
