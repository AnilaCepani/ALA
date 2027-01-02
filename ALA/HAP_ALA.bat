@echo off
setlocal
title ALA Base v0.3 - Anila Cepani
pushd "%~dp0Programi" || goto missing
if not exist "Python\python.exe" goto missing
if not exist "nderfaqja.py" goto missing
echo ALA po hapet ne shfletues. Mbajeni hapur kete dritare.
"Python\python.exe" -X utf8 -B -u "nderfaqja.py"
if errorlevel 1 goto problem
popd
exit /b 0
:missing
echo Shpaketoni te gjithe arkivin me Extract All dhe hapni HAP_ALA.bat nga dosja ALA.
pause
exit /b 1
:problem
echo Nisja nuk u krye. Shihni UDHEZUESI.html dhe kontrolloni dosjen Programi.
pause
exit /b 1
