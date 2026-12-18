import json
import os
import sys

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from src.exception import CustomException
from src.logger import logging

# Regional sales sum to Global_Sales — never use them as features (leakage).
LEAKAGE_COLS = ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"]
ID_COLS = ["Rank"]
TARGET_COL = "Global_Sales"
RAW_SOURCE = os.path.join("data", "raw", "vgsales.csv")
TOP_PUBLISHER_COUNT = 30


def load_raw_data(path: str = RAW_SOURCE) -> pd.DataFrame:
    """Load the raw CSV dataset with logging and custom exception handling."""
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


def _apply_publisher_map(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    publishers = df["Publisher"].fillna("Unknown")
    top = set(mapping["top_publishers"])
    return df.assign(
        Publisher=publishers.where(publishers.isin(top), mapping["other_label"])
    )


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
            df["Name"] = df["Name"].fillna("Unknown Title").astype(str)

            splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
            train_indices, test_indices = next(
                splitter.split(df, groups=df["Name"])
            )
            train_frame = df.iloc[train_indices].copy()
            test_frame = df.iloc[test_indices].copy()
            train_frame, publisher_map = _cap_publishers(train_frame)
            test_frame = _apply_publisher_map(test_frame, publisher_map)

            # Modeling frame only — no IDs, no regional leakage columns
            keep_cols = ["Name", "Platform", "Year", "Genre", "Publisher", TARGET_COL]
            model_df = _apply_publisher_map(df, publisher_map)[keep_cols].copy()
            train_set = train_frame[keep_cols].copy()
            test_set = test_frame[keep_cols].copy()

            os.makedirs(os.path.dirname(self.raw_data_path), exist_ok=True)
            model_df.to_csv(self.raw_data_path, index=False, header=True)

            with open(self.publisher_map_path, "w", encoding="utf-8") as f:
                json.dump(publisher_map, f, indent=2)
            logging.info(f"Saved publisher map with {len(publisher_map['top_publishers'])} top publishers")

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
