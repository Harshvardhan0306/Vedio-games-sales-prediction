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
        X_train, y_train, X_test, y_test = (
            DataTransformation().initiate_data_transformation(train_path, test_path)
        )

        print("Transformed training shape:", X_train.shape)
        print("Transformed test shape:", X_test.shape)

        comparison = ModelTrainer().initiate_model_trainer(
            X_train, y_train, X_test, y_test
        )

        logging.info("==== Training pipeline finished ====")
        return comparison

    except Exception as e:
        raise CustomException(e, sys) from e


if __name__ == "__main__":
    result = run_training_pipeline()
    print("\nModel comparison summary:")
    for name, score in result["cv_scores"].items():
        marker = " ← selected" if name == result["selected_model"] else ""
        print(f"  {name}: CV R² = {score:.4f}{marker}")
    print(f"  Test R² after tuning: {result['test_r2']:.4f}")
