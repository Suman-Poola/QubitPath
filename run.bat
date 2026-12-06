@echo off
rem Double-click to launch Ancillia. Options are passed through, e.g.  run.bat -Lan  (see run.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
if errorlevel 1 pause
