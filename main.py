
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
    raise ValueError("Нет токена .env")

bot = Bot(token=TOKEN)
dp = Dispatcher()

with open("data.json", "r", encoding="utf-8") as file:
    data = json.load(file)

admin_states = {}

days = {
    "1": "Понедельник",
    "2": "Вторник",
    "3": "Среда",
    "4": "Четверг",
    "5": "Пятница"
}

times = {
    1: "08:00–09:20",
    2: "09:30–10:50",
    3: "11:30–12:50",
    4: "13:00–14:20"
}


def save_data():
    with open("data.json", "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def is_admin(user_id):
    return str(user_id) in [str(admin) for admin in data.get("admins", [])]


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


def main_keyboard(user_id):
    builder = InlineKeyboardBuilder()

    builder.button(
        text="Расписание на сегодня",
        callback_data="today"
    )

    builder.button(
        text="Расписание на неделю",
        callback_data="week"
    )

    builder.button(
        text="Сменить группу",
        callback_data="change_group"
    )

    if is_admin(user_id):
        builder.button(
            text="Администрирование",
            callback_data="admin_menu"
        )

    builder.adjust(1)
    return builder.as_markup()


def admin_keyboard():
    builder = InlineKeyboardBuilder()

    builder.button(
        text="Добавить занятие",
        callback_data="admin_add"
    )

    builder.button(
        text="Удалить занятие",
        callback_data="admin_delete"
    )

    builder.button(
        text="Назад",
        callback_data="admin_back"
    )

    builder.adjust(1)
    return builder.as_markup()


def admin_group_keyboard(action):
    builder = InlineKeyboardBuilder()

    for direction, groups in data["groups"].items():
        for group in groups:
            builder.button(
                text=f"{direction} {group}",
                callback_data=f"admin_group:{action}:{direction}:{group}"
            )

    builder.button(
        text="Назад",
        callback_data="admin_menu"
    )

    builder.adjust(1)
    return builder.as_markup()


def admin_day_keyboard(action):
    builder = InlineKeyboardBuilder()

    for number, day in days.items():
        builder.button(
            text=day,
            callback_data=f"admin_day:{action}:{number}"
        )

    builder.button(
        text="Назад",
        callback_data="admin_menu"
    )

    builder.adjust(1)
    return builder.as_markup()


def admin_number_keyboard():
    builder = InlineKeyboardBuilder()

    for number in range(1, 5):
        builder.button(
            text=f"{number} пара",
            callback_data=f"admin_number:{number}"
        )

    builder.button(
        text="Назад",
        callback_data="admin_menu"
    )

    builder.adjust(2)
    return builder.as_markup()


async def show_schedule(callback, weekday):
    user_id = str(callback.from_user.id)
    user = data["users"].get(user_id)

    if not user:
        await callback.message.edit_text(
            "Сначала выберите группу",
            reply_markup=direction_keyboard()
        )
        return

    direction = user["direction"]
    group = user["group"]

    lessons = data["schedule"].get(
        f"{direction}|{group}", {}
    ).get(str(weekday), [])

    text = f"{days[str(weekday)]}\n{direction} {group}\n\n"

    if not lessons:
        text += "Расписание не заполнено"
    else:
        for lesson in sorted(lessons, key=lambda item: item["number"]):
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
        reply_markup=main_keyboard(callback.from_user.id)
    )


@dp.message(CommandStart())
async def start(message: Message):
    user_id = str(message.from_user.id)

    if user_id in data["users"]:
        user = data["users"][user_id]

        await message.answer(
            f"Ваша группа: {user['direction']} {user['group']}",
            reply_markup=main_keyboard(message.from_user.id)
        )
    else:
        await message.answer(
            "Выберите своё направление:",
            reply_markup=direction_keyboard()
        )


@dp.callback_query(F.data.startswith("direction:"))
async def choose_direction(callback: CallbackQuery):
    direction = callback.data.split(":")[1]

    await callback.message.edit_text(
        f"Направление: {direction}\n\nВыберите свою группу:",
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
        f"Вы выбрали группу {direction} {group}",
        reply_markup=main_keyboard(callback.from_user.id)
    )

    await callback.answer()


@dp.message(Command("change"))
async def change_group(message: Message):
    await message.answer(
        "Выберите своё направление:",
        reply_markup=direction_keyboard()
    )


@dp.callback_query(F.data == "change_group")
async def change_group_button(callback: CallbackQuery):
    await callback.message.edit_text(
        "Выберите своё направление:",
        reply_markup=direction_keyboard()
    )

    await callback.answer()


@dp.callback_query(F.data == "today")
async def show_today(callback: CallbackQuery):
    weekday = date.today().isoweekday()

    if weekday not in range(1, 6):
        await callback.message.edit_text(
            "Сегодня выходной",
            reply_markup=main_keyboard(callback.from_user.id)
        )
        await callback.answer()
        return

    await show_schedule(callback, weekday)
    await callback.answer()


@dp.callback_query(F.data == "week")
async def show_week(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    user = data["users"].get(user_id)

    if not user:
        await callback.answer("Сначала выберите группу")
        return

    direction = user["direction"]
    group = user["group"]

    schedule = data["schedule"].get(
        f"{direction}|{group}", {}
    )

    text = f"Расписание на неделю\n{direction} {group}\n\n"

    for weekday, day in days.items():
        text += f"{day}:\n"
        lessons = schedule.get(weekday, [])

        if not lessons:
            text += "Занятий нет или расписание не заполнено\n\n"
        else:
            for lesson in sorted(lessons, key=lambda item: item["number"]):
                number = lesson["number"]
                text += (
                    f"{number}. {lesson['subject']} "
                    f"({times[number]})\n"
                )

            text += "\n"

    await callback.message.edit_text(
        text,
        reply_markup=main_keyboard(callback.from_user.id)
    )

    await callback.answer()


@dp.callback_query(F.data == "admin_menu")
async def admin_menu(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("У тебя нет доступа", show_alert=True)
        return

    admin_states.pop(str(callback.from_user.id), None)

    await callback.message.edit_text(
        "Панель администратора",
        reply_markup=admin_keyboard()
    )

    await callback.answer()


@dp.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    admin_states.pop(str(callback.from_user.id), None)

    await callback.message.edit_text(
        "Главное меню:",
        reply_markup=main_keyboard(callback.from_user.id)
    )

    await callback.answer()


@dp.callback_query(F.data == "admin_add")
async def admin_add(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    await callback.message.edit_text(
        "Выберите группу для добавления занятия:",
        reply_markup=admin_group_keyboard("add")
    )

    await callback.answer()


@dp.callback_query(F.data == "admin_delete")
async def admin_delete(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    await callback.message.edit_text(
        "Выберите группу:",
        reply_markup=admin_group_keyboard("delete")
    )

    await callback.answer()


@dp.callback_query(F.data.startswith("admin_group:"))
async def admin_choose_group(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    parts = callback.data.split(":")
    action = parts[1]
    direction = parts[2]
    group = parts[3]

    user_id = str(callback.from_user.id)

    admin_states[user_id] = {
        "action": action,
        "key": f"{direction}|{group}"
    }

    await callback.message.edit_text(
        "Выберите день недели:",
        reply_markup=admin_day_keyboard(action)
    )

    await callback.answer()


@dp.callback_query(F.data.startswith("admin_day:"))
async def admin_choose_day(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    parts = callback.data.split(":")
    action = parts[1]
    weekday = parts[2]

    user_id = str(callback.from_user.id)

    if user_id not in admin_states:
        await callback.answer("Начните действие заново")
        return

    admin_states[user_id]["weekday"] = weekday

    if action == "add":
        await callback.message.edit_text(
            "Выберите номер пары:",
            reply_markup=admin_number_keyboard()
        )
    else:
        state = admin_states[user_id]
        lessons = data["schedule"].get(
            state["key"], {}
        ).get(weekday, [])

        if not lessons:
            await callback.message.edit_text(
                "В этот день занятий нет",
                reply_markup=admin_keyboard()
            )
            admin_states.pop(user_id, None)
        else:
            builder = InlineKeyboardBuilder()

            for index, lesson in enumerate(lessons):
                builder.button(
                    text=f"{lesson['number']}. {lesson['subject']}",
                    callback_data=f"admin_del:{index}"
                )

            builder.button(
                text="Назад",
                callback_data="admin_menu"
            )

            builder.adjust(1)

            await callback.message.edit_text(
                "Выберите занятие для удаления:",
                reply_markup=builder.as_markup()
            )

    await callback.answer()


@dp.callback_query(F.data.startswith("admin_number:"))
async def admin_choose_number(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    user_id = str(callback.from_user.id)

    if user_id not in admin_states:
        await callback.answer("Начните добавление заново")
        return

    number = int(callback.data.split(":")[1])

    state = admin_states[user_id]
    state["number"] = number
    state["step"] = "subject"

    await callback.message.edit_text(
        "Напишите название предмета:"
    )

    await callback.answer()


@dp.callback_query(F.data.startswith("admin_del:"))
async def admin_delete_lesson(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    user_id = str(callback.from_user.id)
    state = admin_states.get(user_id)

    if not state or state.get("action") != "delete":
        await callback.answer("Начните удаление заново")
        return

    index = int(callback.data.split(":")[1])
    key = state["key"]
    weekday = state["weekday"]

    lessons = data["schedule"].get(key, {}).get(weekday, [])

    if index < 0 or index >= len(lessons):
        await callback.answer("Занятие не найдено или уже удалено")
        return

    lessons.pop(index)
    save_data()
    admin_states.pop(user_id, None)

    await callback.message.edit_text(
        "Занятие удалено",
        reply_markup=admin_keyboard()
    )

    await callback.answer()


@dp.message()
async def admin_text_input(message: Message):
    user_id = str(message.from_user.id)

    if not message.text:
        return

    if not is_admin(message.from_user.id):
        return

    state = admin_states.get(user_id)

    if not state:
        return

    step = state.get("step")
    text = message.text.strip()

    if step == "subject":
        state["subject"] = text
        state["step"] = "teacher"

        await message.answer(
            "Напишите имя преподавателя\n"
            "Если не нужно указывать, отправьте дефис: -"
        )

    elif step == "teacher":
        state["teacher"] = "" if text == "-" else text
        state["step"] = "room"

        await message.answer(
            "Напишите номер кабинета\n"
            "Если не нужно указывать, отправьте дефис: -"
        )

    elif step == "room":
        room = "" if text == "-" else text

        lesson = {
            "number": state["number"],
            "subject": state["subject"],
            "teacher": state["teacher"],
            "room": room
        }

        key = state["key"]
        weekday = state["weekday"]

        if key not in data["schedule"]:
            data["schedule"][key] = {}

        if weekday not in data["schedule"][key]:
            data["schedule"][key][weekday] = []

        lessons = data["schedule"][key][weekday]

        if any(item["number"] == lesson["number"] for item in lessons):
            await message.answer(
                "На это время уже добавлено занятие. "
                "Удалите старое занятие перед добавлением нового",
                reply_markup=admin_keyboard()
            )
            admin_states.pop(user_id, None)
            return

        lessons.append(lesson)
        lessons.sort(key=lambda item: item["number"])

        save_data()
        admin_states.pop(user_id, None)

        await message.answer(
            "Занятие добавлено",
            reply_markup=admin_keyboard()
        )


async def main():
    print("Бот запущен")
    await dp.start_polling(bot)


asyncio.run(main())
