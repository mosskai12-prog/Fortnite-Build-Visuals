@echo off
title Fortnite Build Visuals
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Python launcher was not found. Install Python 3.13 first.
    pause
    exit /b 1
)

py -3.13 -m pip install -r requirements.txt
if errorlevel 1 (
    echo Could not install the required packages.
    pause
    exit /b 1
)

py -3.13 src\main.py
if errorlevel 1 pause
