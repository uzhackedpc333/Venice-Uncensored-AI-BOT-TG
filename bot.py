import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from openai import AsyncOpenAI

# Configure logging
logging.basicConfig(level=logging.INFO)

# Get environment variables
BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not BOT_TOKEN:
    logging.warning("BOT_TOKEN is not set! Railwayda Variables qismiga qo'shing.")
if not OPENROUTER_API_KEY:
    logging.warning("OPENROUTER_API_KEY is not set! Railwayda Variables qismiga qo'shing.")

# Initialize OpenRouter client
client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY or "dummy",
)

MODEL_ID = "cognitivecomputations/dolphin-mistral-24b-venice-edition:free"

dp = Dispatcher()

# Foydalanuvchilarning suhbat tarixini saqlash uchun xotira
user_histories = {}
MAX_HISTORY = 10  # Oxirgi 10 ta xabarni eslab qoladi

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer("Assalomu alaykum! Men *Venice Uncensored AI* yordamida ishlovchi botman.\n\nMenga istalgan savolingizni yozishingiz mumkin.\nSuhbat tarixini tozalash uchun /clear buyrug'idan foydalaning.", parse_mode="Markdown")

@dp.message(Command("clear"))
async def cmd_clear(message: Message):
    user_id = message.from_user.id
    if user_id in user_histories:
        del user_histories[user_id]
    await message.answer("Suhbat tarixi tozalandi! Yangidan suhbatlashamiz.")

@dp.message()
async def handle_message(message: Message):
    if not OPENROUTER_API_KEY:
        await message.answer("Kechirasiz, OpenRouter API kaliti o'rnatilmagan (Railway Variables).")
        return

    # "Typing" holatini ko'rsatish
    try:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    except Exception:
        pass
    
    try:
        user_id = message.from_user.id
        
        # Foydalanuvchi tarixini yaratish (agar yo'q bo'lsa)
        if user_id not in user_histories:
            user_histories[user_id] = [
                {"role": "system", "content": "Sen foydali, aqlli va qulay yordamchisan. Savollarga o'zbek tilida aniq va to'g'ri javob berasan."}
            ]
            
        # Foydalanuvchi xabarini tarixga qo'shish
        user_histories[user_id].append({"role": "user", "content": message.text})
        
        # Tarix juda uzayib ketmasligi uchun (birinchi system promptni saqlab) kesamiz
        if len(user_histories[user_id]) > MAX_HISTORY:
            user_histories[user_id] = [user_histories[user_id][0]] + user_histories[user_id][-(MAX_HISTORY-1):]

        # API orqali javob olish (butun tarixni yuborib)
        response = await client.chat.completions.create(
            model=MODEL_ID,
            messages=user_histories[user_id],
        )
        
        reply_text = response.choices[0].message.content
        
        # Botning javobini ham tarixga qo'shamiz
        user_histories[user_id].append({"role": "assistant", "content": reply_text})
        
        await message.answer(reply_text)
    except Exception as e:
        logging.error(f"Error calling OpenRouter API: {e}")
        await message.answer("Kechirasiz, AI ga ulanishda xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring.")

async def main():
    if not BOT_TOKEN:
        logging.error("BOT_TOKEN topilmadi. Bot ishga tushmaydi.")
        return
    
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
