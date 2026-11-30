@echo off
title ARDTZYY CONVERTER // Offline Document Converter
cd /d "%~dp0"
echo Menjalankan server lokal 100%% offline di http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
