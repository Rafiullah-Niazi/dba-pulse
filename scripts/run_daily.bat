@echo off
rem DBA-Pulse daily run: starts the pipeline and appends the output to output\daily_run.log
cd /d "%~dp0.."
call venv\Scripts\activate.bat
set PYTHONUTF8=1
echo ===== %date% %time% ===== >> output\daily_run.log
python main.py >> output\daily_run.log 2>&1
