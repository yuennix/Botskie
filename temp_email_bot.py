import os
import sys
import json
import random
import string
import sqlite3
import threading
import re
import html2text
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters
)

# ---------- Config ----------

BOT_BRAND = "weyn.store"
MAIL_DOMAIN = os.environ.get("MAIL_DOMAIN", "weyn.store")
WEBHOOK_PORT = 8000
DB_FILE = "emails.db"
DATA_FILE = "user_data.json"

# ---------- Database ----------

def init_db():
    con = sqlite3.connect(DB_FILE)
    con.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient TEXT NOT NULL,
            sender    TEXT,
            subject   TEXT,
            body_text TEXT,
            body_html TEXT,
            date      TEXT,
            msg_id    TEXT UNIQUE
        )
    """)
    con.commit()
    con.close()


def store_email(recipient, sender, subject, body_text, body_html, date, msg_id):
    try:
        con = sqlite3.connect(DB_FILE)
        con.execute(
            "INSERT OR IGNORE INTO emails "
            "(recipient, sender, subject, body_text, body_html, date, msg_id) "
            "VALUES (?,?,?,?,?,?,?)",
            (recipient, sender, subject, body_text, body_html, date, msg_id)
        )
        con.commit()
        con.close()
        return True
    except Exception as e:
        print(f"DB error: {e}")
        return False


def fetch_emails(recipient: str, limit: int = 10) -> list:
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT * FROM emails WHERE recipient=? ORDER BY id DESC LIMIT ?",
        (recipient, limit)
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def fetch_email_by_id(email_id: int) -> dict | None:
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    row = con.execute("SELECT * FROM emails WHERE id=?", (email_id,)).fetchone()
    con.close()
    return dict(row) if row else None

# ---------- Persistence ----------

def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                raw = json.load(f)
                return {int(k): v for k, v in raw.items()}
        except Exception:
            pass
    return {}


def save_data(data: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)


user_data: dict = load_data()

# ---------- Flask Webhook Server ----------

flask_app = Flask(__name__)


@flask_app.route("/webhook/email", methods=["POST"])
def email_webhook():
    """Receive inbound emails from Forward Email."""
    try:
        data = request.get_json(force=True, silent=True) or {}
        if not data:
            data = request.form.to_dict()

        # Forward Email sends: from, to, subject, text, html, messageId, date
        recipient = data.get("to", data.get("recipient", "")).lower().strip()
        sender    = data.get("from", data.get("sender", ""))
        subject   = data.get("subject", "(no subject)")
        body_text = data.get("text", data.get("body-plain", ""))
        body_html = data.get("html", data.get("body-html", ""))
        msg_id    = data.get("messageId", data.get("Message-Id", data.get("id", "")))
        date      = data.get("date", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))

        # Strip angle brackets from recipient if present
        if "<" in recipient:
            recipient = re.search(r"<(.+?)>", recipient).group(1)

        if not recipient:
            return jsonify({"error": "no recipient"}), 400

        store_email(recipient, sender, subject, body_text, body_html, date, msg_id)
        print(f"📨 Email received: {sender} → {recipient} | {subject}")
        return jsonify({"ok": True}), 200

    except Exception as e:
        print(f"Webhook error: {e}")
        return jsonify({"error": str(e)}), 500


@flask_app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "domain": MAIL_DOMAIN}), 200


def run_flask():
    flask_app.run(host="0.0.0.0", port=WEBHOOK_PORT, debug=False, use_reloader=False)

# ---------- Helpers ----------

def random_username(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))


def get_webhook_url() -> str:
    dev_domain = os.environ.get("REPLIT_DEV_DOMAIN", "")
    if dev_domain:
        return f"https://{dev_domain}/webhook/email"
    return f"http://localhost:{WEBHOOK_PORT}/webhook/email"

# ---------- Telegram Handlers ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"🔒 *Temporary Email Bot — {BOT_BRAND}*\n\n"
        "Welcome! I create secure disposable email addresses.\n\n"
        "*Commands:*\n"
        "/new — Create a new email address\n"
        "/inbox — View received emails\n"
        "/email — Show your current address\n"
        "/setup — Setup & webhook info\n"
        "/workercode — Get Cloudflare Worker code\n"
        "/help — Show this message\n\n"
        "⏱ Emails are stored indefinitely.",
        parse_mode="Markdown"
    )


async def setup_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    webhook_url = get_webhook_url()
    await update.message.reply_text(
        f"⚙️ *Setup Guide — Cloudflare Email Workers + {BOT_BRAND}*\n\n"
        "*Step 1 — Move weyn.store to Cloudflare DNS (free):*\n"
        "• Go to cloudflare.com → Add site → `weyn.store`\n"
        "• Change nameservers at your registrar to Cloudflare's\n\n"
        "*Step 2 — Enable Email Routing:*\n"
        "• Cloudflare Dashboard → weyn.store → Email → Email Routing\n"
        "• Enable it (adds MX records automatically)\n"
        "• Add a catch-all rule → Action: Send to Worker\n\n"
        "*Step 3 — Create a Cloudflare Worker:*\n"
        "• Workers & Pages → Create Worker\n"
        "• Paste the worker code from /workercode\n"
        "• Set variable `WEBHOOK_URL` to the URL below\n"
        "• Deploy the worker\n\n"
        f"🌐 *Your Webhook URL:*\n`{webhook_url}`",
        parse_mode="Markdown"
    )


async def worker_code_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    webhook_url = get_webhook_url()
    code = (
        "```javascript\n"
        "export default {\n"
        "  async email(message, env, ctx) {\n"
        "    const webhookUrl = env.WEBHOOK_URL ||\n"
        f'      "{webhook_url}";\n'
        "\n"
        "    // Read raw email\n"
        "    const rawEmail = await new Response(message.raw).text();\n"
        "\n"
        "    // Parse basic headers\n"
        "    const from = message.from || '';\n"
        "    const to = message.to || '';\n"
        "    const subject = message.headers?.get('subject') || '(no subject)';\n"
        "\n"
        "    // Extract text body (simple approach)\n"
        "    let body = rawEmail;\n"
        "    const textMatch = rawEmail.match(/Content-Type: text\\/plain[\\s\\S]*?\\r?\\n\\r?\\n([\\s\\S]*?)(?=--|\\.\\r?\\n|$)/i);\n"
        "    if (textMatch) body = textMatch[1].trim();\n"
        "\n"
        "    await fetch(webhookUrl, {\n"
        "      method: 'POST',\n"
        "      headers: { 'Content-Type': 'application/json' },\n"
        "      body: JSON.stringify({\n"
        "        to, from, subject,\n"
        "        text: body,\n"
        "        messageId: message.headers?.get('message-id') || '',\n"
        "        date: new Date().toISOString()\n"
        "      })\n"
        "    });\n"
        "  }\n"
        "};\n"
        "```"
    )
    await update.message.reply_text(
        f"📋 *Cloudflare Worker Code*\n\n"
        f"Copy this into your Cloudflare Worker:\n\n"
        f"{code}\n\n"
        f"Then add environment variable:\n"
        f"`WEBHOOK_URL` = `{webhook_url}`",
        parse_mode="Markdown"
    )


async def new_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    username = random_username()
    email = f"{username}@{MAIL_DOMAIN}"

    user_data[uid] = {"email": email, "username": username}
    save_data(user_data)

    await update.message.reply_text(
        f"✅ *New address created!*\n\n"
        f"📧 `{email}`\n\n"
        "Use /inbox to check for messages.",
        parse_mode="Markdown"
    )


async def show_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in user_data:
        await update.message.reply_text("❌ No email yet. Use /new to create one.")
        return
    email = user_data[uid]["email"]
    await update.message.reply_text(
        f"📧 *Your current email address:*\n\n`{email}`",
        parse_mode="Markdown"
    )


def esc(text: str) -> str:
    """Escape all MarkdownV2 special characters."""
    for ch in r'_*[]()~`>#+-=|{}.!\\':
        text = text.replace(ch, f'\\{ch}')
    return text


async def inbox(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in user_data:
        await update.message.reply_text("❌ No email yet. Use /new to create one.")
        return

    email = user_data[uid]["email"]
    emails = fetch_emails(email)

    if not emails:
        await update.message.reply_text(
            f"📭 Inbox: {email}\n\n0 message(s) received."
        )
        return

    lines = [f"📬 Inbox: {email}\n\n{len(emails)} message(s) received:\n"]

    for i, msg in enumerate(emails, start=1):
        sender  = msg["sender"] or "Unknown"
        subject = msg["subject"] or "No subject"
        date    = (msg["date"] or "")[:10]
        eid     = msg["id"]
        lines.append(
            f"{i}. 📨 From: {sender}\n"
            f"   Subject: {subject}\n"
            f"   Date: {date}\n"
            f"   /read_{eid}"
        )

    await update.message.reply_text("\n".join(lines))


async def read_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in user_data:
        await update.message.reply_text("❌ No email yet. Use /new to create one.")
        return

    text = update.message.text or ""
    match = re.match(r"^/read_(\d+)", text)
    if not match:
        return

    eid = int(match.group(1))
    msg = fetch_email_by_id(eid)

    if not msg:
        await update.message.reply_text("❌ Email not found.")
        return

    # Only allow owner to read their own emails
    owner_email = user_data[uid]["email"]
    if msg["recipient"] != owner_email:
        await update.message.reply_text("❌ This email does not belong to your address.")
        return

    sender  = msg["sender"] or "Unknown"
    subject = msg["subject"] or "No subject"
    date    = msg["date"] or ""

    body = ""
    if msg["body_html"]:
        h = html2text.HTML2Text()
        h.ignore_links = False
        h.body_width = 0
        body = h.handle(msg["body_html"])
    elif msg["body_text"]:
        body = msg["body_text"]

    if len(body) > 3500:
        body = body[:3500] + "\n...[truncated]"

    await update.message.reply_text(
        f"📨 From: {sender}\n"
        f"📋 Subject: {subject}\n"
        f"📅 Date: {date}\n\n"
        f"{'─' * 20}\n"
        f"{body}"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

# ---------- Main ----------

def main():
    TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not TOKEN:
        print("ERROR: TELEGRAM_BOT_TOKEN environment variable is not set.")
        sys.exit(1)

    init_db()

    # Start Flask webhook server in background thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    print(f"🌐 Webhook server running on port {WEBHOOK_PORT}")
    print(f"🔗 Webhook URL: {get_webhook_url()}")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("new", new_email))
    app.add_handler(CommandHandler("inbox", inbox))
    app.add_handler(CommandHandler("email", show_email))
    app.add_handler(CommandHandler("setup", setup_cmd))
    app.add_handler(CommandHandler("workercode", worker_code_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.Regex(r"^/read_\d+"), read_message))

    print(f"✅ Telegram bot running — {BOT_BRAND}")
    app.run_polling()


if __name__ == "__main__":
    main()
