"""Build the input -> technique -> output figure.

The figure is deliberately just three labelled boxes. The model only ever fills
the three short labels; it never invents an architecture. We render the boxes
ourselves so the layout is deterministic and the text is always legible.

We emit the figure two ways:
  - Mermaid + DOT *source* (tiny, human-readable, good for a future web view) —
    stored in the JSON / Markdown sidecar.
  - A rendered PNG for embedding in the PDF, via Graphviz if the `dot` binary is
    present, otherwise a pure-reportlab fallback drawing.
"""

from __future__ import annotations
import os

from schema import PaperRecord


def _labels(record: PaperRecord) -> tuple[str, str, str]:
    inp = record.sample_input.value or "input"
    tech = record.technique.value or "technique"
    out = record.sample_output.value or "output"
    return inp, tech, out


def mermaid_source(record: PaperRecord) -> str:
    inp, tech, out = _labels(record)
    esc = lambda s: s.replace('"', "'")
    return (
        "flowchart LR\n"
        f'    A["{esc(inp)}"] --> B["{esc(tech)}"] --> C["{esc(out)}"]'
    )


def dot_source(record: PaperRecord) -> str:
    inp, tech, out = _labels(record)
    esc = lambda s: s.replace('"', "'")
    return (
        "digraph {\n"
        "  rankdir=LR; node [shape=box, style=rounded, fontname=Helvetica];\n"
        f'  A [label="{esc(inp)}"]; B [label="{esc(tech)}"]; C [label="{esc(out)}"];\n'
        "  A -> B -> C;\n"
        "}\n"
    )


def render_png(record: PaperRecord, out_path: str) -> str | None:
    """Render the figure to a PNG using Graphviz. Returns path or None on failure."""
    try:
        import graphviz
        src = graphviz.Source(dot_source(record))
        base = os.path.splitext(out_path)[0]
        produced = src.render(filename=base, format="png", cleanup=True)
        return produced
    except Exception:
        return None


def reportlab_drawing(record: PaperRecord):
    """Fallback: a pure-reportlab vector drawing (no external binary needed)."""
    from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

    inp, tech, out = _labels(record)

    def trim(s, n=22):
        s = " ".join(s.split())
        return s if len(s) <= n else s[: n - 1] + "\u2026"

    roles = ["input", "technique", "output"]
    texts = [trim(inp), trim(tech), trim(out)]
    d = Drawing(500, 110)
    box_w, box_h, gap = 140, 50, 40
    xs = [0, box_w + gap, 2 * (box_w + gap)]
    for x, role, txt in zip(xs, roles, texts):
        d.add(Rect(x, 30, box_w, box_h, rx=8, ry=8,
                   fillColor=None, strokeColor=None))
        d.add(Rect(x, 30, box_w, box_h, rx=8, ry=8, strokeWidth=1))
        d.add(String(x + box_w / 2, 88, role, fontSize=9, textAnchor="middle"))
        d.add(String(x + box_w / 2, 52, txt, fontSize=11, textAnchor="middle"))
    for x in xs[:-1]:
        x1, x2 = x + box_w, x + box_w + gap
        d.add(Line(x1, 55, x2 - 6, 55, strokeWidth=1))
        d.add(Polygon([x2, 55, x2 - 7, 58, x2 - 7, 52], fillColor=None, strokeWidth=1))
    return d
