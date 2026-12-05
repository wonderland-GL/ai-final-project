@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 启动组队吧...
python -m streamlit run app.py
pause
