"""Central configuration. Override anything via environment variables."""

import os

# Where PDFs are read from and where outputs are written.
INPUT_DIR = os.getenv("PAPERDIGEST_INPUT", "input_pdfs")
OUTPUT_DIR = os.getenv("PAPERDIGEST_OUTPUT", "output")

# Gemini model used for the *fallback* tier only. Model names rotate, so this is
# deliberately an env var. If a call 404s on the model name, list the models you
# have access to with:  python -m paperdigest.list_models
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# The SDK reads the key from either of these env vars.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

# How many characters of the paper to send to Gemini in the fallback. Gemini's
# context is large, so most papers fit whole; this is just a safety cap.
MAX_CHARS_TO_MODEL = int(os.getenv("PAPERDIGEST_MAX_CHARS", "200000"))

# Sub-folders inside OUTPUT_DIR.
JSON_DIR = os.path.join(OUTPUT_DIR, "records")
SUMMARY_DIR = os.path.join(OUTPUT_DIR, "summaries")
FAILURE_LOG = os.path.join(OUTPUT_DIR, "failures.log")
