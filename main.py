"""Run the whole pipeline over a folder of PDFs.

  python main.py                      # process input_pdfs/ -> output/
  python main.py --input mypdfs       # custom input folder
  python main.py --force              # reprocess even if already done

For each PDF: cheap extraction -> Gemini fallback for the gaps -> save JSON ->
render PDF + Markdown. Already-done papers are skipped. A failure on one paper is
logged and the run continues; that paper stays un-done so the next run retries.
"""

from __future__ import annotations
import os
import glob
import argparse

import config
from schema import PaperRecord, INFERRED
from pdf_text import read_pdf_text
from extractor import extract_cheap
from gemini_client import infer_missing
from render import render_pdf, render_markdown
import store


def process_one(pdf_path: str) -> PaperRecord:
    full_text = read_pdf_text(pdf_path)

    record = PaperRecord(source_pdf=pdf_path)
    extract_cheap(pdf_path, full_text, record)          # tier 1 (free)

    needed = record.missing_fields()
    inferred = infer_missing(full_text, needed)          # tier 2 (Gemini)
    for fname, value in inferred.items():
        record.set(fname, value, INFERRED)

    # Render first; only mark the paper "done" (write its JSON) if rendering
    # succeeds, so a render failure is retried cleanly on the next run.
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    render_pdf(record, os.path.join(config.SUMMARY_DIR, stem + ".summary.pdf"))
    render_markdown(record, os.path.join(config.SUMMARY_DIR, stem + ".md"))
    store.save_record(record)
    return record


def main() -> None:
    ap = argparse.ArgumentParser(description="Summarise a folder of research PDFs.")
    ap.add_argument("--input", default=config.INPUT_DIR)
    ap.add_argument("--force", action="store_true", help="reprocess done papers")
    args = ap.parse_args()

    pdfs = sorted(glob.glob(os.path.join(args.input, "*.pdf")))
    if not pdfs:
        print(f"No PDFs found in {args.input!r}")
        return

    done = skipped = failed = 0
    for pdf in pdfs:
        name = os.path.basename(pdf)
        if not args.force and store.is_done(pdf):
            print(f"skip   {name} (already done)")
            skipped += 1
            continue
        try:
            rec = process_one(pdf)
            tags = [rec.get(f).source[0] for f in ["contribution", "result", "technique"]]
            print(f"done   {name}  [c/r/t sources: {'/'.join(tags)}]")
            done += 1
        except Exception as e:  # one bad paper must not stop the batch
            store.log_failure(pdf, repr(e))
            print(f"FAIL   {name} -> {e!r}  (logged; will retry next run)")
            failed += 1

    print(f"\nProcessed {done}, skipped {skipped}, failed {failed}.")
    print(f"Records: {config.JSON_DIR}\nSummaries: {config.SUMMARY_DIR}")
    if failed:
        print(f"Failures logged in {config.FAILURE_LOG}")


if __name__ == "__main__":
    main()
