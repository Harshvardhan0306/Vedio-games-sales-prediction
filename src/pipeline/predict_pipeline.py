import json
import os
import re
import sys
import pickle
from functools import lru_cache
from threading import Lock

import pandas as pd

from src.exception import CustomException
from src.logger import logging
from src.utils.data_service import load_publisher_choices, load_metrics
from src.pipeline import portable
from src.config.allowed_models import ALLOWED_MODELS


_load_lock = Lock()


@lru_cache(maxsize=5)
def _read_model(path, modified_ns):
    # The timestamp invalidates the cache after retraining.
    with open(path, "rb") as stream:
        return pickle.load(stream)


class CustomData:
    """Turn form / API inputs into a one-row DataFrame for the preprocessor."""

    def __init__(self, Platform, Year, Genre, Publisher, Name="Unknown Title"):
        self.Platform = Platform
        self.Year = Year
        self.Genre = Genre
        self.Publisher = Publisher
        self.Name = Name or "Unknown Title"

    def to_dataframe(self):
        try:
            publisher = self._map_publisher(self.Publisher)
            return pd.DataFrame(
                {
                    "Name": [self.Name],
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
        mapping = {}
        if os.path.exists(map_path):
            with open(map_path, encoding="utf-8") as f:
                mapping = json.load(f)
        top = set(load_publisher_choices()) - {"Other"}
        other = mapping.get("other_label", "Other")
        if publisher == "Other / Independent":
            return other
        if publisher in top or publisher == other:
            return publisher
        return other


class PredictPipeline:
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name
        self.model_path = self._model_path(model_name)
        self.preprocessor_path = os.path.join("artifacts", "preprocessor.pkl")
        self._model = None
        self._preprocessor = None

    @staticmethod
    def _model_path(model_name: str | None) -> str:
        if model_name is None or model_name == "Best model":
            return os.path.join("artifacts", "model.pkl")
        if model_name not in ALLOWED_MODELS:
            raise ValueError(f"Model '{model_name}' is not allowed.")
        slug = re.sub(r"[^a-z0-9]+", "_", model_name.lower()).strip("_")
        return os.path.join("artifacts", f"model_{slug}.pkl")

    @staticmethod
    def local_ready():
        return all(os.path.isfile(PredictPipeline._model_path(name))
                   for name in [None, *ALLOWED_MODELS]) and os.path.isfile("artifacts/preprocessor.pkl")

    @staticmethod
    def ready():
        return PredictPipeline.local_ready() or portable.available()

    def _load(self):
        if self._model is None:
            with _load_lock:
                self._model = _read_model(self.model_path, os.stat(self.model_path).st_mtime_ns)
        if self._preprocessor is None and not (
            hasattr(self._model, "named_steps")
            and "preprocessor" in self._model.named_steps
        ):
            with open(self.preprocessor_path, "rb") as f:
                self._preprocessor = pickle.load(f)

    def predict(self, input_df):
        return self.predict_many(input_df)[0]

    def predict_many(self, input_df):
        try:
            if not self.local_ready() and portable.available():
                name = self.model_name
                if name in (None, "Best model"):
                    name = load_metrics()["winner"]
                return portable.score(name, input_df)
            self._load()
            if self._preprocessor is not None:
                # Legacy models expect separately transformed metadata.
                input_df = self._preprocessor.transform(
                    input_df.drop(columns=["Name"], errors="ignore")
                )
            return [max(float(value), 0.0) for value in self._model.predict(input_df)]
        except Exception as e:
            logging.error("Prediction failed")
            raise CustomException(e, sys) from e
