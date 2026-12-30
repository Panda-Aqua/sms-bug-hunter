@echo off
rem Sets up the project in its own .venv folder, then runs the tests and the demo.
setlocal
cd /d "%~dp0"

set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.11 or newer was not found. Install it from python.org, then run this again.
  goto failed
)

echo Setting up. This can take a minute or two.
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -e ".[dev]" || goto failed
".venv\Scripts\python.exe" -m pytest -q || goto failed
".venv\Scripts\python.exe" -m smslab demo || goto failed

echo.
echo Setup worked. Each FAIL above is a planted bug, so it belongs there.
pause
exit /b 0

:failed
echo.
echo Setup stopped. Copy the text above and paste it to Claude.
pause
exit /b 1
