@echo off
title Cocoon - Automated Data Cleaning Engine
color 0B

echo =================================================================
echo             COCOON DATA CLEANING SYSTEM STARTUP
echo =================================================================
echo.

:: Check for virtual environment
if not exist "venv" (
    echo [INFO] Virtual environment 'venv' not found. Creating one...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment. Ensure Python is installed.
        pause
        exit /b 1
    )
    echo [SUCCESS] Virtual environment created.
)

echo [INFO] Verifying packages in virtual environment...
venv\Scripts\pip install -r requirements.txt
if errorlevel 1 (
    echo [WARNING] Dependency installation failed. Trying to proceed anyway...
)

echo.
echo =================================================================
echo  Cocoon Server is starting...
echo  Open your web browser and navigate to:
echo.
echo  --^>  http://127.0.0.1:8000
echo.
echo  Press Ctrl+C in this terminal window to stop the server.
echo =================================================================
echo.

:: Start FastAPI server with Uvicorn
venv\Scripts\python -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
if errorlevel 1 (
    echo.
    echo [ERROR] Server crashed or could not start. Ensure port 8000 is free.
    pause
)
