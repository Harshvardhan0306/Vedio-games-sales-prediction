import json
import os
import sys

import pandas as pd
from sklearn.model_selection import train_test_split

from src.exception import CustomException
from src.logger import logging

# Regional sales sum to Global_Sales — never use them as features (leakage).
LEAKAGE_COLS = ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"]
ID_COLS = ["Rank", "Name"]
TARGET_COL = "Global_Sales"
RAW_SOURCE = os.path.join("data", "raw", "vgsales.csv")
TOP_PUBLISHER_COUNT = 40


def load_raw_data(path: str = RAW_SOURCE) -> pd.DataFrame:
    """Unit 2 helper: load the CSV with logging and custom exceptions."""
    try:
        logging.info("Starting data ingestion for Video Game Sales dataset")
        df = pd.read_csv(path)
        logging.info(f"Loaded {df.shape[0]} rows and {df.shape[1]} columns")
        logging.debug(f"Columns: {df.columns.tolist()}")
        return df
    except Exception as e:
        logging.error("Failed to load raw dataset")
        raise CustomException(e, sys) from e


def _cap_publishers(df: pd.DataFrame, top_n: int = TOP_PUBLISHER_COUNT):
    """Map rare publishers to 'Other' to reduce cardinality for tree models."""
    top = df["Publisher"].fillna("Unknown").value_counts().nlargest(top_n).index.tolist()
    mapping = {"top_publishers": top, "other_label": "Other"}
    publishers = df["Publisher"].fillna("Unknown")
    df = df.copy()
    df["Publisher"] = publishers.where(publishers.isin(top), mapping["other_label"])
    return df, mapping


class DataIngestion:
    def __init__(self):
        self.raw_data_path = os.path.join("artifacts", "raw.csv")
        self.train_data_path = os.path.join("artifacts", "train.csv")
        self.test_data_path = os.path.join("artifacts", "test.csv")
        self.publisher_map_path = os.path.join("artifacts", "publisher_map.json")

    def initiate_data_ingestion(self):
        try:
            logging.info("Starting data ingestion")
            df = load_raw_data(RAW_SOURCE)

            before = len(df)
            df = df.drop_duplicates()
            logging.info(f"Removed {before - len(df)} duplicate rows")

            df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
            df, publisher_map = _cap_publishers(df)

            # Modeling frame only — no IDs, no regional leakage columns
            keep_cols = ["Platform", "Year", "Genre", "Publisher", TARGET_COL]
            model_df = df[keep_cols].copy()

            os.makedirs(os.path.dirname(self.raw_data_path), exist_ok=True)
            model_df.to_csv(self.raw_data_path, index=False, header=True)

            with open(self.publisher_map_path, "w", encoding="utf-8") as f:
                json.dump(publisher_map, f, indent=2)
            logging.info(f"Saved publisher map with {len(publisher_map['top_publishers'])} top publishers")

            logging.info("Splitting data into train and test sets")
            train_set, test_set = train_test_split(
                model_df, test_size=0.2, random_state=42
            )

            train_set.to_csv(self.train_data_path, index=False, header=True)
            test_set.to_csv(self.test_data_path, index=False, header=True)

            logging.info(
                f"Data ingestion completed — train={train_set.shape}, test={test_set.shape}"
            )
            return self.train_data_path, self.test_data_path

        except Exception as e:
            logging.critical("Data ingestion failed")
            raise CustomException(e, sys) from e


if __name__ == "__main__":
    DataIngestion().initiate_data_ingestion()
