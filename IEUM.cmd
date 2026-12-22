@echo off
cd /d "%~dp0"
python run.py --ieum
if errorlevel 1 pause
