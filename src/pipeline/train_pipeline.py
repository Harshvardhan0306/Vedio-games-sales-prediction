import sys

from src.components.data_ingestion import DataIngestion
from src.components.data_transformation import DataTransformation
from src.components.model_trainer import ModelTrainer
from src.exception import CustomException
from src.logger import logging


def run_training_pipeline():
    try:
        logging.info("==== Training pipeline started ====")

        train_path, test_path = DataIngestion().initiate_data_ingestion()
        X_train, y_train, X_test, y_test, preprocessor = (
            DataTransformation().initiate_data_transformation(train_path, test_path)
        )

        print("Transformed training shape:", getattr(X_train, "shape", X_train))
        print("Transformed test shape:", getattr(X_test, "shape", X_test))

        report = ModelTrainer().initiate_model_trainer(
            X_train, y_train, X_test, y_test, preprocessor=preprocessor
        )

        logging.info("==== Training pipeline finished ====")
        return report

    except Exception as e:
        raise CustomException(e, sys) from e


if __name__ == "__main__":
    result = run_training_pipeline()
    print("\nModel comparison summary (CV R²):")
    for name, info in result["models"].items():
        marker = " ← selected" if name == result["selected_model"] else ""
        print(f"  {name}: {info['cv_r2_mean']:.4f}{marker}")
    tm = result["test_metrics"]
    print(
        f"  Tuned test — R²={tm['r2']:.4f} | RMSE={tm['rmse']:.4f} | "
        f"MAE={tm['mae']:.4f} | MSE={tm['mse']:.4f}"
    )
