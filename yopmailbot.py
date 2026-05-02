import asyncio
import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# ================= CONFIG =================
TOKEN = "8646777104:AAFd97tJE0e_zjpJ4ezdQj_vwhr6JPyeHqA"     # From @BotFather
YOUR_DOMAIN = "weyn.store"        # ← CHANGE TO YOUR DOMAIN
# =========================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"**Your Yopmail Custom Domain Bot**\n\n"
        f"Domain: `{weyn.store}`\n\n"
        "Commands:\n"
        "`/email username` → Create email\n"
        "`/inbox` → Check inbox (manual)"
    )

async def create_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: `/email username`")
        return

    username = context.args[0].lower()
    email = f"{username}@{YOUR_DOMAIN}"

    await update.message.reply_text(
        f"📧 **Email Created!**\n\n"
        f"`{email}`\n\n"
        f"Just send email to this address.\n"
        f"Check inbox here: https://yopmail.com/?{username}"
    )

async def check_inbox(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔄 Opening Yopmail...\n\nGo to https://yopmail.com and type your username.")

# Run the bot
if __name__ == '__main__':
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("email", create_email))
    app.add_handler(CommandHandler("inbox", check_inbox))

    print("✅ Bot is running... Press Ctrl+C to stop")
    app.run_polling()