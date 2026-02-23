import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import CommandStart, Command
from database import Database
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL")  # URL твоего фронтенда на Vercel

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db = Database()


@dp.message(CommandStart())
async def start(message: Message):
    user = message.from_user
    
    # Регистрируем или получаем пользователя
    await db.get_or_create_user(
        user_id=user.id,
        username=user.username or "",
        first_name=user.first_name or ""
    )
    
    # Проверяем реферала
    args = message.text.split()
    if len(args) > 1:
        ref_id = args[1]
        if ref_id.startswith("ref_"):
            referrer_id = int(ref_id.replace("ref_", ""))
            if referrer_id != user.id:
                bonus = await db.add_referral(referrer_id, user.id)
                if bonus:
                    await bot.send_message(
                        referrer_id,
                        f"🎉 По твоей ссылке зашёл новый игрок!\n💰 +5000 монет на твой счёт!"
                    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🐱 Играть",
            web_app=WebAppInfo(url=WEBAPP_URL)
        )],
        [InlineKeyboardButton(
            text="👥 Реферальная ссылка",
            callback_data="referral"
        )],
        [InlineKeyboardButton(
            text="📊 Мой профиль",
            callback_data="profile"
        )]
    ])

    await message.answer(
        f"😺 Привет, {user.first_name}!\n\n"
        f"Добро пожаловать в <b>Cat Crypto: Tap Empire</b>!\n\n"
        f"🐾 Тапай по кошке и зарабатывай монеты\n"
        f"⚡ Прокачивай навыки и скорость\n"
        f"🏆 Соревнуйся с другими игроками\n\n"
        f"Нажми <b>Играть</b> чтобы начать!",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@dp.callback_query(lambda c: c.data == "referral")
async def referral_link(callback):
    user_id = callback.from_user.id
    link = f"https://t.me/{(await bot.get_me()).username}?start=ref_{user_id}"
    
    await callback.message.answer(
        f"🔗 Твоя реферальная ссылка:\n\n"
        f"<code>{link}</code>\n\n"
        f"💰 За каждого друга получаешь <b>5000 монет</b>!\n"
        f"Поделись ссылкой и зарабатывай!",
        parse_mode="HTML"
    )
    await callback.answer()


@dp.callback_query(lambda c: c.data == "profile")
async def profile(callback):
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    
    if not user:
        await callback.answer("Профиль не найден!", show_alert=True)
        return

    await callback.message.answer(
        f"👤 <b>Профиль</b>\n\n"
        f"🆔 ID: {user_id}\n"
        f"💰 Монеты: <b>{user['coins']:,}</b>\n"
        f"⚡ Уровень: <b>{user['level']}</b>\n"
        f"👆 Сила тапа: <b>{user['tap_power']}</b>\n"
        f"🔋 Макс. энергия: <b>{user['max_energy']}</b>\n"
        f"👥 Рефералов: <b>{user['referrals_count']}</b>\n",
        parse_mode="HTML"
    )
    await callback.answer()


@dp.message(Command("promo"))
async def promo_command(message: Message):
    args = message.text.split()
    if len(args) < 2:
        await message.answer("❌ Укажи промокод: /promo КОД")
        return
    
    code = args[1].strip().upper()
    user_id = message.from_user.id
    
    result = await db.use_promo(user_id, code)
    
    if result["success"]:
        await message.answer(
            f"✅ Промокод активирован!\n"
            f"💰 +{result['reward']:,} монет на твой счёт!"
        )
    else:
        await message.answer(f"❌ {result['message']}")


async def main():
    await db.init()
    logger.info("Bot started!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
