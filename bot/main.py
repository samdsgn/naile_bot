"""Точка входа бота NAILÉ."""

import asyncio
import logging
import logging.handlers
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeDefault

from bot.config import settings
from bot.database.engine import async_session
from bot.database.repository import init_db
from bot.handlers import start, catalog, booking, my_bookings, gallery, about, contacts
from bot.handlers import admin as admin_handlers
from bot.handlers import demo as demo_handlers
from bot.handlers import faq as faq_handlers
from bot.middlewares.auth import AuthMiddleware
from bot.middlewares.rate_limit import RateLimitMiddleware
from bot.services import scheduler as scheduler_service

# Логирование
LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.handlers.RotatingFileHandler(
            LOG_DIR / "bot.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
            encoding="utf-8",
        ),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("naile")


def _register_routers(dp: Dispatcher) -> None:
    dp.include_router(start.router)
    dp.include_router(catalog.router)
    dp.include_router(booking.router)
    dp.include_router(my_bookings.router)
    dp.include_router(gallery.router)
    dp.include_router(about.router)
    dp.include_router(contacts.router)
    dp.include_router(admin_handlers.router)
    dp.include_router(demo_handlers.router)
    dp.include_router(faq_handlers.router)


BOT_COMMANDS = [
    BotCommand(command="start", description="Главное меню"),
    BotCommand(command="catalog", description="Каталог услуг"),
    BotCommand(command="gallery", description="Галерея работ"),
    BotCommand(command="mybookings", description="Мои записи"),
    BotCommand(command="about", description="О студии"),
    BotCommand(command="contacts", description="Контакты"),
    BotCommand(command="admin", description="Администрирование"),
    BotCommand(command="demo", description="Демонстрационный режим"),
]


async def _set_bot_commands(bot: Bot) -> None:
    try:
        await bot.set_my_commands(BOT_COMMANDS, scope=BotCommandScopeDefault())
    except Exception as exc:
        logger.warning("Не удалось установить команды бота: %s", exc)


async def main() -> None:
    errors = settings.validate()
    if errors:
        for err in errors:
            logger.critical(err)
        sys.exit(1)

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Инициализация БД
    async with async_session() as session:
        await init_db(session)
    logger.info("База данных инициализирована")

    # Планировщик напоминаний
    scheduler_service.start_scheduler(bot)

    # Middleware
    dp.update.middleware(RateLimitMiddleware(settings.RATE_LIMIT_MAX_REQUESTS, settings.RATE_LIMIT_WINDOW))
    dp.update.middleware(AuthMiddleware())

    # Глобальный обработчик ошибок
    dp.errors.register(_global_error_handler)

    # Роутеры
    _register_routers(dp)

    # Команды бота
    await _set_bot_commands(bot)

    logger.info("Бот NAILÉ запущен")
    await dp.start_polling(bot)


async def _global_error_handler(event: object) -> bool:
    update = getattr(event, "update", None)
    exception = getattr(event, "exception", None)
    logger.exception("Глобальная ошибка: %s", exception)
    return True


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен")
