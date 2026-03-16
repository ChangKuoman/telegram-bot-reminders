#!/usr/bin/env bash
set -euo pipefail

# Run this script from the project root on a Linux VM.
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"
PID_FILE="$PROJECT_DIR/bot.pid"
LOG_FILE="$PROJECT_DIR/bot.log"
ACTION="${1:-start}"

cd "$PROJECT_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is not installed."
  exit 1
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment..."
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "Installing dependencies..."
pip install --upgrade pip >/dev/null
pip install -r requirements.txt

if [ ! -f ".env" ]; then
  echo "Error: .env file not found in $PROJECT_DIR"
  echo "Create it first (you can copy from .env.example)."
  exit 1
fi

# Load environment variables from .env
set -a
# shellcheck disable=SC1091
source .env
set +a

missing=0
for var in TELEGRAM_TOKEN TELEGRAM_MY_ID HF_TOKEN GEMINI_KEY; do
  if [ -z "${!var:-}" ]; then
    echo "Error: Missing required env var: $var"
    missing=1
  fi
done

if [ "$missing" -eq 1 ]; then
  exit 1
fi

is_running() {
  if [ -f "$PID_FILE" ]; then
    pid="$(cat "$PID_FILE")"
    if kill -0 "$pid" >/dev/null 2>&1; then
      return 0
    fi
  fi
  return 1
}

start_bot() {
  if is_running; then
    echo "Bot is already running with PID $(cat "$PID_FILE")"
    exit 0
  fi

  echo "Starting bot in background..."
  nohup "$VENV_DIR/bin/python3" main.py >> "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  echo "Bot started with PID $(cat "$PID_FILE")"
  echo "Logs: tail -f $LOG_FILE"
}

stop_bot() {
  if ! is_running; then
    echo "Bot is not running"
    rm -f "$PID_FILE"
    exit 0
  fi

  pid="$(cat "$PID_FILE")"
  echo "Stopping bot PID $pid..."
  kill "$pid"
  rm -f "$PID_FILE"
  echo "Bot stopped"
}

status_bot() {
  if is_running; then
    echo "Bot is running with PID $(cat "$PID_FILE")"
  else
    echo "Bot is not running"
  fi
}

case "$ACTION" in
  start)
    start_bot
    ;;
  stop)
    stop_bot
    ;;
  restart)
    stop_bot || true
    start_bot
    ;;
  status)
    status_bot
    ;;
  logs)
    touch "$LOG_FILE"
    tail -f "$LOG_FILE"
    ;;
  *)
    echo "Usage: ./run_vm.sh {start|stop|restart|status|logs}"
    exit 1
    ;;
esac
