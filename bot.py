import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "8291719609:AAEM-TgOCtLIgu60BU_zLSZZUo-ywSYUb4M"

# دیتابیس
conn = sqlite3.connect("zekr.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS azkar (
    user_id INTEGER,
    zekr TEXT,
    count INTEGER
)
""")
conn.commit()

def get_azkar(user_id):
    cursor.execute("SELECT zekr, count FROM azkar WHERE user_id=?", (user_id,))
    return cursor.fetchall()

def add_zekr(user_id, zekr):
    cursor.execute("INSERT INTO azkar VALUES (?, ?, ?)", (user_id, zekr, 0))
    conn.commit()

def update_count(user_id, zekr, val):
    cursor.execute("UPDATE azkar SET count = MAX(count + ?, 0) WHERE user_id=? AND zekr=?", (val, user_id, zekr))
    conn.commit()

def reset_zekr(user_id, zekr):
    cursor.execute("UPDATE azkar SET count = 0 WHERE user_id=? AND zekr=?", (user_id, zekr))
    conn.commit()

def delete_zekr(user_id, zekr):
    cursor.execute("DELETE FROM azkar WHERE user_id=? AND zekr=?", (user_id, zekr))
    conn.commit()

def total_count(user_id):
    cursor.execute("SELECT SUM(count) FROM azkar WHERE user_id=?", (user_id,))
    result = cursor.fetchone()[0]
    return result if result else 0

# 🎨 منوی اصلی
def main_menu(user_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📿 اذکار من", callback_data="my_azkar")],
        [InlineKeyboardButton("➕ افزودن ذکر", callback_data="add")],
        [InlineKeyboardButton("📊 آمار من", callback_data="stats")]
    ])

# 🎨 نمایش اذکار
def azkar_menu(user_id):
    azkar = get_azkar(user_id)
    buttons = []

    for z, c in azkar:
        buttons.append([
            InlineKeyboardButton(f"📿 {z} | {c}", callback_data=f"view|{z}")
        ])

    buttons.append([InlineKeyboardButton("🔙 بازگشت", callback_data="back")])
    return InlineKeyboardMarkup(buttons)

# 🎨 کنترل ذکر
def zekr_control(z, c):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"📿 {z}", callback_data="none")],
        [InlineKeyboardButton(f"🔢 تعداد: {c}", callback_data="none")],
        [
            InlineKeyboardButton("➕", callback_data=f"inc|{z}"),
            InlineKeyboardButton("➖", callback_data=f"dec|{z}")
        ],
        [
            InlineKeyboardButton("🔄 ریست", callback_data=f"reset|{z}"),
            InlineKeyboardButton("❌ حذف", callback_data=f"del|{z}")
        ],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="my_azkar")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
"""🌙 خوش آمدید به ربات ذکر شمار حرفه‌ای

✨ یک تجربه زیبا و ساده برای ذکر گفتن

👇 از منو انتخاب کنید:""",
        reply_markup=main_menu(update.effective_user.id)
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data.split("|")

    if data[0] == "my_azkar":
        await query.edit_message_text("📿 لیست اذکار شما:", reply_markup=azkar_menu(user_id))

    elif data[0] == "view":
        azkar = dict(get_azkar(user_id))
        z = data[1]
        c = azkar.get(z, 0)
        await query.edit_message_text("مدیریت ذکر:", reply_markup=zekr_control(z, c))

    elif data[0] == "inc":
        update_count(user_id, data[1], 1)

    elif data[0] == "dec":
        update_count(user_id, data[1], -1)

    elif data[0] == "reset":
        reset_zekr(user_id, data[1])

    elif data[0] == "del":
        delete_zekr(user_id, data[1])
        await query.edit_message_text("❌ حذف شد", reply_markup=main_menu(user_id))
        return

    elif data[0] == "add":
        await query.message.reply_text("✍️ نام ذکر را بفرست:")
        context.user_data["adding"] = True
        return

    elif data[0] == "stats":
        total = total_count(user_id)
        await query.edit_message_text(f"📊 مجموع اذکار شما: {total}", reply_markup=main_menu(user_id))
        return

    elif data[0] == "back":
        await query.edit_message_text("🏠 منوی اصلی", reply_markup=main_menu(user_id))
        return

    await query.answer()

    # آپدیت صفحه
    if data[0] in ["inc", "dec", "reset"]:
        azkar = dict(get_azkar(user_id))
        z = data[1]
        c = azkar.get(z, 0)
        await query.edit_message_reply_markup(reply_markup=zekr_control(z, c))

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("adding"):
        add_zekr(update.effective_user.id, update.message.text)
        context.user_data["adding"] = False
        await update.message.reply_text("✅ ذکر اضافه شد", reply_markup=main_menu(update.effective_user.id))

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

app.run_polling()
