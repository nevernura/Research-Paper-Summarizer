"""Streamlit web UI for PaperDigest.

Run locally with:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import tempfile
import zipfile
from io import BytesIO

import streamlit as st

import config
from main import process_one
from schema import ALL_FIELDS, FIELD_LABELS, PaperRecord


def _apply_streamlit_secrets() -> None:
    """Let Streamlit Cloud secrets override the local environment."""
    try:
        gemini_key = st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY")
        gemini_model = st.secrets.get("GEMINI_MODEL")
    except Exception:
        gemini_key = None
        gemini_model = None

    if gemini_key:
        config.GEMINI_API_KEY = str(gemini_key)
    if gemini_model:
        config.GEMINI_MODEL = str(gemini_model)


@contextmanager
def _temporary_output_config(output_dir: str):
    old_values = (
        config.OUTPUT_DIR,
        config.JSON_DIR,
        config.SUMMARY_DIR,
        config.FAILURE_LOG,
    )
    config.OUTPUT_DIR = output_dir
    config.JSON_DIR = str(Path(output_dir) / "records")
    config.SUMMARY_DIR = str(Path(output_dir) / "summaries")
    config.FAILURE_LOG = str(Path(output_dir) / "failures.log")
    try:
        yield
    finally:
        (
            config.OUTPUT_DIR,
            config.JSON_DIR,
            config.SUMMARY_DIR,
            config.FAILURE_LOG,
        ) = old_values


def _read_bytes(path: Path) -> bytes:
    with path.open("rb") as f:
        return f.read()


def _make_zip(results: list[dict]) -> bytes:
    bundle = BytesIO()
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zf:
        for result in results:
            name = Path(result["original_name"]).stem
            zf.writestr(f"{name}.json", result["json_bytes"])
            zf.writestr(f"{name}.md", result["markdown_bytes"])
            zf.writestr(f"{name}.summary.pdf", result["pdf_bytes"])
    return bundle.getvalue()


def _render_record(record: PaperRecord) -> None:
    st.subheader(record.title.value or "(untitled)")
    st.caption(f"Source PDF: {Path(record.source_pdf).name}")

    for field_name in ALL_FIELDS:
        field = record.get(field_name)
        value = field.value or "-"
        st.markdown(f"**{FIELD_LABELS[field_name]}** `[{field.source}]`")
        st.write(value)


def _process_uploads(uploaded_files) -> tuple[list[dict], list[str]]:
    results: list[dict] = []
    errors: list[str] = []

    with tempfile.TemporaryDirectory(prefix="paperdigest-") as work_dir:
        input_dir = Path(work_dir) / "input"
        output_dir = Path(work_dir) / "output"
        input_dir.mkdir()

        with _temporary_output_config(str(output_dir)):
            for index, uploaded_file in enumerate(uploaded_files, start=1):
                safe_name = Path(uploaded_file.name).name
                input_path = input_dir / f"{index:03d}-{safe_name}"
                input_path.write_bytes(uploaded_file.getbuffer())

                try:
                    record = process_one(str(input_path))
                    stem = input_path.stem
                    summary_dir = Path(config.SUMMARY_DIR)
                    json_dir = Path(config.JSON_DIR)
                    results.append(
                        {
                            "original_name": safe_name,
                            "record": record,
                            "json_bytes": _read_bytes(json_dir / f"{stem}.json"),
                            "markdown_bytes": _read_bytes(summary_dir / f"{stem}.md"),
                            "pdf_bytes": _read_bytes(summary_dir / f"{stem}.summary.pdf"),
                        }
                    )
                except Exception as exc:
                    errors.append(f"{safe_name}: {exc!r}")

    return results, errors


def main() -> None:
    st.set_page_config(page_title="PaperDigest", layout="wide")
    _apply_streamlit_secrets()

    st.title("PaperDigest")
    st.write(
        "Upload one or more research PDFs to generate a structured record, "
        "copyable summary PDF, and Markdown sidecar for each paper."
    )

    if config.GEMINI_API_KEY:
        st.info("Gemini fallback is enabled from environment variables or Streamlit secrets.")
    else:
        st.info("Gemini fallback is not configured; the offline extractor will still run.")

    uploaded_files = st.file_uploader(
        "Research PDFs",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if st.button("Process PDFs", type="primary", disabled=not uploaded_files):
        with st.spinner("Processing PDFs..."):
            results, errors = _process_uploads(uploaded_files)
            st.session_state["paperdigest_results"] = results
            st.session_state["paperdigest_errors"] = errors

    results = st.session_state.get("paperdigest_results", [])
    errors = st.session_state.get("paperdigest_errors", [])

    if errors:
        st.error("Some PDFs could not be processed.")
        for error in errors:
            st.write(error)

    if results:
        st.success(f"Processed {len(results)} PDF(s).")
        st.download_button(
            "Download all outputs as ZIP",
            data=_make_zip(results),
            file_name="paperdigest_outputs.zip",
            mime="application/zip",
        )

        for index, result in enumerate(results):
            with st.expander(result["original_name"], expanded=index == 0):
                _render_record(result["record"])
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.download_button(
                        "Summary PDF",
                        data=result["pdf_bytes"],
                        file_name=f"{Path(result['original_name']).stem}.summary.pdf",
                        mime="application/pdf",
                        key=f"pdf-{index}",
                    )
                with col2:
                    st.download_button(
                        "Markdown",
                        data=result["markdown_bytes"],
                        file_name=f"{Path(result['original_name']).stem}.md",
                        mime="text/markdown",
                        key=f"md-{index}",
                    )
                with col3:
                    st.download_button(
                        "JSON",
                        data=result["json_bytes"],
                        file_name=f"{Path(result['original_name']).stem}.json",
                        mime="application/json",
                        key=f"json-{index}",
                    )


if __name__ == "__main__":
    main()
