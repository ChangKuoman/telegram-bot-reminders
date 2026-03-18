import requests
import json
import os
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo
from google import genai
from huggingface_hub import InferenceClient
from dotenv import load_dotenv

load_dotenv()

HF_TOKEN = os.getenv("HF_TOKEN")
GEMINI_TOKEN = os.getenv("GEMINI_KEY")
GEMINI_CLIENT = genai.Client(api_key=GEMINI_TOKEN)
GEMINI_MODEL = "gemma-3-27b-it"
PT_TIMEZONE = ZoneInfo("America/Los_Angeles")


# STT using hugging face inference api - model: openai/whisper-large-v3
def query_stt(audio_url):
    audio_resp = requests.get(audio_url, timeout=60)
    audio_resp.raise_for_status()

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp_file:
            tmp_file.write(audio_resp.content)
            tmp_path = tmp_file.name

        audio_data = tmp_path

        client = InferenceClient(
            provider="hf-inference",
            api_key=HF_TOKEN,
        )

        output = client.automatic_speech_recognition(audio_data, model="openai/whisper-large-v3")
        if isinstance(output, dict):
            return output.get("text", "")
        return getattr(output, "text", "")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


# Get values using Gemini - model: gemma-3-27b-it
def extract_entities_with_gemini(text):
    current_pt_time = datetime.now(PT_TIMEZONE)
    prompt = f"""
    Current Time (PT): {current_pt_time.strftime("%Y-%m-%d %H:%M")}
    Input: "{text}"
    Convert the input into a JSON object with keys:
    "year", "month", "day", "hour", "minute", "task".
    Interpret all dates and times in Pacific Time (America/Los_Angeles).
    If a value is missing, infer it from 'Current Time (PT)'.
    Only return the JSON.
    """

    response = GEMINI_CLIENT.models.generate_content(
        model=GEMINI_MODEL, contents=prompt
    )

    clean_json = response.text.replace("```json", "").replace("```", "").strip()
    return json.loads(clean_json)


def beautify_task_with_gemini(task_text):
    prompt = f"""
    Rewrite this reminder task to look nicer while keeping the exact same meaning.
    Task: "{task_text}"

    Rules:
    - Fix capitalization and punctuation when needed.
    - Add 1-2 relevant emojis.
    - Keep it short and natural.
    - Return only the rewritten task text, no quotes or extra explanation.
    """

    response = GEMINI_CLIENT.models.generate_content(
        model=GEMINI_MODEL, contents=prompt
    )

    return response.text.strip()
