@echo off
setlocal
cd /d "%~dp0"
if not defined IC_BUNDLE if exist "%LOCALAPPDATA%\InsightCopilot\bundle.path" set /p "IC_BUNDLE="<"%LOCALAPPDATA%\InsightCopilot\bundle.path"
if not defined IC_BUNDLE goto cloud
if not exist "%IC_BUNDLE%\service.py" goto cloud
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
echo Keep this window open. Press Ctrl+C to stop the local workspace.
if not defined IC_PLANNER_ENV if exist "%LOCALAPPDATA%\InsightCopilot\planner.path" set /p "IC_PLANNER_ENV="<"%LOCALAPPDATA%\InsightCopilot\planner.path"
if not defined IC_PLANNER_ENV goto local
if not exist "%IC_PLANNER_ENV%" goto local
"%PY%" -B preview_v3.py --bundle "%IC_BUNDLE%" --planner-env "%IC_PLANNER_ENV%" --open
goto done
:local
"%PY%" -B preview_v3.py --bundle "%IC_BUNDLE%" --open
:done
if errorlevel 1 (
 echo Check Python 3.13 and port 18660. If already running, open http://127.0.0.1:18660/
 pause
)
exit /b
:cloud
echo No authorized local bundle configured. Opening hosted research.
start "" "https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/?forest"
