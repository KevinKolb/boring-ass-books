@echo off
cd /d "%~dp0"
title Book farm - live status
venv\Scripts\python.exe repo\tools\farm.py --watch
pause
