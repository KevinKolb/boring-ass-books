@echo off
setlocal
cd /d "%~dp0"
echo === Boring Ass Books audio farm: one-time setup ===
echo.
set NEED=0

where git >nul 2>nul
if errorlevel 1 (
  echo Installing Git...
  winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
  set NEED=1
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo Installing ffmpeg...
  winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  set NEED=1
)
py -3.12 --version >nul 2>nul
if errorlevel 1 (
  echo Installing Python 3.12...
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
  set NEED=1
)
if "%NEED%"=="1" (
  echo.
  echo Some programs were just installed. CLOSE this window, open a new one, and run setup.bat again.
  pause
  exit /b 0
)

echo Downloading the farm scripts...
if not exist repo\.git (
  git clone --depth 1 --filter=blob:none --sparse --no-tags https://github.com/KevinKolb/boring-ass-books repo
  if errorlevel 1 (
    echo Could not download from GitHub. Check the internet connection and run setup.bat again.
    pause
    exit /b 1
  )
)
git -C repo sparse-checkout set --no-cone /audio-state/ /tools/ /index.html /books/*/audio/progress.json

echo Installing the Microsoft C++ runtime the voice software needs...
winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-source-agreements --accept-package-agreements
echo Installing the voice software (a few minutes)...
if not exist venv\Scripts\python.exe py -3.12 -m venv venv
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

if not exist upload.key (
  echo.
  echo Paste the upload secret that Kevin saved for this farm, then press Enter.
  set /p UPKEY=Upload secret: 
  >upload.key echo %UPKEY%
)

echo Keeping this computer awake while plugged in...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0

echo.
echo Testing the connection to GitHub. A sign-in window may open: sign in with the GitHub account that owns Boring Ass Books.
venv\Scripts\python.exe repo\tools\farm.py --check
echo.
echo If the last line above says OK, setup is done. Double-click run.bat to start recording.
pause
