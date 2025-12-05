@echo off
REM Скрипт остановки для Windows

echo ========================================
echo   Spectro Analyzer - Остановка
echo ========================================
echo.

docker-compose down

echo.
echo Приложение остановлено!
pause
