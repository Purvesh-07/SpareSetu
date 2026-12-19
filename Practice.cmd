@echo off
cd /d "%~dp0"
if not exist "offline_demo.py" (
  echo Extract the entire ZIP first using Extract All, then open this file from the extracted project.
  pause
  exit /b 1
)
python offline_demo.py
pause
