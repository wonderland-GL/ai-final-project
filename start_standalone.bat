@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 启动组队吧（零依赖版）...
python standalone_app.py
pause
