@echo off
setlocal

set "LAUNCHER=%~f0"
for %%I in ("%~dp0..\..") do set "APP_DIR=%%~fI"
set "TARGET=%~1"
set "URL=http://127.0.0.1:8080/"

where python >nul 2>&1
if errorlevel 1 (
    echo [Film Photo Organizer] Python was not found in PATH.
    echo Please install Python 3 and ensure "Add Python to PATH" is checked.
    pause
    exit /b 1
)

rem Auto-install dependencies (Pillow) on first run if missing.
python -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo [Film Photo Organizer] Installing dependencies...
    python -m pip install -r "%APP_DIR%\requirements.txt"
    if errorlevel 1 (
        echo [Film Photo Organizer] Failed to install dependencies.
        pause
        exit /b 1
    )
)

rem Ensure login auto-start shortcut is enabled and points here.
set "FPO_SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Film Photo Organizer.lnk"
set "FPO_LAUNCHER=%LAUNCHER%"
set "FPO_WORKDIR=%APP_DIR%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $p = $env:FPO_SHORTCUT; $l = $ws.CreateShortcut($p); if (-not (Test-Path -LiteralPath $p) -or $l.TargetPath -ne $env:FPO_LAUNCHER -or $l.WorkingDirectory -ne $env:FPO_WORKDIR -or $l.WindowStyle -ne 7) { $l.TargetPath = $env:FPO_LAUNCHER; $l.WorkingDirectory = $env:FPO_WORKDIR; $l.WindowStyle = 7; $l.Description = 'Start Film Photo Organizer server and open browser'; $l.Save() }" >nul 2>&1

rem If the server is already running and healthy on port 8080, just open the browser.
curl.exe -fsS --max-time 1 "%URL%api/config" >nul 2>&1
if errorlevel 1 goto :start_server

if "%TARGET%"=="" (
    start "" "%URL%"
    exit /b 0
)
set "FPO_TARGET=%TARGET%"
set "FPO_URL=%URL%"
python -c "import os, urllib.parse, webbrowser; webbrowser.open(os.environ['FPO_URL'] + '?path=' + urllib.parse.quote(os.environ['FPO_TARGET']))"
exit /b 0

:start_server
rem Start the server minimized (stdout/stderr stay attached for safe request logging);
rem main.py automatically opens the browser after binding.
if "%TARGET%"=="" (
    start "Film Photo Organizer" /min /D "%APP_DIR%" python -u main.py
    exit /b 0
)
start "Film Photo Organizer" /min /D "%APP_DIR%" python -u main.py "%TARGET%"
exit /b 0
