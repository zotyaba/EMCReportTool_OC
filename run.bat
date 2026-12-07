@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "FLAG=%TEMP%\emc_ready_%RANDOM%%RANDOM%.tmp"
if exist "%FLAG%" del "%FLAG%" >nul 2>&1
where python >nul 2>&1
if errorlevel 1 (
    set "PY=py -3"
) else (
    set "PY=python"
)
start "" /b %PY% -m emc_analyzer.splash "%FLAG%"
%PY% -m emc_analyzer --ready-flag "%FLAG%"
if errorlevel 1 (
    echo.
    echo A program hibaval leallt. A reszletek: emc_analyzer.log
    pause
)
