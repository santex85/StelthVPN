"""Keyboard builders for bot."""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import List, Optional


def get_main_menu() -> ReplyKeyboardMarkup:
    """Get main menu keyboard."""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🛒 Купить подписку"))
    builder.add(KeyboardButton(text="👤 Мой профиль"))
    builder.add(KeyboardButton(text="📖 Инструкции"))
    builder.add(KeyboardButton(text="💬 Поддержка"))
    builder.adjust(2, 2)
    return builder.as_markup(resize_keyboard=True)


def get_plans_keyboard(plans: List[dict]) -> InlineKeyboardMarkup:
    """Get plans selection keyboard."""
    builder = InlineKeyboardBuilder()
    for plan in plans:
        builder.add(InlineKeyboardButton(
            text=f"{plan['name']} - ${plan['price_usd']}",
            callback_data=f"plan_{plan['id']}"
        ))
    builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"))
    builder.adjust(1)
    return builder.as_markup()


def get_currencies_keyboard() -> InlineKeyboardMarkup:
    """Get cryptocurrency selection keyboard."""
    builder = InlineKeyboardBuilder()
    currencies = [
        ("USDT (TRC20)", "USDT"),
        ("TON", "TON"),
        ("Bitcoin", "BTC"),
        ("Monero", "XMR"),
    ]
    for name, code in currencies:
        builder.add(InlineKeyboardButton(
            text=name,
            callback_data=f"currency_{code}"
        ))
    builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"))
    builder.adjust(2)
    return builder.as_markup()


def get_payment_keyboard(payment_url: str) -> InlineKeyboardMarkup:
    """Get payment keyboard with link."""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="💳 Оплатить",
        url=payment_url
    ))
    builder.add(InlineKeyboardButton(
        text="✅ Проверить оплату",
        callback_data="check_payment"
    ))
    builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"))
    builder.adjust(1)
    return builder.as_markup()


def get_back_keyboard() -> InlineKeyboardMarkup:
    """Get back button keyboard."""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🔙 Назад", callback_data="back"))
    return builder.as_markup()


