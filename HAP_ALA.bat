@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONNOUSERSITE=1"
set "VENV=%LOCALAPPDATA%\ALA\gui04-py312"
set "RUN=%VENV%\Scripts\python.exe"
title ALA - Albanian Linguistic Annotator
echo ALA v0.4 - Anila Çepani
if exist "%RUN%" goto deps
py -3.12 -c "import struct; assert struct.calcsize('P')==8" >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv "%VENV%"
if errorlevel 1 goto failed
goto deps
:fallback
python -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8" >nul 2>&1
if errorlevel 1 goto needpy
python -m venv "%VENV%"
if errorlevel 1 goto failed
:deps
"%RUN%" -c "from importlib.metadata import version; import ufal.udpipe,xlsxwriter; assert version('ufal.udpipe')=='1.3.1.1' and version('XlsxWriter')=='3.3.5'" >nul 2>&1
if not errorlevel 1 goto launch
echo Po instalohen UDPipe dhe XlsxWriter. Nevojitet internet.
"%RUN%" -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r "windows_gui.txt"
if errorlevel 1 goto failed
:launch
"%RUN%" -u "nderfaqja.py"
if errorlevel 1 goto failed
exit /b 0
:needpy
echo Instaloni Python 3.12 per Windows x64 nga https://www.python.org/downloads/windows/
echo Aktivizoni Python Launcher ose Add Python to PATH dhe rihapni HAP_ALA.bat.
pause
exit /b 1
:failed
echo Nisja nuk perfundoi. Kontrolloni mesazhin me siper dhe LEXO_MUA.txt.
pause
exit /b 1
