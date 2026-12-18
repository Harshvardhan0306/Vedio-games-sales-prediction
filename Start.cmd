@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
  echo Follow the first-time setup in README.md to create the Python environment.
  pause
  exit /b 1
)
for %%F in (milestone.pkl model.pkl preprocessor.pkl metrics.json model_linear_regression.pkl model_decision_tree.pkl model_random_forest.pkl model_gradient_boosting.pkl model_xgboost.pkl) do if not exist "artifacts\%%F" goto train
goto serve
:train
echo Training missing models. This may take several minutes.
"venv\Scripts\python.exe" -m src.pipeline.train_pipeline
if errorlevel 1 goto failed
:serve
"venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0
:failed
pause
exit /b 1
