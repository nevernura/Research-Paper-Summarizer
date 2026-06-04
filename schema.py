"""The record schema.

Every field carries not just a value but HOW we got it:
  - "extracted": pulled verbatim from the paper (cheap tier, trustworthy)
  - "inferred":  written by Gemini (fallback tier, worth a spot-check)
  - "missing":   we couldn't get it at all
This is the tagging we agreed on, so the uncertain fields announce themselves.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional

EXTRACTED = "extracted"
INFERRED = "inferred"
MISSING = "missing"

# The fixed schema. Order here is the order they appear in the summary.
TEXT_FIELDS = ["title", "contribution", "result", "conclusion_future_work"]
VISUAL_FIELDS = ["sample_input", "technique", "sample_output"]
ALL_FIELDS = TEXT_FIELDS + VISUAL_FIELDS

# Human-friendly headings for the summary.
FIELD_LABELS = {
    "title": "Title",
    "contribution": "Contribution",
    "result": "Result",
    "conclusion_future_work": "Conclusion / future work",
    "sample_input": "Sample input",
    "technique": "Technique",
    "sample_output": "Sample output",
}


@dataclass
class Field:
    value: str = ""
    source: str = MISSING  # one of EXTRACTED / INFERRED / MISSING

    @property
    def is_present(self) -> bool:
        return self.source != MISSING and bool(self.value.strip())


@dataclass
class PaperRecord:
    source_pdf: str = ""
    title: Field = field(default_factory=Field)
    contribution: Field = field(default_factory=Field)
    result: Field = field(default_factory=Field)
    conclusion_future_work: Field = field(default_factory=Field)
    sample_input: Field = field(default_factory=Field)
    technique: Field = field(default_factory=Field)
    sample_output: Field = field(default_factory=Field)

    def get(self, name: str) -> Field:
        return getattr(self, name)

    def set(self, name: str, value: str, source: str) -> None:
        setattr(self, name, Field(value=value.strip(), source=source))

    def missing_fields(self) -> list[str]:
        return [f for f in ALL_FIELDS if not self.get(f).is_present]

    def to_dict(self) -> dict:
        d = {"source_pdf": self.source_pdf}
        for f in ALL_FIELDS:
            d[f] = asdict(self.get(f))
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "PaperRecord":
        rec = cls(source_pdf=d.get("source_pdf", ""))
        for f in ALL_FIELDS:
            fv = d.get(f, {})
            rec.set(f, fv.get("value", ""), fv.get("source", MISSING))
        return rec
