"""Точка входа в Telegram-бота «Шеф-Рат»."""

import asyncio
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.config import settings
from bot.api.payment_webhook import create_webhook_app
from bot.database.base import init_db
from bot.database.engine import close_connections, engine, get_redis
from bot.database.seeds import seed_admin, seed_defaults
from bot.handlers import (
    admin_router,
    cook_router,
    errors_router,
    favorites_router,
    menu_router,
    onboarding_router,
    premium_router,
    referral_router,
    start_router,
)
from bot.middlewares.auth import AuthMiddleware
from bot.services.maintenance_service import cleanup_old_generations


async def on_startup() -> None:
    """Функция подготавливает подключения, таблицы и сиды перед запуском polling."""
    logging.getLogger(__name__).info("Bot startup initiated")
    await get_redis().ping()
    await init_db(engine)
    await seed_admin()
    await seed_defaults()
    await cleanup_old_generations(days=30)
    logging.getLogger(__name__).info("Bot startup completed")


async def on_shutdown(bot: Bot) -> None:
    """Функция корректно завершает внешние подключения бота."""
    logging.getLogger(__name__).info("Bot shutdown initiated")
    await close_connections()
    await bot.session.close()
    logging.getLogger(__name__).info("Bot shutdown completed")


async def start_webhook_server(bot: Bot) -> web.AppRunner:
    """Функция поднимает HTTP-сервер для webhook ЮKassa."""
    app = create_webhook_app(bot)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host=settings.webhook_host, port=settings.webhook_port)
    await site.start()
    return runner


def setup_dispatcher() -> Dispatcher:
    """Функция создаёт диспетчер и подключает все роутеры."""
    dp = Dispatcher()
    auth_middleware = AuthMiddleware()
    dp.message.middleware(auth_middleware)
    dp.callback_query.middleware(auth_middleware)
    dp.include_router(start_router)
    dp.include_router(onboarding_router)
    dp.include_router(menu_router)
    dp.include_router(cook_router)
    dp.include_router(favorites_router)
    dp.include_router(referral_router)
    dp.include_router(premium_router)
    dp.include_router(admin_router)
    dp.include_router(errors_router)
    return dp


def setup_logging() -> None:
    """Функция настраивает логирование в файл и консоль."""
    logs_dir = Path("logs")
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_format = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"

    file_handler = RotatingFileHandler(logs_dir / "bot.log", maxBytes=5_000_000, backupCount=5, encoding="utf-8")
    stream_handler = logging.StreamHandler()
    logging.basicConfig(level=logging.INFO, format=log_format, handlers=[file_handler, stream_handler])


async def main() -> None:
    """Функция запускает бота в режиме long polling."""
    setup_logging()
    await on_startup()

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = setup_dispatcher()
    webhook_runner = await start_webhook_server(bot)

    try:
        await dp.start_polling(bot)
    finally:
        await webhook_runner.cleanup()
        await on_shutdown(bot)


if __name__ == "__main__":
    asyncio.run(main())
