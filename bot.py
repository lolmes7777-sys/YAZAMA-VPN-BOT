import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
BASE_URL = os.environ["RENDER_EXTERNAL_URL"]
PORT = int(os.environ.get("PORT", 10000))

db = sqlite3.connect("configs.db", check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS configs (
    code TEXT PRIMARY KEY,
    config TEXT NOT NULL
)
""")
db.commit()

def is_admin(uid):
    return uid == ADMIN_ID

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🔑 បញ្ចូល Code", callback_data="redeem")],
        [InlineKeyboardButton("📞 ទាក់ទង Admin", callback_data="contact")]
    ]

    if is_admin(update.effective_user.id):
        keyboard.insert(0, [
            InlineKeyboardButton("👑 Admin Panel", callback_data="admin")
        ])

    await update.message.reply_text(
        "👑 សូមស្វាគមន៍មកកាន់ DOM OBITO VPN\n\n"
        "🔐 សូមបញ្ចូល Code ដើម្បីទទួលបាន Config V2Ray។",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id

    if q.data == "admin":
        if not is_admin(uid):
            return

        keyboard = [
            [InlineKeyboardButton("➕ បន្ថែម Config", callback_data="add")],
            [InlineKeyboardButton("🗑️ លុប Config", callback_data="delete")],
            [InlineKeyboardButton("📋 បញ្ជី Config", callback_data="list")]
        ]

        await q.message.reply_text(
            "👑 DOM OBITO ADMIN PANEL",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif q.data == "add":
        if not is_admin(uid):
            return
        context.user_data["mode"] = "add_code"
        await q.message.reply_text("🔑 សូមបញ្ចូល Code ថ្មី៖")

    elif q.data == "delete":
        if not is_admin(uid):
            return
        context.user_data["mode"] = "delete"
        await q.message.reply_text("🗑️ បញ្ចូល Code ដែលចង់លុប៖")

    elif q.data == "list":
        if not is_admin(uid):
            return

        rows = db.execute("SELECT code FROM configs").fetchall()
        result = "\n".join(x[0] for x in rows) or "មិនទាន់មាន Config ទេ"

        await q.message.reply_text("📋 បញ្ជី Config:\n\n" + result)

    elif q.data == "redeem":
        context.user_data["mode"] = "redeem"
        await q.message.reply_text("🔑 សូមបញ្ចូល Code របស់អ្នក៖")

    elif q.data == "contact":
        await q.message.reply_text("📞 សូមទាក់ទង Admin របស់ DOM OBITO VPN។")

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    mode = context.user_data.get("mode")

    if mode == "add_code":
        if not is_admin(uid):
            return
        context.user_data["new_code"] = text
        context.user_data["mode"] = "add_config"
        await update.message.reply_text(
            "📥 សូមផ្ញើ V2Ray Config របស់អ្នក៖"
        )

    elif mode == "add_config":
        if not is_admin(uid):
            return

        code = context.user_data.get("new_code")
        try:
            db.execute(
                "INSERT INTO configs VALUES (?, ?)",
                (code, text)
            )
            db.commit()
            await update.message.reply_text(
                f"✅ បន្ថែម Config ជោគជ័យ!\n🔑 Code: {code}"
            )
        except sqlite3.IntegrityError:
            await update.message.reply_text("❌ Code នេះមានរួចហើយ!")
        context.user_data.clear()

    elif mode == "delete":
        if not is_admin(uid):
            return

        cur = db.execute("DELETE FROM configs WHERE code=?", (text,))
        db.commit()
        await update.message.reply_text(
            "✅ លុបរួចរាល់!" if cur.rowcount else "❌ រកមិនឃើញ Code!"
        )
        context.user_data.clear()

    elif mode == "redeem":
        row = db.execute(
            "SELECT config FROM configs WHERE code=?", (text,)
        ).fetchone()

        if row:
            await update.message.reply_text(
                "✅ រកឃើញ Config!\n\n"
                "👑 DOM OBITO VPN\n\n"
                + row[0]
            )
        else:
            await update.message.reply_text("❌ Code មិនត្រឹមត្រូវទេ!")

        context.user_data.clear()

async def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, message
    ))

    await app.initialize()
    await app.start()

    await app.updater.start_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path="telegram",
        webhook_url=f"{BASE_URL}/telegram"
    )

    import asyncio
    await asyncio.Event().wait()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())