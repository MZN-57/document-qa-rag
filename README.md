# Document Q&A with RAG

A question-answering system over PDF documents using **Retrieval-Augmented Generation (RAG)**: documents are parsed, cleaned, chunked and embedded into a vector index, and answers are generated from the most relevant passages, with citations to the source pages.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/status-in%20progress-orange)

> 🚧 **Work in progress.** The ingestion stage (PDF parsing and cleaning) is done and tested; chunking, embeddings, retrieval and generation are next.

## Pipeline

```
PDF ──► Parsing ──► Cleaning ──► Chunking ──► Embeddings ──► Vector search ──► LLM answer + sources
        ✅           ✅           ⏳            ⏳              ⏳                ⏳
```

| Stage | Module | Status |
|---|---|---|
| PDF parsing (page-level text + metadata) | `ingestion/pdf_parser.py` | ✅ Done |
| Text cleaning | `ingestion/cleaning.py` | ✅ Done, unit-tested |
| Chunking | `chunking/` | ⏳ Planned |
| Embeddings | `embeddings/` | ⏳ Planned |
| Retrieval | `retrieval/` | ⏳ Planned |
| Answer generation | `generation/` | ⏳ Planned |
| Evaluation | `evaluation/` | ⏳ Planned |
| API | `api/` | ⏳ Planned |

## Engineering decisions so far

Every design choice is backed by an experiment on a real document, logged in [docs/experiments.md](docs/experiments.md).

**PDF extraction (EXP-001).** I compared three extraction methods on an 18-page, two-column arXiv paper:

| Method | Time | Column order | Hyphenation fixed | Structure kept |
|---|---|---|---|---|
| PyMuPDF `sort=True` | ~0.1 s | ❌ columns mixed | ❌ | ❌ |
| PyMuPDF `sort=False` | 0.1 s | ✅ | ❌ | ❌ |
| **pymupdf4llm (Markdown)** | 8.4 s | ✅ | ✅ | ✅ |

`pymupdf4llm` is the default: it is slower, but parsing runs once per document at ingestion time, and mixed-up columns would corrupt every chunk. Plain PyMuPDF is kept as a fast fallback.

**Text cleaning (EXP-002).** The cleaned text was checked word by word against the source PDF. This found and fixed two issues:
- Display equations were being deleted along with figure text → now equations are kept and figures removed.
- Markdown emphasis was splitting numbers in tables (`**84**_._**6**`) → 71 cases repaired.

Known limitations (side-by-side tables, values that appear only in charts) are documented as well.

## Project structure

```
src/document_qa_rag/
├── ingestion/      # PDF parsing and text cleaning
├── chunking/
├── embeddings/
├── retrieval/
├── generation/
├── evaluation/
└── api/
scripts/            # Experiments (e.g. comparing PDF extraction methods)
tests/              # Unit tests
docs/               # Architecture notes and experiment log
```

## Getting started

The project uses [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run python scripts/compare_pdf_extraction.py path/to/file.pdf 2
```

## Tech stack

Python 3.12 · PyMuPDF · pymupdf4llm · pytest · uv
