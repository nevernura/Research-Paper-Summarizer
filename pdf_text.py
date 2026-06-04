"""Read a PDF into plain text and split it into rough sections.

The section split is a heuristic, not a parser. It is good enough to give the
cheap extractor a place to look (e.g. the Conclusion section) and to hand the
fallback model clean text.
"""

from __future__ import annotations
import re
import pdfplumber

# Canonical section names we care about, with the aliases papers actually use.
SECTION_ALIASES = {
    "abstract": ["abstract"],
    "introduction": ["introduction"],
    "related_work": ["related work", "background"],
    "method": ["method", "methods", "methodology", "approach", "model",
               "proposed method", "our approach"],
    "experiments": ["experiment", "experiments", "experimental setup",
                    "evaluation", "setup"],
    "results": ["result", "results", "findings"],
    "discussion": ["discussion"],
    "conclusion": ["conclusion", "conclusions", "concluding remarks"],
    "future_work": ["future work", "future directions", "limitations and future work"],
    "references": ["references", "bibliography"],
}

# Matches headings like "1 Introduction", "3. Results", "IV. Method", "ABSTRACT".
_HEADING_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*\.?\s+|[IVXLC]+\.\s+)?([A-Za-z][A-Za-z \-/]{2,40})\s*$"
)


def read_pdf_text(path: str) -> str:
    """Return the full text of the PDF as one string (page breaks as newlines)."""
    parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            parts.append(page.extract_text() or "")
    return "\n".join(parts)


def _canonical(heading: str) -> str | None:
    h = heading.strip().lower()
    for canon, aliases in SECTION_ALIASES.items():
        if any(h == a or h.startswith(a) for a in aliases):
            return canon
    return None


def split_sections(full_text: str) -> dict[str, str]:
    """Best-effort split of the text into {canonical_section: text}.

    Lines that look like a known heading start a new section; everything until
    the next heading is that section's body.
    """
    sections: dict[str, list[str]] = {}
    current = "_preamble"  # title block / authors before the abstract
    sections[current] = []
    for line in full_text.splitlines():
        m = _HEADING_RE.match(line)
        canon = _canonical(m.group(1)) if m else None
        if canon:
            current = canon
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}
