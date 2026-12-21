# NAILÉ — Telegram-бот для nail-студии

**Русский** · [English](README.en.md)

![NAILÉ Logo](assets/logo.png)

## Описание
Бот для записи клиентов на услуги маникюра. Демо-продукт для портфолио и последующей продажи частным nail-мастерам и небольшим beauty-студиям.

## Возможности
- Каталог услуг и цены
- Онлайн-запись через FSM (7 шагов)
- Личный кабинет клиента: предстоящие записи, история, отмена
- Админ-панель: статистика, записи, услуги, клиенты, расписание, настройки, галерея
- Автоматические напоминания за 24 часа и за 2 часа до визита
- Уведомления мастеру и клиенту о создании, отмене и смене статуса записи
- Демонстрационный режим `/demo`

## Требования
- Python 3.11+
- Telegram Bot Token
- Docker (опционально)

## Получение Telegram Bot Token
1. Откройте Telegram и найдите @BotFather.
2. Отправьте `/newbot`, следуйте инструкциям.
3. Скопируйте полученный токен в `.env` в переменную `BOT_TOKEN`.

## Настройка ADMIN_ID
1. Узнайте свой Telegram ID (например, через @userinfobot).
2. Запишите его в `.env` в переменную `ADMIN_ID`.
3. Для указания Telegram-ID мастера используйте `MASTER_TELEGRAM_ID`.

## Заполнение .env
Скопируйте `.env.example` в `.env` и заполните обязательные поля:
- `BOT_TOKEN` — токен бота
- `ADMIN_ID` — Telegram ID администратора
- `MASTER_TELEGRAM_ID` — Telegram ID мастера
- `STUDIO_NAME` — название студии
- `TIMEZONE` — часовой пояс (по умолчанию `Europe/Moscow`)
- `DATABASE_URL` — строка подключения к БД

## Локальный запуск
### SQLite (по умолчанию)
```bash
cp .env.example .env
# Отредактируйте .env

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

### PostgreSQL (продакшен)
```bash
cp .env.example .env
# Укажите DATABASE_URL=postgresql+asyncpg://user:pass@localhost/naile
pip install -r requirements.txt
alembic upgrade head
python -m bot.main
```

## Миграции Alembic
```bash
alembic revision --autogenerate -m "описание"
alembic upgrade head
```
История миграций: `alembic/versions/`.

## Запуск через Docker
```bash
cp .env.example .env
# Отредактируйте .env
docker compose up --build
```

## Запуск с PostgreSQL через Docker Compose
```bash
cp .env.example .env
# Укажите DATABASE_URL=postgresql+asyncpg://naile:naile@postgres:5432/naile
docker compose up -d postgres
docker compose up --build
```

## Остановка и перезапуск
```bash
docker compose down
docker compose up -d
```

## Резервное копирование базы данных
SQLite-файл хранится в `./data/naile.db`. Для бэкапа достаточно скопировать его:
```bash
cp data/naile.db data/naile.db.backup.$(date +%Y%m%d)
```

## Обновление проекта
```bash
git pull
docker compose up -d --build
```

## Решение распространённых проблем
- Бот не запускается: проверьте `BOT_TOKEN` и `ADMIN_ID` в `.env`.
- База данных заблокирована: убедитесь, что нет параллельных процессов, пишущих в `naile.db`.
- Напоминания не отправляются: проверьте `MASTER_TELEGRAM_ID` и логи в `./logs/bot.log`.
- Кнопки не работают после обновления: перезапустите бота.

## Тестирование
```bash
python -m pytest tests/ -v
```

## Лицензия
MIT
