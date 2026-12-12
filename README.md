# Aeroplanes Tracker (PostgreSQL + OpenSky API)

Проект для сбора данных о самолетах, находящихся в воздушном пространстве выбранных стран, с использованием API Nominatim и OpenSky Network и сохранения их в базу данных PostgreSQL.

## Установка и запуск

1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
2. Создайте файл .env на основе .env.example и укажите параметры подключения к PostgreSQL.
3. Запустите основной скрипт:
   ```bash
   python main.py
   ```
