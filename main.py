
import asyncio
import os
import json
from datetime import date

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Не найден токен в файле .env")

bot = Bot(token=TOKEN)
dp = Dispatcher()

with open("data.json", "r", encoding="utf-8") as file:
    data = json.load(file)


def save_data():
    with open("data.json", "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def direction_keyboard():
    builder = InlineKeyboardBuilder()

    for direction in data["groups"]:
        builder.button(
            text=direction,
            callback_data=f"direction:{direction}"
        )

    builder.adjust(2)
    return builder.as_markup()


def group_keyboard(direction):
    builder = InlineKeyboardBuilder()

    for group in data["groups"][direction]:
        builder.button(
            text=group,
            callback_data=f"group:{direction}:{group}"
        )

    builder.adjust(2)
    return builder.as_markup()


def main_keyboard():
    builder = InlineKeyboardBuilder()

    builder.button(
        text="Расписание на сегодня",
        callback_data="today"
    )

    builder.button(
        text="Сменить группу",
        callback_data="change_group"
    )

    builder.adjust(1)
    return builder.as_markup()


@dp.message(CommandStart())
async def start(message: Message):
    user_id = str(message.from_user.id)

    if user_id in data["users"]:
        user = data["users"][user_id]

        await message.answer(
            f"Твоя группа: {user['direction']} {user['group']}",
            reply_markup=main_keyboard()
        )
    else:
        await message.answer(
            "Привет! Выбери своё направление:",
            reply_markup=direction_keyboard()
        )


@dp.callback_query(F.data.startswith("direction:"))
async def choose_direction(callback: CallbackQuery):
    direction = callback.data.split(":")[1]

    await callback.message.edit_text(
        f"Направление: {direction}\n\nВыбери свою группу:",
        reply_markup=group_keyboard(direction)
    )

    await callback.answer()


@dp.callback_query(F.data.startswith("group:"))
async def choose_group(callback: CallbackQuery):
    parts = callback.data.split(":")
    direction = parts[1]
    group = parts[2]

    user_id = str(callback.from_user.id)

    data["users"][user_id] = {
        "direction": direction,
        "group": group
    }

    save_data()

    await callback.message.edit_text(
        f"Ты выбрал группу {direction} {group}.\n\n"
        "Что будем смотреть?",
        reply_markup=main_keyboard()
    )

    await callback.answer()


@dp.message(Command("change"))
async def change_group(message: Message):
    await message.answer(
        "Выбери своё направление:",
        reply_markup=direction_keyboard()
    )


@dp.callback_query(F.data == "change_group")
async def change_group_button(callback: CallbackQuery):
    await callback.message.edit_text(
        "Выбери своё направление:",
        reply_markup=direction_keyboard()
    )

    await callback.answer()


@dp.callback_query(F.data == "today")
async def show_today(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    user = data["users"].get(user_id)

    if not user:
        await callback.answer("Сначала выбери группу")
        return

    direction = user["direction"]
    group = user["group"]

    weekday = str(date.today().isoweekday())

    lessons = data["schedule"].get(
        f"{direction}|{group}", {}
    ).get(weekday, [])

    if not lessons:
        text = "На сегодня расписание пока не добавлено."
    else:
        text = "Расписание на сегодня\n"
        text += f"{direction} {group}\n\n"

        times = {
            1: "08:00–09:20",
            2: "09:30–10:50",
            3: "11:30–12:50",
            4: "13:00–14:20"
        }

        for lesson in lessons:
            number = lesson["number"]
            subject = lesson["subject"]
            teacher = lesson.get("teacher") or "Не указан"
            room = lesson.get("room") or "Не указан"

            text += (
                f"{number}. {subject}\n"
                f"Время: {times[number]}\n"
                f"Преподаватель: {teacher}\n"
                f"Кабинет: {room}\n\n"
            )

    await callback.message.edit_text(
        text,
        reply_markup=main_keyboard()
    )

    await callback.answer()


async def main():
    print("Бот запущен")
    await dp.start_polling(bot)


asyncio.run(main())
