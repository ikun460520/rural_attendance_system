@echo off
chcp 936 >nul
title ֹͣϵͳ
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launcher.ps1" -Action stop
echo.
pause >nul
