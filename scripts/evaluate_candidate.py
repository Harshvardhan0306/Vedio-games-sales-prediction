"""Compare a regularized alternative on training folds only."""
import numpy as np
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from xgboost import XGBRegressor
from src.components.model_trainer import ModelTrainer
from src.components.data_transformation import DataTransformation

X,y,_,_,prep=DataTransformation().initiate_data_transformation("artifacts/train.csv","artifacts/test.csv")
folds=list(GroupKFold(5).split(X,y,X.Name))
expanded = clone(prep).set_params(title__max_features=2500, title__ngram_range=(1,3))
for name, estimator in [
    ("Expanded title features",ModelTrainer._pipeline(expanded,XGBRegressor(n_jobs=3, random_state=42))),
    ("Median baseline",DummyRegressor(strategy="median")),
    ("Regularized XGBoost",ModelTrainer._pipeline(prep,XGBRegressor(n_jobs=3,max_depth=4,min_child_weight=6,learning_rate=.08,n_estimators=160,random_state=42)))
]:
    pred=np.maximum(0,cross_val_predict(estimator,X,y,cv=folds))
    print(name, np.mean([r2_score(y.iloc[i],pred[i]) for _,i in folds]),mean_absolute_error(y,pred))
