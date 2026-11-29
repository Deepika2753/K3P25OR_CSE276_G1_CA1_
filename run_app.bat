@echo off
setlocal
REM FloodGuard NW India - start the Streamlit app using the project virtual environment.

cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Virtual environment missing.
    echo Run run_pipeline.bat once to create it and install requirements.
    pause
    exit /b 1
)

if not exist models\flood_models.joblib (
    echo Missing: models\flood_models.joblib
    echo Run run_pipeline.bat, or restore the supplied models folder.
    pause
    exit /b 1
)

if not exist models\rain_forecaster.joblib (
    echo Missing: models\rain_forecaster.joblib
    echo Run run_pipeline.bat, or restore the supplied models folder.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat || exit /b 1
python -m streamlit run app\app.py

if errorlevel 1 (
    echo.
    echo Streamlit stopped with an error. See the message above.
    pause
    exit /b 1
)
