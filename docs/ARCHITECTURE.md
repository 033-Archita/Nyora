# Nyora architecture

The browser is a static React app. It stores search terms, filters, tabs, and the case comparison selection in the URL; the small comparison tray also persists in `localStorage`. TanStack Query calls the FastAPI service. The service reads immutable SQLite tables and memory-mapped, normalized float16 vectors. It has no accounts, write endpoints, analytics, or runtime language model.

```mermaid
flowchart LR
  U[Browser: React and Vite build] -->|URL filters, GET JSON| A[FastAPI]
  A -->|parameterized SQL| S[(SQLite, read-only)]
  A -->|chunked float32 dot products| V[(Memory-mapped vectors)]
  A -->|optional local query embedding| E[FastEmbed ONNX]
  A -->|JSON with evidence| U
  S --> C[cases, passages, citation edges, DNA]
```

## Search path

The query is length-limited and tokenized into quoted FTS5 terms. Citation lookup, title/headnote FTS, passage FTS, and (when the local model is available) semantic passage similarity contribute candidates. Passage vectors are scored in chunks to avoid a full float32 copy. Results are grouped by case and ranked with reciprocal rank contributions using `k = 60`, plus a small `0.05 × log1p(cited_by)` authority prior. The API reports whether semantic matching is active. Semantic similarity bands are heuristic cosine buckets and should not be read as legal confidence.

The full judgment text is not stored. Search evidence links to selected OCR passages, and the case view links to the source PDF when available.

## Treatment labels

Citation edges come from judgments in this collection. `overruled` is hand-checked; the other treatment labels are detected automatically. Each treatment must be read with its evidence and source. `cited` means no treatment was detected; it does not establish that a case remains valid. No later treatment found in the collection does not cover judgments outside the collection or years before the collection's citing judgments.

## Data files

`cases.vec_row` and `passages.vec_row` map SQLite rows to their corresponding vector rows. Startup checks vector dimensions, row counts, and unique contiguous row numbers. `scripts/make_manifest.py` records file sizes and SHA-256 hashes. `scripts/fetch_data.py` and startup download use a staging directory and validate the archive before copying files into the configured data directory.
