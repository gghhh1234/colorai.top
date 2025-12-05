#!/bin/bash
# Скрипт запуска для Linux/Ubuntu

echo "========================================"
echo "  Spectro Analyzer - Запуск (Linux)"
echo "========================================"
echo ""

# Проверка наличия Docker
if ! command -v docker &> /dev/null; then
    echo "[ОШИБКА] Docker не установлен!"
    echo "Установите Docker:"
    echo "  sudo apt-get update"
    echo "  sudo apt-get install docker.io docker-compose"
    exit 1
fi

# Проверка наличия docker-compose
if ! command -v docker-compose &> /dev/null; then
    echo "[ОШИБКА] docker-compose не установлен!"
    echo "Установите docker-compose:"
    echo "  sudo apt-get install docker-compose"
    exit 1
fi

# Проверка наличия .env файла
if [ ! -f .env ]; then
    echo "[ПРЕДУПРЕЖДЕНИЕ] Файл .env не найден!"
    echo "Создайте файл .env с вашим GEMINI_API_KEY"
    echo ""
    echo "Пример:"
    echo "GEMINI_API_KEY=your_api_key_here"
    echo ""
    exit 1
fi

echo "[1/3] Остановка старых контейнеров..."
docker-compose down

echo ""
echo "[2/3] Сборка образа..."
docker-compose build

echo ""
echo "[3/3] Запуск приложения..."
docker-compose up -d

echo ""
echo "========================================"
echo "  Приложение запущено!"
echo "  URL: http://localhost:8501"
echo "========================================"
echo ""
echo "Для просмотра логов: docker-compose logs -f"
echo "Для остановки: docker-compose down"
echo ""
