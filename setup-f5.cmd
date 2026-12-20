@echo off
cd /d "%~dp0"
call npm.cmd install --prefix "%TEMP%\hust-dfir-f5stegojs-012" --ignore-scripts --no-audit --no-fund --save-exact f5stegojs@0.1.2
pause
