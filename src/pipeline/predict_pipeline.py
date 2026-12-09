import sys
import pickle

import pandas as pd

from src.exception import CustomException


class CustomData:
    """Turn form / API inputs into a one-row DataFrame for the preprocessor."""

    def __init__(self, Platform, Year, Genre, Publisher):
        self.Platform = Platform
        self.Year = Year
        self.Genre = Genre
        self.Publisher = Publisher

    def to_dataframe(self):
        try:
            return pd.DataFrame(
                {
                    "Platform": [self.Platform],
                    "Year": [self.Year],
                    "Genre": [self.Genre],
                    "Publisher": [self.Publisher],
                }
            )
        except Exception as e:
            raise CustomException(e, sys) from e


class PredictPipeline:
    def __init__(self):
        self.model_path = "artifacts/model.pkl"
        self.preprocessor_path = "artifacts/preprocessor.pkl"

    def predict(self, input_df):
        try:
            with open(self.preprocessor_path, "rb") as f:
                preprocessor = pickle.load(f)
            with open(self.model_path, "rb") as f:
                model = pickle.load(f)

            # transform only — never fit_transform on live prediction data
            transformed = preprocessor.transform(input_df)
            prediction = float(model.predict(transformed)[0])
            return max(prediction, 0.0)  # sales can't be negative

        except Exception as e:
            raise CustomException(e, sys) from e
