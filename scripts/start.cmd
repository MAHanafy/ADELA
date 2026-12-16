@echo off
rem Work from the repository folder, one level above this scripts folder.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo First run scripts\setup.cmd to create the application environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" src\app.py %*
if errorlevel 1 pause
