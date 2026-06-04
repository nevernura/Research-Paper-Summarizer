"""Turn a PaperRecord into the deliverables: a copyable PDF and a .md sidecar.

The PDF text is real text (selectable/copyable), not an image. Each field shows
a small [extracted] / [inferred] tag so a reader knows what to trust. The
input -> technique -> output figure is embedded as a small graphic.
"""

from __future__ import annotations
import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Image,
)
from reportlab.platypus.flowables import KeepTogether

import config
from schema import PaperRecord, TEXT_FIELDS, FIELD_LABELS, INFERRED
from diagram import render_png, reportlab_drawing, mermaid_source


def _styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle("FieldLabel", parent=s["Heading3"], spaceAfter=2,
                         textColor=colors.HexColor("#1a3b5d")))
    s.add(ParagraphStyle("Tag", parent=s["Normal"], fontSize=7.5,
                         textColor=colors.grey, spaceAfter=4))
    s.add(ParagraphStyle("Body", parent=s["Normal"], leading=15, spaceAfter=10))
    return s


def _tag_text(source: str) -> str:
    return "inferred — worth a check" if source == INFERRED else source


def render_pdf(record: PaperRecord, pdf_path: str) -> str:
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    s = _styles()
    story = []

    title = record.title.value or "(untitled)"
    story.append(Paragraph(title, s["Title"]))
    story.append(Paragraph(f"source: {os.path.basename(record.source_pdf)}", s["Tag"]))
    story.append(HRFlowable(width="100%", color=colors.lightgrey))
    story.append(Spacer(1, 8))

    # Text fields (skip title; it's the heading).
    for fname in TEXT_FIELDS:
        if fname == "title":
            continue
        fld = record.get(fname)
        story.append(Paragraph(FIELD_LABELS[fname], s["FieldLabel"]))
        story.append(Paragraph(f"[{_tag_text(fld.source)}]", s["Tag"]))
        story.append(Paragraph(fld.value or "—", s["Body"]))

    # The figure, with its three fields also written out as text below it.
    story.append(Spacer(1, 6))
    story.append(Paragraph("Workflow", s["FieldLabel"]))
    fig_block = []
    png = render_png(record, os.path.splitext(pdf_path)[0] + "_fig")
    if png and os.path.exists(png):
        from reportlab.lib.utils import ImageReader
        iw, ih = ImageReader(png).getSize()
        target_w = min(15 * cm, iw)            # don't upscale tiny figures
        target_h = target_w * ih / iw          # keep the aspect ratio
        fig_block.append(Image(png, width=target_w, height=target_h))
    else:
        fig_block.append(reportlab_drawing(record))
    fig_block.append(Spacer(1, 4))
    for fname in ("sample_input", "technique", "sample_output"):
        fld = record.get(fname)
        fig_block.append(Paragraph(
            f"<b>{FIELD_LABELS[fname]}</b> [{_tag_text(fld.source)}]: {fld.value or '—'}",
            s["Body"]))
    story.append(KeepTogether(fig_block))

    SimpleDocTemplate(pdf_path, pagesize=A4,
                      topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                      leftMargin=2 * cm, rightMargin=2 * cm).build(story)
    return pdf_path


def render_markdown(record: PaperRecord, md_path: str) -> str:
    """A Markdown sidecar that carries the Mermaid source for a future web view."""
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    lines = [f"# {record.title.value or '(untitled)'}", ""]
    for fname in TEXT_FIELDS:
        if fname == "title":
            continue
        fld = record.get(fname)
        lines += [f"## {FIELD_LABELS[fname]}  _({fld.source})_", "", fld.value or "—", ""]
    lines += ["## Workflow", "", "```mermaid", mermaid_source(record), "```", ""]
    for fname in ("sample_input", "technique", "sample_output"):
        fld = record.get(fname)
        lines.append(f"- **{FIELD_LABELS[fname]}** _({fld.source})_: {fld.value or '—'}")
    with open(md_path, "w") as f:
        f.write("\n".join(lines))
    return md_path
