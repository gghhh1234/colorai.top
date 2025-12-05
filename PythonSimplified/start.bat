@echo off
REM Скрипт запуска для Windows

echo ========================================
echo   Spectro Analyzer - Запуск (Windows)
echo ========================================
echo.

REM Проверка наличия Docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ОШИБКА] Docker не установлен!
    echo Установите Docker Desktop: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Проверка наличия .env файла
if not exist .env (
    echo [ПРЕДУПРЕЖДЕНИЕ] Файл .env не найден!
    echo Создайте файл .env с вашим GEMINI_API_KEY
    echo.
    echo Пример:
    echo GEMINI_API_KEY=your_api_key_here
    echo.
    pause
    exit /b 1
)

echo [1/3] Остановка старых контейнеров...
docker-compose down

echo.
echo [2/3] Сборка образа...
docker-compose build

echo.
echo [3/3] Запуск приложения...
docker-compose up -d

echo.
echo ========================================
echo   Приложение запущено!
echo   URL: http://localhost:8501
echo ========================================
echo.
echo Для просмотра логов: docker-compose logs -f
echo Для остановки: docker-compose down
echo.
pause
