# PaperDigest

Link: https://research-paper-summarizerr.streamlit.app

A manual, folder-based tool that turns a folder of research PDFs into one
copyable **PDF summary per paper**. It mirrors the design we worked out: a fixed
schema, a cheap-then-Gemini extraction strategy, provenance tags on every field,
JSON-per-paper storage, a deterministic workflow figure, and resumable runs.

## What each paper produces
For `paper.pdf` you get:
- `output/records/paper.json` — the structured record (the source of truth)
- `output/summaries/paper.summary.pdf` — the copyable summary
- `output/summaries/paper.md` — a Markdown sidecar carrying the Mermaid figure

## The schema
Seven fields: `title`, `contribution`, `result`, `conclusion_future_work`, and
the workflow triple `sample_input`, `technique`, `sample_output`. The technique
is a **name only** — the figure never invents an architecture, which is what
keeps the visual in the soft-fail zone.

## How fields are filled (the two tiers)
1. **Cheap tier (free, `extractor.py`)** — pulls fields straight from the
   paper's own text using section/keyword heuristics. Tagged `extracted`.
2. **Gemini fallback (`gemini_client.py`)** — runs **only on the fields the
   cheap tier missed**, asking for a JSON object with exactly those keys.
   Tagged `inferred`.

Every field records its source (`extracted` / `inferred` / `missing`), so the
uncertain ones announce themselves — the `inferred` ones are the spot-check list.
If no API key is set, the fallback is skipped and the tool still runs offline,
filling whatever the cheap tier can.

## Module map
| File | Role in the pipeline |
|------|----------------------|
| `pdf_text.py` | Read PDF text, split into rough sections |
| `extractor.py` | Cheap tier — extract fields from the paper |
| `gemini_client.py` | Fallback tier — infer only the missing fields |
| `diagram.py` | Build the input→technique→output figure (Graphviz + Mermaid) |
| `schema.py` | The record + per-field provenance tags |
| `store.py` | JSON-per-paper, resume check, failure log |
| `render.py` | Record → copyable PDF + Markdown sidecar |
| `main.py` | Walk the folder, orchestrate, resume, log failures |

## Setup
```bash
pip install -r requirements.txt           # Python deps
# Graphviz system binary (for the figure); on Debian/Ubuntu:
sudo apt-get install graphviz
```

## Run
```bash
export GEMINI_API_KEY=your_key            # optional; without it the fallback is skipped
export GEMINI_MODEL=gemini-2.5-flash      # optional; model names rotate
mkdir input_pdfs && cp *.pdf input_pdfs/

python main.py            # process input_pdfs/ -> output/
python main.py --force    # reprocess papers already done
```

## Streamlit web app
The repository also includes a Streamlit entry point for Streamlit Community
Cloud:

```bash
streamlit run streamlit_app.py
```

When deploying on Streamlit Community Cloud, set the main file path to
`streamlit_app.py`. Add `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in the
app's Streamlit secrets if you want the Gemini fallback tier enabled; without a
key, uploaded PDFs are still processed by the offline extractor.

If a model name is rejected, list what your key can use:
```bash
python list_models.py
```

## Resumability and failures
Already-processed papers are skipped (their JSON exists), so reruns don't
re-spend Gemini calls. A failure on one paper is written to
`output/failures.log` and the run continues; that paper stays un-done and is
retried next run. The record is written only after its PDF renders, so a render
failure also retries cleanly.

## The comparison table (later, as a by-product)
Because every record shares the same fields, a select-a-few comparison table is
just: load several JSONs, line their fields up as columns, render. Nothing
upstream changes — that's why it's a by-product, not a feature to build now.

## Known limitations (honest notes)
- The cheap tier is heuristic. The workflow triple usually needs the Gemini
  fallback, since input/technique/output are unreliable to pull by keyword.
- Section splitting assumes a text layer. Scanned PDFs need OCR first.
- Title detection handles wrapped titles and junk metadata, but unusual layouts
  may still need a manual fix in the JSON.
