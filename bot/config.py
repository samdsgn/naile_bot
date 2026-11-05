"""NAILÉ Bot — конфигурация."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


class Settings:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    ADMIN_ID: int = int(os.getenv("ADMIN_ID", "0"))
    MASTER_TELEGRAM_ID: int = int(os.getenv("MASTER_TELEGRAM_ID", "0"))
    STUDIO_NAME: str = os.getenv("STUDIO_NAME", "NAILÉ")
    TIMEZONE: str = os.getenv("TIMEZONE", "Europe/Moscow")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./data/naile.db",
    )
    RATE_LIMIT_MAX_REQUESTS: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "30"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "60"))

    def validate(self) -> list[str]:
        errors = []
        if not self.BOT_TOKEN:
            errors.append("BOT_TOKEN не задан в .env")
        if self.ADMIN_ID == 0:
            errors.append("ADMIN_ID не задан в .env")
        return errors


settings = Settings()
