@echo off
setlocal
cd /d "%~dp0"
echo === Boring Ass Books audio farm: one-time setup ===
echo.
rem Programs are installed with winget when this computer has it, otherwise downloaded directly.
rem Downloaded copies go where no administrator rights are needed: Git and Python into the user's
rem own Programs folder, ffmpeg into the bin folder here (farm.py adds it to PATH by itself).
set "GITDIR=%LOCALAPPDATA%\Programs\Git\cmd"
set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%GITDIR%\git.exe" set "PATH=%GITDIR%;%PATH%"
if exist "%~dp0bin\ffmpeg.exe" set "PATH=%~dp0bin;%PATH%"
set HASWINGET=0
where winget >nul 2>nul && set HASWINGET=1
if not exist dl mkdir dl
set PS=powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12';

rem ---------- Git ----------
where git >nul 2>nul
if not errorlevel 1 goto git_ok
echo Installing Git...
if "%HASWINGET%"=="1" winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
if exist "%ProgramFiles%\Git\cmd\git.exe" set "PATH=%ProgramFiles%\Git\cmd;%PATH%"
where git >nul 2>nul
if not errorlevel 1 goto git_ok
echo Downloading Git for Windows...
%PS% ((Invoke-RestMethod https://api.github.com/repos/git-for-windows/git/releases/latest).assets | Where-Object name -match '^Git-[0-9.]+-64-bit\.exe$' | Select-Object -First 1).browser_download_url | Set-Content -Encoding ascii dl\git-url.txt"
set GITURL=
if exist dl\git-url.txt set /p GITURL=<dl\git-url.txt
if "%GITURL%"=="" goto fail_git
call :download %GITURL% dl\git-setup.exe
if not exist dl\git-setup.exe goto fail_git
dl\git-setup.exe /VERYSILENT /NORESTART /CURRENTUSER /SUPPRESSMSGBOXES
if exist "%GITDIR%\git.exe" set "PATH=%GITDIR%;%PATH%"
where git >nul 2>nul
if errorlevel 1 goto fail_git
:git_ok
echo Git: OK

rem ---------- ffmpeg ----------
where ffmpeg >nul 2>nul
if not errorlevel 1 goto ffmpeg_ok
echo Installing ffmpeg...
if not exist bin mkdir bin
echo Downloading ffmpeg (about 100 MB; the bar below shows progress)...
call :download https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip dl\ffmpeg.zip
if exist dl\ffmpeg.zip goto ffmpeg_unzip
echo That server did not answer; trying a second source...
call :download https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip dl\ffmpeg.zip
if not exist dl\ffmpeg.zip goto fail_ffmpeg
:ffmpeg_unzip
echo Unpacking ffmpeg...
if exist dl\ffmpeg rmdir /s /q dl\ffmpeg
mkdir dl\ffmpeg
tar -xf dl\ffmpeg.zip -C dl\ffmpeg 2>nul
if errorlevel 1 %PS% Expand-Archive -Force dl\ffmpeg.zip dl\ffmpeg"
for /r dl\ffmpeg %%f in (ff*.exe) do copy /y "%%f" bin >nul
if not exist bin\ffmpeg.exe goto fail_ffmpeg
set "PATH=%~dp0bin;%PATH%"
:ffmpeg_ok
echo ffmpeg: OK

rem ---------- Python 3.12 ----------
set "PY=py -3.12"
%PY% --version >nul 2>nul
if not errorlevel 1 goto py_ok
set "PY="%PYEXE%""
if exist "%PYEXE%" goto py_ok
echo Installing Python 3.12...
if "%HASWINGET%"=="1" winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
if exist "%PYEXE%" goto py_ok
echo Downloading Python 3.12...
call :download https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe dl\python-setup.exe
if not exist dl\python-setup.exe goto fail_py
dl\python-setup.exe /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=0 Include_test=0
if not exist "%PYEXE%" goto fail_py
:py_ok
echo Python: OK

rem ---------- Microsoft C++ runtime (the voice software needs it) ----------
echo Installing the Microsoft C++ runtime the voice software needs (Windows may ask for permission)...
if "%HASWINGET%"=="1" (
  winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-source-agreements --accept-package-agreements
) else (
  call :download https://aka.ms/vs/17/release/vc_redist.x64.exe dl\vc_redist.x64.exe
  if exist dl\vc_redist.x64.exe dl\vc_redist.x64.exe /install /quiet /norestart
)

rem ---------- farm scripts ----------
echo Downloading the farm scripts...
if exist repo\.git goto repo_ok
git clone --depth 1 --filter=blob:none --sparse --no-tags https://github.com/KevinKolb/boring-ass-books repo
if errorlevel 1 (
  echo Could not download from GitHub. Check the internet connection and run setup.bat again.
  pause
  exit /b 1
)
:repo_ok
git -C repo sparse-checkout set --no-cone /audio-state/ /tools/ /index.html /books/*/audio/progress.json
git -C repo fetch -q --depth 1 --no-tags origin main
git -C repo reset -q --hard origin/main

rem ---------- latest farm .bat files ----------
rem Every farm gets the newest run/book/status/watch/migrate.bat from the repo. setup.bat itself is
rem replaced at the very end, because Windows reads a running .bat file line by line.
echo Updating the farm's .bat files to the latest versions...
for %%f in (run.bat book.bat status.bat watch.bat migrate.bat README.txt) do (
  if exist "repo\tools\farm\%%f" copy /y "repo\tools\farm\%%f" "%%f" >nul
)

rem ---------- voice software ----------
echo Installing the voice software (a few minutes)...
if not exist venv\Scripts\python.exe %PY% -m venv venv
venv\Scripts\python.exe -m pip install --quiet --upgrade pip
venv\Scripts\python.exe -m pip install --quiet kokoro-onnx soundfile pillow numpy
if errorlevel 1 (
  echo The voice software failed to install. Run setup.bat again; if it fails twice, send me the messages above.
  pause
  exit /b 1
)
venv\Scripts\python.exe -c "import onnxruntime, kokoro_onnx, soundfile"
if errorlevel 1 (
  echo The voice software did not load. If it mentions a DLL, restart the computer and run setup.bat again.
  pause
  exit /b 1
)

if exist upload.key goto key_ok
echo.
echo Paste the upload secret (copy it from upload.key in the farm folder on another farm computer), then press Enter.
set /p UPKEY=Upload secret:
>upload.key echo %UPKEY%
:key_ok

echo Keeping this computer awake while plugged in...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
rem Closing the lid while plugged in does nothing (instead of sleeping).
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /setactive SCHEME_CURRENT

echo.
echo Testing the connection to GitHub. A sign-in window may open: sign in with the GitHub account that owns Boring Ass Books.
venv\Scripts\python.exe repo\tools\farm.py --check
echo.
echo If the last line above says OK, setup is done. Double-click run.bat to start recording.
pause
if exist repo\tools\farm\setup.bat (copy /y repo\tools\farm\setup.bat "%~f0" >nul & exit /b 0)
exit /b 0

:fail_git
echo.
echo FAILED: Git could not be installed. Install it by hand from https://git-scm.com/download/win then run setup.bat again.
pause
exit /b 1
:fail_ffmpeg
echo.
echo FAILED: ffmpeg could not be downloaded. Check the internet connection and run setup.bat again.
pause
exit /b 1
:fail_py
echo.
echo FAILED: Python 3.12 could not be installed. Install it by hand from https://www.python.org/downloads/release/python-31210/ then run setup.bat again.
pause
exit /b 1

:download
rem Download %1 to %2 with a progress bar (curl.exe is built into Windows 10 and 11).
if exist "%~2" del /q "%~2"
where curl.exe >nul 2>nul
if errorlevel 1 goto download_ps
curl.exe -L --fail --retry 3 --connect-timeout 30 -# -o "%~2" "%~1"
if not errorlevel 1 exit /b 0
if exist "%~2" del /q "%~2"
:download_ps
%PS% Invoke-WebRequest -UseBasicParsing '%~1' -OutFile '%~2'"
exit /b 0
