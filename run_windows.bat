@echo off
setlocal
cd /d "%~dp0"
if not exist .cache mkdir .cache
set "TEMP=%CD%\.cache"
set "TMP=%TEMP%"
set "PYTHONIOENCODING=utf-8"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  py -3.12 -m venv .venv
  if errorlevel 1 exit /b 1
)
"%PY%" -c "from scripts.verify_setup import check_packages; check_packages()" 2>nul
if errorlevel 1 (
  "%PY%" -m pip install --no-cache-dir -r requirements.txt
  if errorlevel 1 exit /b 1
)
echo Open http://127.0.0.1:8501 in your browser
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
