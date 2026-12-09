"""PDF parsing: extract text page by page, with metadata.

Methods:
- "markdown" (default): pymupdf4llm. Handles multi-column layouts, joins
  hyphenated words, and keeps headings/bold/lists as Markdown.
- "text": PyMuPDF get_text(sort=False). Faster, raw text in content-stream order.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import pymupdf

try:
    import pymupdf.layout  # noqa: F401  (enables layout analysis in pymupdf4llm)
except ImportError:
    pass

import pymupdf4llm

ExtractionMethod = Literal["markdown", "text"]


@dataclass
class PageContent:
    page_number: int  # 1-based, same numbering the reader sees
    text: str

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()


@dataclass
class ParsedDocument:
    document_id: str
    filename: str
    page_count: int
    method: ExtractionMethod
    pages: list[PageContent] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def total_characters(self) -> int:
        return sum(len(p.text) for p in self.pages)

    @property
    def empty_pages(self) -> list[int]:
        return [p.page_number for p in self.pages if p.is_empty]


def compute_document_id(path: Path) -> str:
    """Stable ID from the file's content: same file -> same ID, even if renamed."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _extract_pages(doc: pymupdf.Document, method: ExtractionMethod) -> list[str]:
    if method == "markdown":
        chunks = pymupdf4llm.to_markdown(doc, page_chunks=True)
        texts = [chunk["text"] for chunk in chunks]
    elif method == "text":
        texts = [page.get_text("text", sort=False) for page in doc]
    else:
        raise ValueError(f"Unknown extraction method: {method}")

    if len(texts) != doc.page_count:
        raise RuntimeError(
            f"Expected {doc.page_count} pages, extractor returned {len(texts)}"
        )
    return texts


def parse_pdf(path: str | Path, method: ExtractionMethod = "markdown") -> ParsedDocument:
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {path.name}")

    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise ValueError(f"Could not open PDF {path.name}: {exc}") from exc

    with doc:
        if doc.needs_pass:
            raise ValueError(f"PDF is password-protected: {path.name}")

        texts = _extract_pages(doc, method)
        pages = [PageContent(page_number=i + 1, text=t) for i, t in enumerate(texts)]
        metadata = {k: v for k, v in (doc.metadata or {}).items() if v}

        return ParsedDocument(
            document_id=compute_document_id(path),
            filename=path.name,
            page_count=doc.page_count,
            method=method,
            pages=pages,
            metadata=metadata,
        )


if __name__ == "__main__":
    import sys
    import time

    file_path = sys.argv[1]
    method = sys.argv[2] if len(sys.argv) > 2 else "markdown"

    start = time.perf_counter()
    parsed = parse_pdf(file_path, method=method)
    elapsed = time.perf_counter() - start

    print(f"File:         {parsed.filename}")
    print(f"Method:       {parsed.method}")
    print(f"Time:         {elapsed:.2f}s")
    print(f"Document ID:  {parsed.document_id}")
    print(f"Pages:        {parsed.page_count}")
    print(f"Characters:   {parsed.total_characters:,}")
    print(f"Empty pages:  {parsed.empty_pages or 'none'}")
    print(f"Title:        {parsed.metadata.get('title', '-')}")

    preview_page = parsed.pages[min(2, parsed.page_count - 1)]
    print(f"\n--- Page {preview_page.page_number} preview (first 500 chars) ---")
    print(preview_page.text[:500])