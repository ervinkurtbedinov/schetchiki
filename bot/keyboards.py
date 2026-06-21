from aiogram.types import (
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


def houses_keyboard(houses: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for house in houses:
        builder.button(text=house["name"], callback_data=f"house:{house['id']}")
    builder.adjust(1)
    return builder.as_markup()


def devices_keyboard(devices: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for device in devices:
        builder.button(text=device["name"], callback_data=f"device:{device['id']}")
    builder.adjust(1)
    return builder.as_markup()


def confirm_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Сохранить", callback_data="reading:confirm")
    builder.button(text="Отменить", callback_data="reading:cancel")
    builder.adjust(2)
    return builder.as_markup()


def confirm_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Сохранить"), KeyboardButton(text="Отменить")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def remove_reply_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()
