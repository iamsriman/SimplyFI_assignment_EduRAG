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
"%PY%" -c "import importlib.metadata as m; assert all(m.version(k).split('+')[0]==v for k,v in (s.split('==') for s in open('requirements.txt').read().splitlines()))" 2>nul
if errorlevel 1 (
  "%PY%" -m pip install --no-cache-dir -r requirements.txt
  if errorlevel 1 exit /b 1
)
if not exist .cache\models\sentence-transformers\all-MiniLM-L6-v2\model.safetensors goto download
if exist .cache\models\cross-encoder\ms-marco-MiniLM-L-6-v2\model.safetensors goto ingest
:download
"%PY%" -m scripts.models
if errorlevel 1 exit /b 1
:ingest
"%PY%" -m scripts.ingest
if errorlevel 1 exit /b 1
echo Open http://127.0.0.1:8501 in your browser
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
