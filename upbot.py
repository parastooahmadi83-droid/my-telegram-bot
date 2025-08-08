import asyncio
import string
import random
import sqlite3
import logging
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# اطلاعات API
api_id = 27813964
api_hash = "51da69b8d815a7ae10503cbfbf4c896c"
token = "7989413295:AAHeY1jS8Ugasa2J9mRO3CxYaJoqCdQvCIs"

ADMIN_IDS = [6865170240, 1234567890]

app = Client("uploader", api_id=api_id, api_hash=api_hash, bot_token=token)

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ساخت دیتابیس
def db_setup():
    conn = sqlite3.connect('uploader.db')
    cur = conn.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS files(chat_id INTEGER, msgid INTEGER, fileid TEXT)')
    cur.execute('CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY)')
    conn.commit()
    cur.close()
    conn.close()

# ذخیره فایل
def addfile(fileid, chat_id, msgid):
    conn = sqlite3.connect('uploader.db')
    cur = conn.cursor()
    cur.execute('INSERT INTO files(chat_id, msgid, fileid) VALUES (?, ?, ?)', (chat_id, msgid, fileid))
    conn.commit()
    cur.close()
    conn.close()

# گرفتن فایل
def getfile(fileid):
    conn = sqlite3.connect('uploader.db')
    cur = conn.cursor()
    cur.execute('SELECT chat_id, msgid FROM files WHERE fileid=?', (fileid,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# ذخیره کاربر
def add_user(user_id):
    conn = sqlite3.connect('uploader.db')
    cur = conn.cursor()
    cur.execute('INSERT OR IGNORE INTO users(user_id) VALUES (?)', (user_id,))
    conn.commit()
    cur.close()
    conn.close()

# هندل پیام‌ها
@app.on_message(filters.private)
async def handle_message(_, message):
    chat_id = message.chat.id
    msgid = message.id
    user_id = message.from_user.id

    add_user(user_id)

    if message.text:
        msg = message.text

        if msg.startswith('/start'):
            if user_id in ADMIN_IDS:
                await message.reply(
                    "🎛 خوش اومدی به پنل مدیریت",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("📊 آمار فایل‌ها", callback_data="stats")],
                        [InlineKeyboardButton("🗑 حذف فایل", callback_data="delete_prompt")],
                        [InlineKeyboardButton("🧨 حذف همه فایل‌ها", callback_data="delete_all_prompt")],

                    ])
                )
            else:
                if len(msg.split()) == 2:
                    fileid = msg.split()[1]
                    result = getfile(fileid)
                    if result:
                        user_id2, msg_id = result[0]
                        file_msg = await app.get_messages(user_id2, msg_id)
                        caption = file_msg.caption if file_msg.caption else None

                        if file_msg.document:
                            sent = await app.send_document(chat_id, file_msg.document.file_id, caption=caption)
                        elif file_msg.photo:
                            sent = await app.send_photo(chat_id, file_msg.photo.file_id, caption=caption)
                        elif file_msg.video:
                            sent = await app.send_video(chat_id, file_msg.video.file_id, caption=caption)
                        elif file_msg.audio:
                            sent = await app.send_audio(chat_id, file_msg.audio.file_id, caption=caption)
                        else:
                            sent = await file_msg.forward(chat_id)

                        notify = await message.reply("⏳ این فایل بعد از 120 ثانیه حذف خواهد شد.")
                        await asyncio.sleep(120)
                        try:
                            await sent.delete()
                            await notify.delete()
                        except Exception as e:
                            logger.warning(f"خطا در حذف پیام‌ها: {e}")
                    else:
                        await message.reply("فایلی با این شناسه پیدا نشد.")
                else:
                    await app.send_message(chat_id, "سلام خوش اومدی ❤️", reply_to_message_id=msgid)

        elif msg.startswith('/upload'):
            if user_id not in ADMIN_IDS:
                await app.send_message(chat_id, "شما اجازه ارسال فایل ندارید.", reply_to_message_id=msgid)
                return
            await app.send_message(chat_id, 'برای دریافت لینک، فایل‌تو بفرست 📨', reply_to_message_id=msgid)

        elif msg.startswith('/delete'):
            if user_id not in ADMIN_IDS:
                await message.reply("شما دسترسی ندارید.")
                return
            parts = msg.split()
            if len(parts) != 2:
                await message.reply("فرمت صحیح نیست. استفاده کن از:\n`/delete fileid`")
                return
            fileid = parts[1]
            conn = sqlite3.connect('uploader.db')
            cur = conn.cursor()
            cur.execute("DELETE FROM files WHERE fileid=?", (fileid,))
            conn.commit()
            deleted = cur.rowcount
            cur.close()
            conn.close()
            if deleted:
                await message.reply("✅ فایل با موفقیت حذف شد.")
            else:
                await message.reply("❌ فایل با این شناسه پیدا نشد.")

        elif msg.startswith('/delete_all'):
            if user_id not in ADMIN_IDS:
                await message.reply("شما دسترسی ندارید.")
                return
            conn = sqlite3.connect('uploader.db')
            cur = conn.cursor()
            cur.execute("DELETE FROM files")
            conn.commit()
            cur.close()
            conn.close()
            await message.reply("🧨 همه فایل‌ها با موفقیت حذف شدند.")



    elif user_id in ADMIN_IDS and (message.document or message.photo or message.video or message.audio):
        fileid = ''.join(random.choice(string.ascii_letters) for _ in range(10))
        addfile(fileid, chat_id, msgid)
        await app.send_message(
            chat_id,
            f"فایل ذخیره شد ✅\n\n📎 لینک دریافت:\n`https://t.me/movieuploderbot_bot?start={fileid}`",
            reply_to_message_id=msgid
        )

    else:
        if message.document or message.photo or message.video or message.audio:
            await app.send_message(chat_id, "شما اجازه ارسال فایل ندارید.", reply_to_message_id=msgid)

# هندل دکمه‌های پنل
@app.on_callback_query()
async def handle_callbacks(client, callback_query):
    user_id = callback_query.from_user.id
    if user_id not in ADMIN_IDS:
        await callback_query.answer("دسترسی ندارید.", show_alert=True)
        return

    data = callback_query.data

    if data == "stats":
        conn = sqlite3.connect('uploader.db')
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM files")
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        await callback_query.message.edit_text(f"📦 تعداد فایل‌های ذخیره‌شده: {count}")

    elif data == "delete_prompt":
        await callback_query.message.edit_text("برای حذف فایل خاص از دستور زیر استفاده کن:\n`/delete fileid`")

    elif data == "delete_all_prompt":
        await callback_query.message.edit_text("برای حذف همه فایل‌ها از دستور زیر استفاده کن:\n`/delete_all`")


# اجرای برنامه
db_setup()
app.run()
