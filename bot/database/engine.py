"""Асинхронный движок и сессия SQLAlchemy."""

from __future__ import annotations

from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from bot.config import settings


def make_engine() -> AsyncEngine:
    db_path = settings.DATABASE_URL
    if "sqlite" in db_path:
        # Убедимся, что папка для БД существует
        db_file = Path(db_path.split("///")[-1])
        db_file.parent.mkdir(parents=True, exist_ok=True)
    return create_async_engine(
        db_path,
        echo=False,
        connect_args={"check_same_thread": False},
        isolation_level="SERIALIZABLE",
    )


engine: AsyncEngine = make_engine()

async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
