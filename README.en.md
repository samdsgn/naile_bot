# NAILÉ — Telegram Bot for Nail Studio

[Русский](README.md) · **English**

![NAILÉ Logo](assets/logo.png)

## Overview
A booking bot for manicure services. A demo product built for the portfolio and for selling to independent nail artists and small beauty studios.

## Features
- Service catalogue with prices
- Online booking as an FSM (7 steps)
- Client area: upcoming appointments, history, cancellation
- Admin panel: stats, bookings, services, clients, schedule, settings, gallery
- Automatic reminders 24 hours and 2 hours before the visit
- Notifications to master and client on creation, cancellation and status change
- Demo mode `/demo`

## Requirements
- Python 3.11+
- Telegram Bot Token
- Docker (optional)

## Getting a Telegram Bot Token
1. Open Telegram and find @BotFather.
2. Send `/newbot` and follow the instructions.
3. Put the token into `.env` as `BOT_TOKEN`.

## Setting ADMIN_ID
1. Find your Telegram ID (for example via @userinfobot).
2. Put it into `.env` as `ADMIN_ID`.
3. Use `MASTER_TELEGRAM_ID` for the master's Telegram ID.

## Filling in .env
Copy `.env.example` to `.env` and fill in the required fields:
- `BOT_TOKEN` — bot token
- `ADMIN_ID` — admin Telegram ID
- `MASTER_TELEGRAM_ID` — master Telegram ID
- `STUDIO_NAME` — studio name
- `TIMEZONE` — time zone (default `Europe/Moscow`)
- `DATABASE_URL` — database connection string

## Running locally
### SQLite (default)
```bash
cp .env.example .env
# edit .env

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

### PostgreSQL (production)
```bash
cp .env.example .env
# set DATABASE_URL=postgresql+asyncpg://user:pass@localhost/naile
pip install -r requirements.txt
alembic upgrade head
python -m bot.main
```

## Alembic migrations
```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```
Migration history lives in `alembic/versions/`.

## Running with Docker
```bash
cp .env.example .env
# edit .env
docker compose up --build
```

## Running with PostgreSQL via Docker Compose
```bash
cp .env.example .env
# set DATABASE_URL=postgresql+asyncpg://naile:***@postgres:5432/naile
docker compose up -d postgres
docker compose up --build
```

## Stopping and restarting
```bash
docker compose down
docker compose up -d
```

## Database backup
The SQLite file lives in `./data/naile.db`. Copying it is a complete backup:
```bash
cp data/naile.db data/naile.db.backup.$(date +%Y%m%d)
```

## Updating
```bash
git pull
docker compose up -d --build
```

## Troubleshooting
- Bot does not start: check `BOT_TOKEN` and `ADMIN_ID` in `.env`.
- Database is locked: make sure no parallel process writes to `naile.db`.
- Reminders are not sent: check `MASTER_TELEGRAM_ID` and the log at `./logs/bot.log`.
- Buttons stopped working after an update: restart the bot.

## Tests
```bash
python -m pytest tests/ -v
```

## License
MIT
