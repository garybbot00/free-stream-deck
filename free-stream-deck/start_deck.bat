@echo off
cd /d "%~dp0"
title Stream Deck PC Server
echo.
echo Starting Stream Deck Server...
echo.

python --version >nul 2>&1
if %errorlevel%==0 (
    echo Found python command. Launching server.py...
    echo.
    python server.py
    goto end
)

py -3 --version >nul 2>&1
if %errorlevel%==0 (
    echo Found py -3 launcher. Launching server.py...
    echo.
    py -3 server.py
    goto end
)

echo [ERROR] Python 3 was not found in PATH.
echo Please install Python 3 from https://www.python.org/downloads/
echo During installation, check "Add Python to PATH".

:end
echo.
pause
