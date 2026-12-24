@echo off
echo === Building Safarium ===

REM 1. PyInstaller
pyinstaller --noconfirm --clean --onedir --windowed --name Safarium --icon=icon.ico main.py
if errorlevel 1 goto :error

REM 2. Inno Setup (مسیر نصب را در صورت نیاز تغییر دهید)
set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
%ISCC% safarium.iss
if errorlevel 1 goto :error

echo === Done! Installer at dist\Safarium-Setup.exe ===
exit /b 0

:error
echo Build failed.
exit /b 1