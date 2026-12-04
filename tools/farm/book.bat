@echo off
cd /d "%~dp0"
title Boring Ass Books - one book
set BOOK=%~1
if not "%BOOK%"=="" goto loop
:ask
echo Getting the list of books...
echo.
if exist book.choice del /q book.choice
venv\Scripts\python.exe repo\tools\farm.py --choose book.choice
if errorlevel 1 goto done
set BOOK=
if exist book.choice set /p BOOK=<book.choice
if "%BOOK%"=="" goto ask
:loop
venv\Scripts\python.exe repo\tools\farm.py --book "%BOOK%"
if %errorlevel%==42 goto loop
if %errorlevel%==3 (
  echo.
  echo Finished that book. Picking the next one...
  set BOOK=
  goto ask
)
:done
echo.
echo This computer has stopped working on that book ^(finished, or stopped^). Its "occupied" mark is removed.
pause
