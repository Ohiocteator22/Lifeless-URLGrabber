@echo off
rem ============================================================
rem  URLGrab Windows build script
rem  Usage:  build-windows.bat   (run from the repo folder)
rem  Produces dist\URLGrab\URLGrab.exe
rem ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo 🪟 URLGrab — Windows build
echo ==========================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo ❌ Python not found. Install Python 3.10+ from https://python.org
    echo    Be sure to tick "Add Python to PATH" during install.
    exit /b 1
)

python -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo ❌ tkinter is missing — reinstall Python from python.org
    echo    ^(the standard installer always includes it^).
    exit /b 1
)

rem --- 1. Virtual environment + Python dependencies -------------------------
echo → Creating virtualenv .venv …
if not exist .venv (
    python -m venv .venv || (echo ❌ venv creation failed & exit /b 1)
)
call .venv\Scripts\activate.bat

echo → Installing Python dependencies …
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
python -m pip install --quiet pyinstaller

rem --- 2. FFmpeg + FFprobe ----------------------------------------------------
if exist ffmpeg.exe if exist ffprobe.exe (
    echo → Reusing existing ffmpeg.exe / ffprobe.exe
    goto ffmpeg_done
)
echo → Downloading FFmpeg ^(yt-dlp/FFmpeg-Builds, win64^) …
powershell -NoProfile -Command ^
  "Invoke-WebRequest -Uri 'https://github.com/yt-dlp/FFmpeg-Builds/releases/latest/download/ffmpeg-master-latest-win64-gpl.zip' -OutFile 'ffmpeg.zip'"
if errorlevel 1 (
    echo ⚠ Download failed. Get ffmpeg.exe + ffprobe.exe from
    echo   https://github.com/yt-dlp/FFmpeg-Builds/wiki/Latest
    echo   and place them next to this script, then re-run.
    exit /b 1
)
powershell -NoProfile -Command ^
  "Expand-Archive -Path 'ffmpeg.zip' -DestinationPath 'ffmpeg_tmp' -Force"
for /r ffmpeg_tmp %%f in (ffmpeg.exe)  do copy /y "%%f" ffmpeg.exe  >nul
for /r ffmpeg_tmp %%f in (ffprobe.exe) do copy /y "%%f" ffprobe.exe >nul
powershell -NoProfile -Command "Remove-Item 'ffmpeg.zip','ffmpeg_tmp' -Recurse -Force"
:ffmpeg_done

rem --- 3. aria2c (optional) ----------------------------------------------------
if exist aria2c.exe (
    echo → Bundling existing aria2c.exe
    goto aria_done
)
if not exist aria2c.exe (
    echo → aria2c not found — skipping optional accelerator.
    echo   Optional: download aria2 from https://github.com/aria2/aria2/releases
    echo   and place aria2c.exe next to this script, then re-run.
)
:aria_done

rem --- 4. Build -----------------------------------------------------------------
echo → Building URLGrab.exe …
set BIN_FLAGS=
if exist ffmpeg.exe  set BIN_FLAGS=%BIN_FLAGS% --add-binary "ffmpeg.exe;."
if exist ffprobe.exe set BIN_FLAGS=%BIN_FLAGS% --add-binary "ffprobe.exe;."
if exist aria2c.exe  set BIN_FLAGS=%BIN_FLAGS% --add-binary "aria2c.exe;."

pyinstaller ^
    --noconfirm --windowed --clean ^
    --name "URLGrab" ^
    --icon icon.ico ^
    %BIN_FLAGS% ^
    --add-data "profiles.json;." ^
    --collect-all yt_dlp ^
    --collect-all ttkbootstrap ^
    --collect-all tkinterdnd2 ^
    --collect-all pystray ^
    --collect-all PIL ^
    URLGrab.py

echo.
echo ✅ Done!
echo.
echo Your app is at:  dist\URLGrab\URLGrab.exe
echo ^(Tip: the whole dist\URLGrab folder is portable — zip it to share.^)
echo.
deactivate
endlocal
