"""The fallback tier: ask Gemini only for the fields the cheap tier missed.

Design notes:
  - We request a JSON object with EXACTLY the missing keys, so the model can't
    wander off-schema.
  - Anything it returns is tagged INFERRED by the caller.
  - If the SDK isn't installed or no API key is set, this returns {} and the
    pipeline still runs (those fields just stay MISSING). That means the whole
    cheap tier is fully usable offline.
"""

from __future__ import annotations
import json

import config
from schema import FIELD_LABELS

# Short, plain descriptions so the model knows what each field should contain.
_FIELD_HELP = {
    "title": "the paper's title",
    "contribution": "the main contribution, in one or two sentences",
    "result": "the headline result, with the key number if stated",
    "conclusion_future_work": "the conclusion and any stated future work",
    "sample_input": "a short, concrete example of what goes IN (e.g. '28x28 grayscale image')",
    "technique": "the method's NAME only, no description (e.g. 'fine-tuned BERT')",
    "sample_output": "a short, concrete example of what comes OUT (e.g. 'class label 0-9')",
}


def _build_prompt(paper_text: str, needed: list[str]) -> str:
    wanted = "\n".join(f'  - "{f}": {_FIELD_HELP[f]}' for f in needed)
    keys = ", ".join(f'"{f}"' for f in needed)
    return (
        "You are summarising a research paper. From the text below, return a "
        "JSON object with ONLY these keys: " + keys + ".\n"
        "Each value must be a plain string. Keep it faithful to the paper; if "
        "something is genuinely not stated, use an empty string.\n\n"
        "Fields:\n" + wanted + "\n\n"
        "Paper text:\n\"\"\"\n" + paper_text[: config.MAX_CHARS_TO_MODEL] + "\n\"\"\""
    )


def infer_missing(paper_text: str, needed: list[str]) -> dict[str, str]:
    """Return {field: value} for the needed fields, or {} if unavailable."""
    if not needed:
        return {}
    if not config.GEMINI_API_KEY:
        return {}  # no key -> skip the tier, stay offline-friendly

    try:
        from google import genai
        from google.genai import types
    except Exception:
        # SDK not installed; caller leaves these fields MISSING.
        return {}

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    prompt = _build_prompt(paper_text, needed)

    resp = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    try:
        data = json.loads(resp.text)
    except Exception:
        return {}

    # Keep only the keys we asked for, and only non-empty strings.
    return {
        k: str(v).strip()
        for k, v in data.items()
        if k in needed and isinstance(v, (str, int, float)) and str(v).strip()
    }
