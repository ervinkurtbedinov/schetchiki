from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.filters.state import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot.db import Database
from bot.keyboards import (
    confirm_keyboard,
    confirm_reply_keyboard,
    devices_keyboard,
    houses_keyboard,
    remove_reply_keyboard,
)


class ReadingStates(StatesGroup):
    choosing_house = State()
    choosing_device = State()
    input_supply = State()
    input_return_value = State()
    input_flow = State()
    input_operating_time = State()
    input_energy = State()
    confirm = State()


FIELD_ORDER: list[tuple[str, str]] = [
    ("supply", "Введите подачу:"),
    ("return_value", "Введите обратку:"),
    ("flow", "Введите расход:"),
    ("operating_time", "Введите время работы:"),
    ("energy", "Введите энергию:"),
]

FIELD_TO_STATE: dict[str, State] = {
    "supply": ReadingStates.input_supply,
    "return_value": ReadingStates.input_return_value,
    "flow": ReadingStates.input_flow,
    "operating_time": ReadingStates.input_operating_time,
    "energy": ReadingStates.input_energy,
}


def _parse_number(raw_value: str) -> float:
    normalized = raw_value.strip().replace(",", ".")
    if not normalized:
        raise ValueError("empty value")
    return float(normalized)


def _build_summary(data: dict[str, Any]) -> str:
    return (
        "Проверьте данные перед сохранением:\n\n"
        f"Дом: {data['house_name']}\n"
        f"Прибор: {data['device_name']}\n"
        f"Подача: {data['supply']}\n"
        f"Обратка: {data['return_value']}\n"
        f"Расход: {data['flow']}\n"
        f"Время работы: {data['operating_time']}\n"
        f"Энергия: {data['energy']}"
    )


async def _ask_next_field(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    for key, prompt in FIELD_ORDER:
        if key not in data:
            await state.set_state(FIELD_TO_STATE[key])
            await message.answer(prompt)
            return

    await state.set_state(ReadingStates.confirm)
    await message.answer(_build_summary(data), reply_markup=confirm_keyboard())
    await message.answer(
        "Нажмите кнопку ниже или отправьте текстом: Сохранить / Отменить",
        reply_markup=confirm_reply_keyboard(),
    )


def create_router(db: Database) -> Router:
    router = Router()

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        houses = await db.get_houses()
        house_items = [{"id": h["id"], "name": h["name"]} for h in houses]
        await state.set_state(ReadingStates.choosing_house)
        await message.answer(
            "Выберите дом:",
            reply_markup=houses_keyboard(house_items),
        )

    @router.callback_query(ReadingStates.choosing_house, F.data.startswith("house:"))
    async def on_house_select(query: CallbackQuery, state: FSMContext) -> None:
        house_id = int(query.data.split(":")[1])
        houses = await db.get_houses()
        house = next((item for item in houses if item["id"] == house_id), None)
        if house is None:
            await query.answer("Дом не найден", show_alert=True)
            return

        await state.update_data(house_id=house_id, house_name=house["name"])
        devices = await db.get_devices()
        device_items = [{"id": d["id"], "name": d["name"]} for d in devices]
        await state.set_state(ReadingStates.choosing_device)
        await query.message.answer(
            f"Вы выбрали: {house['name']}\nТеперь выберите прибор:",
            reply_markup=devices_keyboard(device_items),
        )
        await query.answer()

    @router.callback_query(ReadingStates.choosing_device, F.data.startswith("device:"))
    async def on_device_select(query: CallbackQuery, state: FSMContext) -> None:
        device_id = int(query.data.split(":")[1])
        devices = await db.get_devices()
        device = next((item for item in devices if item["id"] == device_id), None)
        if device is None:
            await query.answer("Прибор не найден", show_alert=True)
            return

        await state.update_data(device_id=device_id, device_name=device["name"])
        await query.answer()
        await _ask_next_field(query.message, state)

    @router.message(
        StateFilter(
            ReadingStates.input_supply,
            ReadingStates.input_return_value,
            ReadingStates.input_flow,
            ReadingStates.input_operating_time,
            ReadingStates.input_energy,
        )
    )
    async def on_metric_input(message: Message, state: FSMContext) -> None:
        current_state = await state.get_state()
        state_to_key: dict[str, str] = {
            ReadingStates.input_supply.state: "supply",
            ReadingStates.input_return_value.state: "return_value",
            ReadingStates.input_flow.state: "flow",
            ReadingStates.input_operating_time.state: "operating_time",
            ReadingStates.input_energy.state: "energy",
        }
        key = state_to_key[current_state]

        try:
            value = _parse_number(message.text or "")
        except ValueError:
            await message.answer("Нужно ввести число. Пример: 12.5")
            return

        await state.update_data(**{key: value})
        await _ask_next_field(message, state)

    @router.callback_query(ReadingStates.confirm, F.data == "reading:cancel")
    async def on_cancel(query: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await query.answer("Ввод отменен")
        await query.message.answer(
            "Чтобы начать заново, нажмите /start",
            reply_markup=remove_reply_keyboard(),
        )

    @router.callback_query(ReadingStates.confirm, F.data == "reading:confirm")
    async def on_confirm(query: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        try:
            await db.create_reading(
                {
                    "telegram_user_id": query.from_user.id,
                    "house_id": data["house_id"],
                    "device_id": data["device_id"],
                    "supply": data["supply"],
                    "return_value": data["return_value"],
                    "flow": data["flow"],
                    "operating_time": data["operating_time"],
                    "energy": data["energy"],
                }
            )
        except RuntimeError:
            await query.answer("БД недоступна", show_alert=True)
            await query.message.answer(
                "База данных недоступна. Проверьте DATABASE_URL и перезапустите бота."
            )
            return

        await state.clear()
        await query.answer("Сохранено")
        await query.message.answer(
            "Показания сохранены. Для нового ввода нажмите /start",
            reply_markup=remove_reply_keyboard(),
        )

    @router.message(ReadingStates.confirm, F.text.casefold() == "отменить")
    async def on_cancel_text(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Ввод отменен. Чтобы начать заново, нажмите /start",
            reply_markup=remove_reply_keyboard(),
        )

    @router.message(ReadingStates.confirm, F.text.casefold() == "сохранить")
    async def on_confirm_text(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        try:
            await db.create_reading(
                {
                    "telegram_user_id": message.from_user.id,
                    "house_id": data["house_id"],
                    "device_id": data["device_id"],
                    "supply": data["supply"],
                    "return_value": data["return_value"],
                    "flow": data["flow"],
                    "operating_time": data["operating_time"],
                    "energy": data["energy"],
                }
            )
        except RuntimeError:
            await message.answer(
                "База данных недоступна. Проверьте DATABASE_URL и перезапустите бота."
            )
            return

        await state.clear()
        await message.answer(
            "Показания сохранены. Для нового ввода нажмите /start",
            reply_markup=remove_reply_keyboard(),
        )

    @router.message(ReadingStates.confirm)
    async def on_confirm_help(message: Message) -> None:
        await message.answer("Отправьте 'Сохранить' или 'Отменить'.")

    return router
