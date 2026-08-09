@echo off
title Publish Sonnets Website

rem Double-click this to publish the Website folder to the live site.
rem It hands off to sync_site.py, which does the work and explains what happened.

where py >nul 2>nul
if %errorlevel%==0 (
    py "%~dp0sync_site.py"
    goto :eof
)

where python >nul 2>nul
if %errorlevel%==0 (
    python "%~dp0sync_site.py"
    goto :eof
)

echo.
echo   Python isn't installed, so this tool can't run.
echo.
echo   Install it from https://www.python.org/downloads/
echo   (tick "Add Python to PATH" during setup), then double-click this again.
echo   If Python is already installed, bring this to Claude Code.
echo.
pause
