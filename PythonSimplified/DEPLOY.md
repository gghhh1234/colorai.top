# 🚀 Инструкция по деплою

## Быстрый деплой на Streamlit Cloud

### Шаг 1: Подготовка репозитория

1. Создайте репозиторий на GitHub
2. Загрузите все файлы проекта (кроме `.env`)
3. Убедитесь, что файлы `requirements.txt` и `app.py` находятся в корне проекта

### Шаг 2: Настройка Streamlit Cloud

1. Перейдите на [share.streamlit.io](https://share.streamlit.io/)
2. Войдите через GitHub
3. Нажмите "New app"
4. Выберите ваш репозиторий
5. Укажите путь к файлу: `PythonSimplified/app.py`
6. Нажмите "Advanced settings"

### Шаг 3: Добавление секретов

В разделе "Secrets" добавьте:

```toml
GEMINI_API_KEY = "ваш_api_ключ"
```

### Шаг 4: Деплой

1. Нажмите "Deploy!"
2. Дождитесь завершения установки зависимостей
3. Приложение будет доступно по уникальной ссылке

---

## Локальный деплой

### Вариант 1: Простой запуск

```bash
cd PythonSimplified
pip install -r requirements.txt
streamlit run app.py
```

### Вариант 2: С использованием uv (быстрее)

```bash
cd PythonSimplified
uv pip install -r requirements.txt
streamlit run app.py
```

### Вариант 3: Запуск на сервере

```bash
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

---

## Деплой через Docker

### Создание образа

```bash
cd PythonSimplified
docker build -t spectro-analyzer .
```

### Запуск контейнера

```bash
docker run -p 8501:8501 --env-file .env spectro-analyzer
```

### Docker Compose (опционально)

Создайте `docker-compose.yml`:

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8501:8501"
    env_file:
      - .env
    volumes:
      - ./data:/app/data
      - ./images:/app/images
```

Запуск:

```bash
docker-compose up
```

---

## Деплой на VPS/VDS

### 1. Подключение к серверу

```bash
ssh user@your-server-ip
```

### 2. Установка зависимостей

```bash
sudo apt update
sudo apt install python3 python3-pip git
```

### 3. Клонирование проекта

```bash
git clone https://github.com/your-username/your-repo.git
cd your-repo/PythonSimplified
```

### 4. Установка Python-пакетов

```bash
pip3 install -r requirements.txt
```

### 5. Настройка .env

```bash
nano .env
# Добавьте: GEMINI_API_KEY=ваш_ключ
```

### 6. Запуск с помощью systemd

Создайте файл `/etc/systemd/system/spectro.service`:

```ini
[Unit]
Description=Spectro Analyzer
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/PythonSimplified
ExecStart=/usr/local/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

Запуск:

```bash
sudo systemctl daemon-reload
sudo systemctl enable spectro
sudo systemctl start spectro
```

### 7. Настройка Nginx (опционально)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

---

## Проверка работоспособности

После деплоя проверьте:

1. ✅ Приложение открывается в браузере
2. ✅ Можно загрузить файл спектра
3. ✅ Анализ работает (проверьте API-ключ)
4. ✅ Графики отображаются корректно
5. ✅ Можно сохранить новый эталон

---

## Устранение проблем

### Ошибка: ModuleNotFoundError

```bash
pip install -r requirements.txt --upgrade
```

### Ошибка: Permission denied

```bash
chmod +x app.py
sudo chown -R $USER:$USER .
```

### Ошибка: Port already in use

```bash
# Найти процесс
lsof -i :8501

# Убить процесс
kill -9 <PID>
```

### Приложение не запускается

```bash
# Проверьте логи
streamlit run app.py --logger.level=debug
```

---

## Обновление приложения

### На Streamlit Cloud

1. Сделайте push изменений в GitHub
2. Streamlit Cloud автоматически обновит приложение

### На сервере

```bash
cd /path/to/PythonSimplified
git pull
sudo systemctl restart spectro
```

---

## Мониторинг

### Просмотр логов

```bash
# Streamlit Cloud - в веб-интерфейсе
# Локально
streamlit run app.py --logger.level=info

# Systemd
sudo journalctl -u spectro -f
```

---

## Безопасность

1. ✅ Никогда не коммитьте `.env` в Git
2. ✅ Используйте `.gitignore`
3. ✅ Храните API-ключи в секретах
4. ✅ Регулярно обновляйте зависимости
5. ✅ Используйте HTTPS для продакшена

---

**Успешного деплоя! 🚀**
