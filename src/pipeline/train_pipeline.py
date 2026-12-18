import sys

from src.components.data_ingestion import DataIngestion
from src.components.data_transformation import DataTransformation
from src.components.model_trainer import ModelTrainer
from src.components.milestone import train_milestone
from src.exception import CustomException
from src.logger import logging


def run_training_pipeline():
    try:
        logging.info("==== Training pipeline started ====")

        train_path, test_path = DataIngestion().initiate_data_ingestion()
        X_train, y_train, X_test, y_test, preprocessor = (
            DataTransformation().initiate_data_transformation(train_path, test_path)
        )

        print("Training feature frame:", getattr(X_train, "shape", X_train))
        print("Held-out feature frame:", getattr(X_test, "shape", X_test))

        report = ModelTrainer().initiate_model_trainer(
            X_train, y_train, X_test, y_test, preprocessor=preprocessor
        )

        train_milestone(X_train, y_train, DataTransformation().get_data_transformer())
        logging.info("==== Training pipeline finished ====")
        return report

    except Exception as e:
        raise CustomException(e, sys) from e


if __name__ == "__main__":
    result = run_training_pipeline()
    print("\nModel comparison summary (grouped CV MAE):")
    for name, info in result["models"].items():
        marker = " <- selected" if name == result["selected_model"] else ""
        print(f"  {name}: MAE={info['cv_mae']:.4f}, R2={info['cv_r2_mean']:.4f}{marker}")
    tm = result["test_metrics"]
    print(
        f"  Group holdout — R²={tm['r2']:.4f} | RMSE={tm['rmse']:.4f} | "
        f"MAE={tm['mae']:.4f}"
    )
