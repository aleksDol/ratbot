"""Пакет обработчиков команд и сообщений."""

from bot.handlers.admin import router as admin_router
from bot.handlers.cook import router as cook_router
from bot.handlers.errors import router as errors_router
from bot.handlers.favorites import router as favorites_router
from bot.handlers.menu import router as menu_router
from bot.handlers.onboarding import router as onboarding_router
from bot.handlers.premium import router as premium_router
from bot.handlers.referral import router as referral_router
from bot.handlers.start import router as start_router

__all__ = [
    "start_router",
    "onboarding_router",
    "menu_router",
    "cook_router",
    "errors_router",
    "favorites_router",
    "referral_router",
    "premium_router",
    "admin_router",
]

