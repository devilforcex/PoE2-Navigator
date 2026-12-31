@echo off
setlocal
cd /d "%~dp0"
if /I not "%CD%"=="D:\Vault\PoE2-Navigator" (
    echo Use D:\Vault\PoE2-Navigator\Start.cmd
    pause
    exit /b 1
)
if not exist ".venv\Scripts\pythonw.exe" (
    echo Run Install.cmd first.
    pause
    exit /b 1
)
set "TEMP=%CD%\.runtime\tmp"
set "TMP=%TEMP%"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
start "" ".venv\Scripts\pythonw.exe" -B -E -s main.py
