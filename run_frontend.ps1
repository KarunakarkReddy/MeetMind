$ErrorActionPreference = "Stop"
if (-not (Test-Path ".venv\Scripts\python.exe")) { throw "Run .\setup.ps1 first." }
& ".\.venv\Scripts\python.exe" -m streamlit run frontend\streamlit_app.py
