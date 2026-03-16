# Telegram Reminder Bot

A personal Telegram bot that turns natural language (text or voice) into scheduled reminders.

It uses:
- Telegram Bot API for messaging and callbacks
- Gemini (`gemma-3-27b-it`) to extract reminder date/time/task from text
- Gemini to beautify the task text
- Hugging Face Whisper (`openai/whisper-large-v3`) for voice transcription
- SQLite for reminder storage

## What It Does

- Accepts reminders from your own Telegram account only.
- Supports both text messages and voice messages.
- Parses reminder details into: `year`, `month`, `day`, `hour`, `minute`, `task`.
- Sends a confirmation card with `Confirm` / `Delete` buttons before saving.
- Checks due reminders every minute and sends a notification when time matches.

## Project Structure

- `main.py`: Telegram polling loop, confirmation flow, reminder delivery loop.
- `scripts/ai.py`: STT transcription and Gemini extraction/beautification.
- `scripts/database.py`: SQLite CRUD for reminders.
- `run_vm.sh`: Linux VM helper script (`start|stop|restart|status|logs`).
- `.env.example`: template for required environment variables.

## Requirements

- Python 3.10+
- Telegram bot token
- Hugging Face token (`HF_TOKEN`)
- Gemini API key (`GEMINI_KEY`)

## Environment Variables

Create `.env` in the project root:

```env
TELEGRAM_TOKEN=your_telegram_bot_token
TELEGRAM_MY_ID=your_telegram_numeric_user_id
HF_TOKEN=your_huggingface_token
GEMINI_KEY=your_gemini_api_key
```

Notes:
- `TELEGRAM_MY_ID` must be your numeric Telegram user ID.
- The bot ignores messages from any user ID other than `TELEGRAM_MY_ID`.

## Local Run (Foreground)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Linux VM Run (Background)

`run_vm.sh` prepares the environment and runs the bot in background with `nohup`.

```bash
cd /path/to/telegram-bot
chmod +x run_vm.sh
./run_vm.sh start
```

Useful commands:

```bash
./run_vm.sh status
./run_vm.sh logs
./run_vm.sh restart
./run_vm.sh stop
```

Generated runtime files:
- `bot.pid`: process id of the running bot
- `bot.log`: stdout/stderr logs
- `.venv/`: virtual environment

## How The Reminder Flow Works

1. You send a text or voice note to the bot.
2. For voice input, audio is transcribed with Whisper first.
3. Gemini extracts reminder entities into JSON.
4. Gemini beautifies the `task` text.
5. Bot asks for confirmation (`Confirm` or `Delete`).
6. On confirm, reminder is stored in SQLite.
7. Background checker sends reminder when due and removes it.

## Troubleshooting

- `Could not parse reminder`: usually model output was not valid JSON or API key issue.
- `Missing required env var`: check `.env` names and values.
- Bot not responding: verify `TELEGRAM_TOKEN` and `TELEGRAM_MY_ID`.
- Voice reminders fail: verify `HF_TOKEN` and network access.

## License

See `LICENSE`.