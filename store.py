"""JSON-per-paper storage, plus the bits that make runs resumable.

Each paper becomes one JSON file named after the PDF. `is_done` lets the
orchestrator skip papers already processed so reruns don't re-spend Gemini
calls. Failures are appended to a log and the paper is left un-done so the next
run retries it.
"""

from __future__ import annotations
import os
import json
import datetime

import config
from schema import PaperRecord


def _stem(pdf_path: str) -> str:
    return os.path.splitext(os.path.basename(pdf_path))[0]


def record_path(pdf_path: str) -> str:
    return os.path.join(config.JSON_DIR, _stem(pdf_path) + ".json")


def is_done(pdf_path: str) -> bool:
    return os.path.exists(record_path(pdf_path))


def save_record(record: PaperRecord) -> str:
    os.makedirs(config.JSON_DIR, exist_ok=True)
    path = record_path(record.source_pdf)
    with open(path, "w") as f:
        json.dump(record.to_dict(), f, indent=2, ensure_ascii=False)
    return path


def load_record(pdf_path: str) -> PaperRecord:
    with open(record_path(pdf_path)) as f:
        return PaperRecord.from_dict(json.load(f))


def log_failure(pdf_path: str, error: str) -> None:
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    with open(config.FAILURE_LOG, "a") as f:
        f.write(f"{stamp}\t{os.path.basename(pdf_path)}\t{error}\n")
