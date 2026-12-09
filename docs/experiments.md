# Experiments Log

## EXP-001: PDF text extraction method

**Date:** 2026-12-10
**Document:** OSCP paper (arXiv, 18 pages, two-column layout)
**Question:** Which extraction method preserves reading order and text quality?

| Method | Time (18 pages) | Characters | Column order | Hyphenation fixed | Structure kept |
|---|---|---|---|---|---|
| PyMuPDF `get_text(sort=True)` | ~0.1s | 121,598 | No (columns mixed line by line) | No | No |
| PyMuPDF `get_text(sort=False)` | 0.10s | 83,166 | Yes | No | No |
| pymupdf4llm (Markdown) | 8.39s | 89,327 | Yes | Yes | Yes (bold, lists) |

**Finding:** `sort=True` merges lines from the two columns, so every chunk would mix unrelated sentences. No later cleaning can fix this.

**Decision:** Use pymupdf4llm as the default parser. It is ~80x slower, but parsing runs once per document at ingestion time, not per query. Keep `sort=False` as a fast fallback.
