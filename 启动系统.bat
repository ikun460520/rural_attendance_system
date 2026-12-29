@echo off
chcp 936 >nul
title 农村公益岗位考勤与补贴管理系统
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launcher.ps1" -Action start
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" echo 启动未完成，请查看上面的提示。
echo 按任意键关闭本窗口（关闭后服务仍在后台运行）。
pause >nul
exit /b %RC%
