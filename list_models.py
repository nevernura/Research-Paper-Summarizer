"""List the Gemini models your key can use (handy when GEMINI_MODEL is rejected).

    python list_models.py
"""
import config

if not config.GEMINI_API_KEY:
    raise SystemExit("Set GEMINI_API_KEY (or GOOGLE_API_KEY) first.")

from google import genai

client = genai.Client(api_key=config.GEMINI_API_KEY)
for m in client.models.list():
    print(m.name)
