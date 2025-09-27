import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from apscheduler.schedulers.asyncio import AsyncIOScheduler

API_TOKEN = ""  # встав свій токен з BotFather

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Збереження плану {день: завдання}
weekly_plan = {}
user_chat_id = None  # збережемо id користувача


# --- КНОПКИ ---
def main_menu():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👈 Вчора", callback_data="yesterday"),
                InlineKeyboardButton(text="✅ Сьогодні", callback_data="today"),
                InlineKeyboardButton(text="👉 Завтра", callback_data="tomorrow")
            ],
            [InlineKeyboardButton(text="📅 План на тиждень", callback_data="view_plan")]
        ]
    )
    return keyboard


# --- ФУНКЦІЇ ---
def get_task_for_day(day_num: int) -> str:
    """Отримати завдання для конкретного дня"""
    if day_num in weekly_plan:
        return f"📌 Завдання на день {day_num}:\n\n{weekly_plan[day_num]}"
    return f"❌ На день {day_num} завдання не знайдено!"


# --- КОМАНДИ ---
@dp.message(CommandStart())
async def start_cmd(message: Message):
    global user_chat_id
    user_chat_id = message.chat.id
    await bot.send_photo(
        chat_id=user_chat_id,
        photo="https://i.pinimg.com/736x/51/36/79/5136791fffe59b4aebadb39d547c1e2e.jpg",
        caption=(
            "Привіт 👋\n\n"
            "Я твій бот-помічник 📅\n"
            "Надішли мені план у форматі:\n\n"
            "День 1: ...\nТвої завдання...\n\n"
            "День 2: ...\nТвої завдання...\n\n"
            "✅ Я буду щоранку о 7:00 скидати твоє завдання\n"
            "і можеш переглядати його вручну кнопками нижче."
        ),
        reply_markup=main_menu()
    )


# --- ЗБЕРЕЖЕННЯ ПЛАНУ ---
@dp.message()
async def save_plan(message: Message):
    text = message.text
    lines = text.splitlines()
    global weekly_plan
    weekly_plan = {}

    current_day = None
    buffer = []

    for line in lines:
        line = line.strip()
        if line.lower().startswith("день"):
            # якщо вже був день – зберігаємо його
            if current_day is not None:
                weekly_plan[current_day] = "\n".join(buffer).strip()
                buffer = []
            try:
                current_day = int(line.split()[1].replace(":", ""))
            except:
                current_day = None
        else:
            if current_day is not None:
                buffer.append(line)

    # зберегти останній день
    if current_day is not None:
        weekly_plan[current_day] = "\n".join(buffer).strip()

    await message.answer("✅ План збережено!", reply_markup=main_menu())


# --- КНОПКИ ---
@dp.callback_query()
async def handle_callback(call: types.CallbackQuery):
    today = datetime.now().isoweekday()  # 1 = Пн, ..., 7 = Нд
    if call.data == "view_plan":
        if weekly_plan:
            plan_text = "📅 Твій план на тиждень:\n\n"
            for day in range(1, 8):
                if day in weekly_plan:
                    plan_text += f"День {day}:\n{weekly_plan[day]}\n\n"
                else:
                    plan_text += f"День {day}: ❌ немає завдання\n\n"
        else:
            plan_text = "❌ План ще не додано!"
        await call.message.answer(plan_text.strip(), reply_markup=main_menu())

    elif call.data == "today":
        await call.message.answer(get_task_for_day(today), reply_markup=main_menu())

    elif call.data == "yesterday":
        day = today - 1 if today > 1 else 7
        await call.message.answer(get_task_for_day(day), reply_markup=main_menu())

    elif call.data == "tomorrow":
        day = today + 1 if today < 7 else 1
        await call.message.answer(get_task_for_day(day), reply_markup=main_menu())

    await call.answer()


# --- АВТОМАТИЧНЕ НАГАДУВАННЯ ---
async def send_daily_task():
    if not weekly_plan or not user_chat_id:
        return
    today = datetime.now().isoweekday()
    if today in weekly_plan:
        await bot.send_message(
            user_chat_id,
            f"🌅 Доброго ранку!\nСьогодні твоє завдання:\n\n{weekly_plan[today]}"
        )


# --- ЗАПУСК ---
async def main():
    scheduler = AsyncIOScheduler(timezone="Europe/Kyiv")
    scheduler.add_job(send_daily_task, "cron", hour=7, minute=0)  # нагадування о 7:00
    scheduler.start()

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
