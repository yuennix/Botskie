# Temp Email Bot

A Telegram bot that creates and manages temporary email addresses using the [Mail.tm](https://mail.tm) API.

## Overview

- **Language:** Python 3.12
- **Entry point:** `temp_email_bot.py`
- **Dependencies:** `python-telegram-bot==20.7`, `requests==2.31.0`, `html2text==2020.1.16`

## Features

- Create temporary email addresses via Mail.tm API
- Check inbox for new messages
- Read individual email messages (HTML converted to readable text)
- Persistent user data stored in `user_data.json`

## Bot Commands

| Command    | Description                          |
|------------|--------------------------------------|
| `/start`   | Welcome message and instructions     |
| `/nouveau` | Generate a new temporary email       |
| `/email`   | Display current email address        |
| `/inbox`   | Check inbox for messages             |
| `/aide`    | Show help/command list               |

## Configuration

The bot reads its Telegram token from the `TELEGRAM_BOT_TOKEN` environment variable (set as a Replit Secret).

## Deployment

- **Type:** VM (always-running)
- **Run command:** `python temp_email_bot.py`
