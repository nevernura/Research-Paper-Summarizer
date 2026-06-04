"""The cheap tier: extract fields directly from the paper's own text.

This runs first and for free. Whatever it returns is tagged EXTRACTED (the
paper's own words). Anything it can't find confidently it leaves as MISSING, and
the orchestrator then sends only those fields to the Gemini fallback.
"""

from __future__ import annotations
import os
import re

from schema import PaperRecord, EXTRACTED
from pdf_text import split_sections

# Sentences that explicitly announce a contribution.
_CONTRIB_RE = re.compile(
    r"(our (?:main )?contributions?(?: are| is|:)|"
    r"in this (?:paper|work),? we (?:propose|present|introduce|develop))",
    re.IGNORECASE,
)


def _first_paragraph(text: str, max_chars: int = 600) -> str:
    for chunk in re.split(r"\n\s*\n", text.strip()):
        chunk = " ".join(chunk.split())
        if len(chunk) > 40:  # skip stray short lines
            return chunk[:max_chars]
    return ""


_JUNK_TITLE = re.compile(
    r"^\s*(\(?anonymous\)?|untitled|microsoft word|document\d*|paper|"
    r".*\.(?:docx?|tex|pdf))\s*$",
    re.IGNORECASE,
)


def _title_from_pdf(path: str, sections: dict) -> str:
    # Try the PDF metadata title first -- but reject the common junk values,
    # since many papers ship with "(anonymous)", "untitled", "Microsoft Word -
    # paper.doc", etc. in their metadata.
    try:
        from pypdf import PdfReader
        meta = PdfReader(path).metadata
        if meta and meta.title:
            t = meta.title.strip()
            if len(t) > 5 and not _JUNK_TITLE.match(t):
                return t
    except Exception:
        pass
    # Else build the title from the leading lines of the preamble (titles often
    # wrap across 2-3 lines). Stop at the first line that looks like authors or
    # an affiliation (contains '@', or is mostly lowercase / very short).
    title_lines = []
    for line in sections.get("_preamble", "").splitlines():
        line = line.strip()
        if not line or line.lower().startswith("arxiv"):
            continue
        if "@" in line or len(line) < 8:
            break
        title_lines.append(line)
        joined = " ".join(title_lines)
        if joined.endswith((".", "?")) or len(joined) > 90:
            break
        if len(title_lines) >= 3:
            break
    if title_lines:
        return " ".join(title_lines)
    # Else fall back to the file name.
    return os.path.splitext(os.path.basename(path))[0].replace("_", " ")


def extract_cheap(path: str, full_text: str, record: PaperRecord) -> PaperRecord:
    sections = split_sections(full_text)

    # title -- almost always available
    record.set("title", _title_from_pdf(path, sections), EXTRACTED)

    # contribution -- only if the paper announces it explicitly
    hay = "\n".join([sections.get("abstract", ""), sections.get("introduction", "")])
    m = _CONTRIB_RE.search(hay)
    if m:
        snippet = hay[m.start(): m.start() + 600]
        snippet = " ".join(snippet.split())
        record.set("contribution", snippet, EXTRACTED)

    # result -- first paragraph of a Results section, if there is one
    if sections.get("results"):
        para = _first_paragraph(sections["results"])
        if para:
            record.set("result", para, EXTRACTED)

    # conclusion / future work -- clearest section to grab
    conc = sections.get("conclusion", "") or sections.get("future_work", "")
    if conc:
        para = _first_paragraph(conc)
        if para:
            record.set("conclusion_future_work", para, EXTRACTED)

    # sample_input / technique / sample_output are intentionally NOT guessed
    # here -- they are unreliable to pull by keyword, so they fall through to
    # the model tier. (This is the "try cheap, fall back" split in action.)
    return record
