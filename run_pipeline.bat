@echo off
setlocal
REM FloodGuard NW India - one-time setup + full pipeline (Windows).
REM Safe version: existing trained models are NOT deleted before retraining.
REM If retraining succeeds, src\run_pipeline.py overwrites them with fresh models.

cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Creating virtual environment...
    python -m venv .venv || goto :err
)

call .venv\Scripts\activate.bat || goto :err
python -m pip install --upgrade pip || goto :err
python -m pip install -r requirements.txt || goto :err

echo.
echo [1/4] Generating / preparing data...
python src\generate_data.py || goto :err

echo.
echo [2/4] Training and evaluating models...
python src\run_pipeline.py || goto :err

echo.
echo [3/4] Preparing Kaggle files...
python src\prepare_kaggle.py || goto :err

echo.
echo [4/4] Running leakage test...
python tests\test_no_leakage.py || goto :err

if not exist models\flood_models.joblib goto :models_missing
if not exist models\rain_forecaster.joblib goto :models_missing

echo.
echo Pipeline finished OK.
echo Both trained model files are present.
echo Now run: run_app.bat
pause
exit /b 0

:models_missing
echo.
echo FAILED - pipeline ended without creating both required model files.
echo Existing model files, if any, were preserved.
pause
exit /b 1

:err
echo.
echo FAILED - see the error message above.
echo Existing trained model files were NOT deleted, so run_app.bat can still use them if compatible.
pause
exit /b 1
