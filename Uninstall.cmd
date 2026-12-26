@echo off
setlocal
title Afterimage
if not exist "%~dp0python\python.exe" goto nopy
"%~dp0python\python.exe" "%~dp0installer\afterimage.py" --uninstall %*
pause
exit /b
:nopy
echo This is the source code only. Please download the complete package from the Releases page.
pause
