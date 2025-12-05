@echo off
REM Тестирование Docker установки

echo ========================================
echo   Проверка Docker окружения
echo ========================================
echo.

echo [1/5] Проверка Docker...
docker --version
if %errorlevel% neq 0 (
    echo [ОШИБКА] Docker не установлен!
    pause
    exit /b 1
)
echo [OK] Docker установлен

echo.
echo [2/5] Проверка Docker Compose...
docker-compose --version
if %errorlevel% neq 0 (
    echo [ОШИБКА] Docker Compose не установлен!
    pause
    exit /b 1
)
echo [OK] Docker Compose установлен

echo.
echo [3/5] Проверка .env файла...
if not exist .env (
    echo [ОШИБКА] Файл .env не найден!
    pause
    exit /b 1
)
echo [OK] Файл .env существует

echo.
echo [4/5] Проверка структуры проекта...
if not exist data\ (
    echo [ОШИБКА] Папка data/ не найдена!
    pause
    exit /b 1
)
if not exist data\data_lamp.txt (
    echo [ПРЕДУПРЕЖДЕНИЕ] Файл data_lamp.txt не найден!
)
echo [OK] Структура проекта в порядке

echo.
echo [5/5] Тестовая сборка образа...
docker-compose build
if %errorlevel% neq 0 (
    echo [ОШИБКА] Не удалось собрать образ!
    pause
    exit /b 1
)
echo [OK] Образ успешно собран

echo.
echo ========================================
echo   Все проверки пройдены!
echo   Можно запускать: start.bat
echo ========================================
pause
