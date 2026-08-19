@echo off
REM Start Phi-4 Mini Assistant Server in background on Windows
REM
REM This script starts the assistant server and keeps it running in the background.
REM A new terminal window will open and remain visible.
REM
REM To stop the server: Close the terminal window or press Ctrl+C

setlocal enabledelayedexpansion

REM Get the script directory
set SCRIPT_DIR=%~dp0

REM Activate virtual environment if it exists
if exist "%SCRIPT_DIR%..\env\Scripts\activate.bat" (
    call "%SCRIPT_DIR%..\env\Scripts\activate.bat"
)

REM Change to project root
cd /d "%SCRIPT_DIR%.."

REM Check if FastAPI and uvicorn are installed
python -c "import fastapi; import uvicorn" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install fastapi uvicorn requests -q
    if errorlevel 1 (
        echo Error: Failed to install packages
        pause
        exit /b 1
    )
)

REM Start the server in a new window
echo Starting Phi-4 Mini Assistant Server...
echo.
echo The server will start on http://127.0.0.1:8000
echo.
echo To send messages to the assistant, open a new terminal and run:
echo   python scripts\phi4_assistant_client.py "Your question here"
echo.
echo Press Ctrl+C to stop the server.
echo.

start "Phi-4 Assistant Server" python scripts\phi4_assistant_server.py

echo.
echo Server started in new window. This window will close in 3 seconds.
timeout /t 3 /nobreak
