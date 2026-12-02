@echo off
cd /d "%~dp0"
title Boring Ass Books audio farm
:loop
venv\Scripts\python.exe repo\tools\farm.py
if %errorlevel%==42 goto loop
echo.
echo The farm has stopped. Close this window, or double-click run.bat to start it again.
pause
