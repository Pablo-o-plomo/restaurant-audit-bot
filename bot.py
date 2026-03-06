import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from config import TOKEN, ADMIN_ID
from questions import questions


bot = Bot(token=TOKEN)
dp = Dispatcher()

user_step = {}
user_answers = {}
finished_users = set()


def keyboard(options):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=o)] for o in options],
        resize_keyboard=True
    )


def calculate_loss(answers):

    revenue_map = {
        "до 5 млн": 5000000,
        "5–10 млн": 10000000,
        "10–20 млн": 20000000,
        "20–40 млн": 40000000,
        "40+ млн": 60000000
    }

    revenue = revenue_map.get(answers[6], 5000000)

    score = 0

    # расхождения
    if answers[0] == "примерно 1–3%":
        score += 1
    if answers[0] == "больше 3%":
        score += 2

    # фудкост
    if answers[1] == "28–32%":
        score += 1
    if answers[1] == "32–38%":
        score += 2
    if answers[1] == "больше 38%":
        score += 3

    # инвентаризация
    if answers[2] == "есть небольшие расхождения":
        score += 1
    if answers[2] == "минусы регулярно":
        score += 2

    # ФОТ
    if answers[3] == "20–25%":
        score += 1
    if answers[3] == "25–30%":
        score += 2
    if answers[3] == "больше 30%":
        score += 3

    # контроль кухни
    if answers[5] == "повара готовят по опыту":
        score += 2
    if answers[5] == "контроль слабый":
        score += 2
    if answers[5] == "контроля нет":
        score += 3

    loss_percent = 0.02 + (score * 0.01)

    yearly_loss = revenue * loss_percent * 12

    return int(yearly_loss)


@dp.message(CommandStart())
async def start(message: types.Message):

    user_id = message.from_user.id

    user_step[user_id] = 0
    user_answers[user_id] = []

    if user_id in finished_users:
        finished_users.remove(user_id)

    await message.answer(
"""Привет, это Павел Кузнецов.

Я занимаюсь аудитом ресторанов и почти в каждом вижу одну и ту же картину:

гости есть — прибыли нет.

Ниже короткая проверка ресторана.
Займет около 3 минут.

По итогам покажу сколько денег ресторан может терять в год."""
    )

    q = questions[0]

    await message.answer(q["q"], reply_markup=keyboard(q["options"]))


@dp.message()
async def handle(message: types.Message):

    user_id = message.from_user.id

    # если диагностика уже завершена — принимаем заявку
    if user_id in finished_users:

        username = message.from_user.username
        name = message.from_user.full_name

        if username:
            profile_link = f"https://t.me/{username}"
        else:
            profile_link = f"tg://user?id={user_id}"

        await bot.send_message(
            ADMIN_ID,
            f"""
Новая заявка после диагностики

Имя: {name}
Профиль: {profile_link}

Сообщение:
{message.text}
"""
        )

        await message.answer(
            "Спасибо. Я получил информацию и подготовлю разбор."
        )

        return

    step = user_step.get(user_id, 0)

    user_answers[user_id].append(message.text)

    step += 1
    user_step[user_id] = step

    if step < len(questions):

        q = questions[step]

        await message.answer(
            q["q"],
            reply_markup=keyboard(q["options"])
        )

    else:

        answers = user_answers[user_id]

        loss = calculate_loss(answers)
        monthly_loss = int(loss / 12)

        username = message.from_user.username
        name = message.from_user.full_name

        if username:
            profile_link = f"https://t.me/{username}"
        else:
            profile_link = f"tg://user?id={user_id}"

        report = f"""
Новый лид диагностики

Имя: {name}
Профиль: {profile_link}

Расхождения: {answers[0]}
Фудкост: {answers[1]}
Инвентаризация: {answers[2]}
ФОТ: {answers[3]}
Прибыль: {answers[4]}
Контроль кухни: {answers[5]}
Выручка: {answers[6]}
"""

        await bot.send_message(ADMIN_ID, report)

        await message.answer(
f"""Спасибо.

Я посмотрел ваши ответы.

По моей практике аудитов ресторанов
с такими показателями бизнес может терять примерно:

≈ {loss/1000000:.1f} млн ₽ в год
или около {monthly_loss/1000000:.1f} млн ₽ в месяц.

Чаще всего деньги теряются в трех местах:

— перерасход фудкоста
— списания и инвентаризация
— перегруженный ФОТ

Если хотите — напишите название ресторана и город.

Я подготовлю короткий разбор."""
        )

        finished_users.add(user_id)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())