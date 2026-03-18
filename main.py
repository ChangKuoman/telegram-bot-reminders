import requests
import json
from datetime import datetime
import time
import threading
import os
from uuid import uuid4
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from scripts.database import init_db, add_reminder, get_due_reminders, delete_reminder
from scripts.ai import query_stt, extract_entities_with_gemini, beautify_task_with_gemini

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
MY_ID = int(os.getenv("TELEGRAM_MY_ID"))
URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/"
PT_TIMEZONE = ZoneInfo("America/Los_Angeles")
PENDING_REMINDERS = {}

# telegram actions
def send_msg(text):
    requests.post(URL + "sendMessage", data={'chat_id': MY_ID, 'text': text})


def send_welcome_message():
    text = (
        "👋 Welcome to your reminder bot.\n\n"
        "Send me a text or voice message with what you want to remember, and I will turn it into a scheduled reminder.\n\n"
        "Examples:\n"
        "- Remind me tomorrow at 9 to call mom 📞\n"
        "- In 2 hours, check the oven 🍕\n"
        "- On Friday at 18:30 go to the gym 💪"
    )
    send_msg(text)


def send_confirmation(reminder_id, data, is_voice=False):
    source = "Voice" if is_voice else "Text"
    text = (
        f"{source} reminder detected:\n"
        f"Date: {data['day']}/{data['month']}/{data['year']}\n"
        f"Time: {data['hour']}:{str(data['minute']).zfill(2)}\n"
        f"Task: {data['task']}\n\n"
        "Save this reminder?"
    )
    markup = {
        "inline_keyboard": [[
            {"text": "Confirm", "callback_data": f"confirm|{reminder_id}"},
            {"text": "Delete", "callback_data": f"delete|{reminder_id}"}
        ]]
    }
    requests.post(
        URL + "sendMessage",
        data={
            'chat_id': MY_ID,
            'text': text,
            'reply_markup': json.dumps(markup)
        }
    )


def answer_callback(callback_query_id, text):
    requests.post(URL + "answerCallbackQuery", data={'callback_query_id': callback_query_id, 'text': text})

def send_voice(file_id):
    requests.post(URL + "sendVoice", data={'chat_id': MY_ID, 'voice': file_id, 'caption': "⏰ Scheduled Voice Reminder"})

def get_file_url(file_id):
    resp = requests.get(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getFile?file_id={file_id}").json()
    path = resp["result"]["file_path"]
    return f"https://api.telegram.org/file/bot{TELEGRAM_TOKEN}/{path}"

# thread to check reminders
def check_reminders():
    while True:
        now = datetime.now(PT_TIMEZONE)
        due = get_due_reminders(now)

        for r_id, task in due:
            send_msg(f"⏰ REMINDER: {task}")
            delete_reminder(r_id)

        time.sleep(60) # Every minute


def main():
    init_db()
    threading.Thread(target=check_reminders, daemon=True).start()
    last_update = None

    while True:
        try:
            resp = requests.get(URL + "getUpdates", params={'offset': last_update, 'timeout': 100}).json()

            if "result" in resp:
                for update in resp["result"]:
                    last_update = update["update_id"] + 1
                    callback = update.get("callback_query")
                    if callback:
                        callback_from = callback.get("from", {})
                        if callback_from.get("id") != MY_ID:
                            continue

                        callback_data = callback.get("data", "")
                        callback_id = callback.get("id")

                        if "|" not in callback_data:
                            answer_callback(callback_id, "Invalid action")
                            continue

                        action, reminder_id = callback_data.split("|", 1)
                        pending = PENDING_REMINDERS.get(reminder_id)

                        if not pending:
                            answer_callback(callback_id, "This request expired")
                            send_msg("❌ That reminder request no longer exists.")
                            continue

                        if action == "confirm":
                            add_reminder(
                                str(pending["year"]), str(pending["month"]), str(pending["day"]),
                                str(pending["hour"]), str(pending["minute"]), pending["task"]
                            )
                            answer_callback(callback_id, "Saved")
                            send_msg(
                                f"✅ Reminder saved for {pending['day']}/{pending['month']}/{pending['year']} "
                                f"at {pending['hour']}:{str(pending['minute']).zfill(2)}\nTask: {pending['task']}"
                            )
                            del PENDING_REMINDERS[reminder_id]
                        elif action == "delete":
                            answer_callback(callback_id, "Deleted")
                            send_msg("🗑️ Reminder discarded.")
                            del PENDING_REMINDERS[reminder_id]
                        else:
                            answer_callback(callback_id, "Unknown action")

                        continue

                    msg = update.get("message")

                    if not msg or msg["from"]["id"] != MY_ID: # Only from me
                        continue

                    text = msg.get("text", "")
                    if text:
                        if text.strip() == "/start":
                            send_welcome_message()
                            continue

                        try:
                            data = extract_entities_with_gemini(text)
                            data["task"] = beautify_task_with_gemini(data["task"])
                            reminder_id = str(uuid4())
                            PENDING_REMINDERS[reminder_id] = data
                            send_confirmation(reminder_id, data, is_voice=False)
                        except Exception as e:
                            send_msg(f"❌ Could not parse reminder: {e}")

                    elif "voice" in msg:
                        try:
                            file_id = msg["voice"]["file_id"]
                            url = get_file_url(file_id)
                            transcript = query_stt(url)
                            data = extract_entities_with_gemini(transcript)
                            data["task"] = beautify_task_with_gemini(data["task"])
                            reminder_id = str(uuid4())
                            PENDING_REMINDERS[reminder_id] = data
                            send_confirmation(reminder_id, data, is_voice=True)
                        except Exception as e:
                            send_msg(f"❌ Could not process voice reminder: {e}")


        except Exception as e:
            print(f"Error: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()