@echo off
REM Run SimDock Pro 3.1
REM Portable launcher - finds Python automatically
set PYTHONPATH=%~dp0

echo Starting SimDock Pro 3.1...

REM 1. Try generic python command first
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo Using system Python...
    python "%~dp0main.py" %*
) ELSE (
    REM 2. Try common Conda paths if system python not found
    if exist "%USERPROFILE%\Miniconda3\python.exe" (
        echo Using Miniconda Python...
        "%USERPROFILE%\Miniconda3\python.exe" "%~dp0main.py" %*
    ) ELSE (
        if exist "%USERPROFILE%\anaconda3\python.exe" (
            echo Using Anaconda Python...
            "%USERPROFILE%\anaconda3\python.exe" "%~dp0main.py" %*
        ) ELSE (
            echo [ERROR] Python not found! Please install Python 3.9+ or Miniconda.
            echo Expected locations: PATH, %USERPROFILE%\Miniconda3, or %USERPROFILE%\anaconda3
            pause
            exit /b 1
        )
    )
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Application crashed or exited with an error.
    pause
)
