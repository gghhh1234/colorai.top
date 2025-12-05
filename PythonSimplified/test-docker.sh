#!/bin/bash
# Тестирование Docker установки

echo "========================================"
echo "  Проверка Docker окружения"
echo "========================================"
echo ""

echo "[1/5] Проверка Docker..."
if ! command -v docker &> /dev/null; then
    echo "[ОШИБКА] Docker не установлен!"
    exit 1
fi
echo "[OK] Docker установлен: $(docker --version)"

echo ""
echo "[2/5] Проверка Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    echo "[ОШИБКА] Docker Compose не установлен!"
    exit 1
fi
echo "[OK] Docker Compose установлен: $(docker-compose --version)"

echo ""
echo "[3/5] Проверка .env файла..."
if [ ! -f .env ]; then
    echo "[ОШИБКА] Файл .env не найден!"
    exit 1
fi
echo "[OK] Файл .env существует"

echo ""
echo "[4/5] Проверка структуры проекта..."
if [ ! -d data ]; then
    echo "[ОШИБКА] Папка data/ не найдена!"
    exit 1
fi
if [ ! -f data/data_lamp.txt ]; then
    echo "[ПРЕДУПРЕЖДЕНИЕ] Файл data_lamp.txt не найден!"
fi
echo "[OK] Структура проекта в порядке"

echo ""
echo "[5/5] Тестовая сборка образа..."
docker-compose build
if [ $? -ne 0 ]; then
    echo "[ОШИБКА] Не удалось собрать образ!"
    exit 1
fi
echo "[OK] Образ успешно собран"

echo ""
echo "========================================"
echo "  Все проверки пройдены!"
echo "  Можно запускать: ./start.sh"
echo "========================================"
