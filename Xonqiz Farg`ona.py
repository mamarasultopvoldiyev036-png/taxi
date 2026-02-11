import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
)

# --- SOZLAMALAR ---
BOT_TOKEN = "8245407867:AAGq-ZySrHGCZZYdME0UxuY_BafR1j4VEUY"
GROUP_ID = -1003736880885 # GURUH ID SINI KIRITING

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Bazalar
user_phones = {}   
user_data = {}     
last_bot_msg = {}  

# --- TUGMACHAR ---
def get_region_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Xonqiz"), KeyboardButton(text="Farg`ona")],
            [KeyboardButton(text="Qo'rg'ontepa")]
        ], resize_keyboard=True
    )

new_order_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="➕ Yangi buyurtma")]],
    resize_keyboard=True
)

# --- YORDAMCHI FUNKSIYA ---
async def delete_old_bot_msg(chat_id):
    if chat_id in last_bot_msg:
        try:
            await bot.delete_message(chat_id, last_bot_msg[chat_id])
        except:
            pass

# --- HANDLERLAR ---

@dp.message(CommandStart())
@dp.message(F.text == "➕ Yangi buyurtma")
async def cmd_start(message: types.Message):
    u_id = message.from_user.id
    await delete_old_bot_msg(u_id)
    
    if u_id in user_phones:
        m = await message.answer(
            f"<b>Salom {message.from_user.first_name}!</b>\nQayerda turibsiz? Hududni tanlang:", 
            reply_markup=get_region_kb(),
            parse_mode="HTML"
        )
        last_bot_msg[u_id] = m.message_id
    else:
        phone_kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)]],
            resize_keyboard=True
        )
        m = await message.answer("<b>Assalomu alaykum!</b>\nTaxi chaqirish uchun telefon raqamingizni yuboring:", reply_markup=phone_kb, parse_mode="HTML")
        last_bot_msg[u_id] = m.message_id

@dp.message(F.contact)
async def get_contact(message: types.Message):
    u_id = message.from_user.id
    user_phones[u_id] = message.contact.phone_number
    await delete_old_bot_msg(u_id)
    m = await message.answer("Rahmat! Endi hududni tanlang:", reply_markup=get_region_kb())
    last_bot_msg[u_id] = m.message_id

@dp.message(F.text.in_(["Xonqiz", "Farg`ona", "Qo'rg'ontepa"]))
async def get_region(message: types.Message):
    u_id = message.from_user.id
    user_data[u_id] = message.text
    await delete_old_bot_msg(u_id)
    loc_kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)]],
        resize_keyboard=True
    )
    m = await message.answer(f"📍 <b>{message.text}</b> hududida turgan joyingizni yuboring:", reply_markup=loc_kb, parse_mode="HTML")
    last_bot_msg[u_id] = m.message_id

@dp.message(F.location)
async def get_location(message: types.Message):
    u_id = message.from_user.id
    if u_id in user_data:
        region = user_data[u_id]
        phone = user_phones.get(u_id, "Noma'lum")
        lat, lon = message.location.latitude, message.location.longitude
        
        await delete_old_bot_msg(u_id)
        
        driver_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"accept_{u_id}_{lat}_{lon}")]
        ])
        
        # HTML formatida xabar (Xavfsiz usul)
        order_text = (
            f"🚖 <b>YANGI BUYURTMA!</b>\n"
            f"----------------------------\n"
            f"📍 <b>Hudud:</b> {region}\n"
            f"👤 <b>Mijoz:</b> {message.from_user.full_name}\n"
            f"📞 <b>Tel:</b> {phone}\n"
            f"----------------------------"
        )
        
        try:
            await bot.send_message(GROUP_ID, order_text, reply_markup=driver_kb, parse_mode="HTML")
            m = await message.answer("✅ Buyurtmangiz yuborildi. Haydovchilarni kuting...", reply_markup=ReplyKeyboardRemove())
            last_bot_msg[u_id] = m.message_id
        except Exception as e:
            logging.error(f"Xato yuz berdi: {e}")
            await message.answer("❌ Guruhga yuborishda xatolik! Bot guruhda adminligini tekshiring.")

@dp.callback_query(F.data.startswith("accept_"))
async def accept_order(callback: types.CallbackQuery):
    data = callback.data.split("_")
    p_id, lat, lon = int(data[1]), float(data[2]), float(data[3])
    
    try: await callback.message.delete()
    except: pass
    
    finish_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏁 Safar yakunlandi", callback_data=f"finish_{p_id}")]
    ])
    
    # Haydovchiga lichka yuborish
    await bot.send_message(
        callback.from_user.id, 
        f"✅ <b>Buyurtma qabul qilindi!</b>\n\n{callback.message.text}", 
        reply_markup=finish_kb, 
        parse_mode="HTML"
    )
    await bot.send_location(callback.from_user.id, lat, lon)
    
    # Mijozga bildirish
    await delete_old_bot_msg(p_id)
    m = await bot.send_message(p_id, f"✅ Haydovchi <b>{callback.from_user.full_name}</b> buyurtmani qabul qildi.", parse_mode="HTML")
    last_bot_msg[p_id] = m.message_id
    await callback.answer("Qabul qilindi!")

@dp.callback_query(F.data.startswith("finish_"))
async def finish_order(callback: types.CallbackQuery):
    p_id = int(callback.data.split("_")[1])
    try: await callback.message.delete()
    except: pass

    await delete_old_bot_msg(p_id)
    await bot.send_message(
        p_id, 
        "😊 <b>Safaringiz uchun rahmat!</b>\nYana taksi kerak bo'lsa bosing:", 
        reply_markup=new_order_kb,
        parse_mode="HTML"
    )
    
    if p_id in user_data: del user_data[p_id]
    await callback.answer("Safar yakunlandi!")

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
