@echo off
cd /d "%~dp0"
venv\Scripts\python.exe repo\tools\farm.py --status
pause
