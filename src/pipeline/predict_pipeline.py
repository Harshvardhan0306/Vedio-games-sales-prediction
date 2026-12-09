import json
import os
import sys
import pickle

import pandas as pd

from src.exception import CustomException
from src.logger import logging


class CustomData:
    """Turn form / API inputs into a one-row DataFrame for the preprocessor."""

    def __init__(self, Platform, Year, Genre, Publisher):
        self.Platform = Platform
        self.Year = Year
        self.Genre = Genre
        self.Publisher = Publisher

    def to_dataframe(self):
        try:
            publisher = self._map_publisher(self.Publisher)
            return pd.DataFrame(
                {
                    "Platform": [self.Platform],
                    "Year": [float(self.Year)],
                    "Genre": [self.Genre],
                    "Publisher": [publisher],
                }
            )
        except Exception as e:
            raise CustomException(e, sys) from e

    @staticmethod
    def _map_publisher(publisher: str) -> str:
        map_path = os.path.join("artifacts", "publisher_map.json")
        if not os.path.exists(map_path):
            return publisher
        with open(map_path, encoding="utf-8") as f:
            mapping = json.load(f)
        top = set(mapping.get("top_publishers", []))
        other = mapping.get("other_label", "Other")
        if publisher in top or publisher == other:
            return publisher
        return other


class PredictPipeline:
    def __init__(self):
        self.model_path = os.path.join("artifacts", "model.pkl")
        self.preprocessor_path = os.path.join("artifacts", "preprocessor.pkl")
        self._model = None
        self._preprocessor = None

    def _load(self):
        if self._preprocessor is None:
            with open(self.preprocessor_path, "rb") as f:
                self._preprocessor = pickle.load(f)
        if self._model is None:
            with open(self.model_path, "rb") as f:
                self._model = pickle.load(f)

    def predict(self, input_df):
        try:
            logging.info(
                f"Predicting for Platform={input_df.iloc[0]['Platform']}, "
                f"Year={input_df.iloc[0]['Year']}, Genre={input_df.iloc[0]['Genre']}, "
                f"Publisher={input_df.iloc[0]['Publisher']}"
            )
            self._load()
            # transform only — never fit_transform on live prediction data
            transformed = self._preprocessor.transform(input_df)
            prediction = float(self._model.predict(transformed)[0])
            prediction = max(prediction, 0.0)
            logging.info(f"Prediction result: {prediction:.4f}M units")
            return prediction
        except Exception as e:
            logging.error("Prediction failed")
            raise CustomException(e, sys) from e
