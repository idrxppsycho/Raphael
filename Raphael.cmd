@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
  py -3 -m raphael %*
  goto done
)
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 is needed to run Raphael from source. Install it from https://www.python.org/downloads/ or use Raphael.exe.
  pause
  exit /b 1
)
python -m raphael %*
:done
if errorlevel 1 pause
endlocal
