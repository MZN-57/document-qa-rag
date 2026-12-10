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

## EXP-002: Text cleaning verified against the source PDF

**Date:** 2026-12-10
**Document:** OSCP paper (same as EXP-001)
**Question:** Does the cleaned text match the PDF, and does cleaning remove only noise?

**Method:** Compared cleaned text with a reference extraction word by word per page, and manually read pages 1, 4 (equations) and 7 (tables) against the PDF.

**Findings:**
- Body text pages (3, 8-15, 18): 0-0.2% of words missing. Column order, sentences, captions and footnotes are correct. The arXiv margin stamp is removed by the parser.
- Bug in cleaning v1: the parser wraps numbered display equations in "picture text" blocks, so removing all picture blocks deleted equations (1)-(10), including the main OSCP loss.
- Parser artifact: Markdown emphasis splits numbers in tables (`**84**_._**6**` instead of `84.6`), 71 occurrences.

**Fixes (cleaning v2):**

| Check | v1 | v2 |
|---|---|---|
| Picture blocks | 19 removed | 10 equations kept, 9 figures removed |
| Split numbers | 71 | 0 |
| Characters after cleaning | 83,088 | 83,386 |

**Known limitations:**
- Side-by-side tables (Table 2 and Table 3 on page 7) are merged into one broken table; Table 3 is also extracted correctly below it.
- Table 1 header cells are split (`A|LFWo|rld`); the values are correct.
- Values that appear only inside charts (Figures 5, 6, S4) are lost; most are repeated in the body text.
- Removing `<sup>` would also remove math exponents (x<sup>2</sup> -> x).
- References (pages 9-12) are about a quarter of the text; handling is decided at the chunking stage.
