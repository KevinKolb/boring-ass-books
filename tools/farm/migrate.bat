@echo off
cd /d "%~dp0"
title Move audio to the bucket
venv\Scripts\python.exe repo\tools\migrate_audio.py
pause
