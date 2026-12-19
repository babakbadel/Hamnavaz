@echo off
cd /d "%~dp0"
py -3.12 scripts\start-local.py
if errorlevel 1 pause
