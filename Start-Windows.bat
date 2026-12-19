@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 goto runpy
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 goto runpython
echo CloudMediaArchiver needs Python 3.11 or newer.
choice /C YN /M "Install Python 3.13 now"
if errorlevel 2 goto done
where winget >nul 2>&1
if errorlevel 1 (
  echo Install Microsoft App Installer from the Microsoft Store, then reopen this launcher.
  goto done
)
winget install --exact --id Python.Python.3.13 --source winget --accept-source-agreements --accept-package-agreements
if errorlevel 1 goto failed
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (
  "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" download.py
  goto done
)
if exist "%ProgramFiles%\Python313\python.exe" (
  "%ProgramFiles%\Python313\python.exe" download.py
  goto done
)
echo Python installed. Reopen this launcher to refresh PATH.
goto done
:runpy
py -3 download.py
goto done
:runpython
python download.py
goto done
:failed
echo Python installation failed. Visit https://www.python.org/downloads/
:done
pause
