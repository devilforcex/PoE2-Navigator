@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
set "PY=D:\Python\Python313\python.exe"
if not exist "%PY%" set "PY=python.exe"
"%PY%" -I -B install.py
if errorlevel 1 (
  echo Installation stopped. Check the messages above.
  pause
  exit /b 1
)
call Start.cmd
