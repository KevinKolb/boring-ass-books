@echo off
cd /d "%~dp0"
title Boring Ass Books - one book
set BOOK=%~1
if "%BOOK%"=="" (
  echo Books and their names are listed by status.bat ^(first column^).
  set /p BOOK=Which book should this computer work on? Type its name, like frankenstein: 
)
:loop
venv\Scripts\python.exe repo\tools\farm.py --book "%BOOK%"
if %errorlevel%==42 goto loop
echo.
echo This computer has stopped working on %BOOK% ^(finished, or stopped^). Its "occupied" mark is removed.
pause
