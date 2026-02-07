@echo off
REM Windows 一键启动 - 双击或在 CMD 中运行
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -NoProfile -File "%~dp0start_dev.ps1"
pause
