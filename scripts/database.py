import sqlite3


def init_db():
    conn = sqlite3.connect('reminders.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS reminders
                      (id INTEGER PRIMARY KEY, year TEXT, month TEXT, day TEXT,
                       hour TEXT, minute TEXT, task TEXT)''')
    conn.commit()
    conn.close()


def add_reminder(year, month, day, hour, minute, task):
    conn = sqlite3.connect('reminders.db')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reminders (year, month, day, hour, minute, task) VALUES (?, ?, ?, ?, ?, ?)",
        (year, month, day, hour, minute, task)
    )
    conn.commit()
    conn.close()


def get_due_reminders(now):
    conn = sqlite3.connect('reminders.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, task FROM reminders WHERE year=? AND month=? AND day=? AND hour=? AND minute=?",
        (str(now.year), str(now.month), str(now.day), str(now.hour), str(now.minute))
    )
    due = cursor.fetchall()
    conn.close()
    return due


def delete_reminder(reminder_id):
    conn = sqlite3.connect('reminders.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()
