@echo off
cd /d "%~dp0"
title Boring Ass Books - one book
set BOOK=%~1
if not "%BOOK%"=="" goto loop
:ask
echo Getting the list of books...
echo.
venv\Scripts\python.exe repo\tools\farm.py --list
set BOOK=
set /p BOOK=Type the number of the book this computer should work on, then press Enter: 
if "%BOOK%"=="" goto ask
:loop
venv\Scripts\python.exe repo\tools\farm.py --book "%BOOK%"
if %errorlevel%==42 goto loop
echo.
echo This computer has stopped working on that book ^(finished, or stopped^). Its "occupied" mark is removed.
pause
