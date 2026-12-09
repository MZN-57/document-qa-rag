"""PDF parsing with PyMuPDF: extract text page by page, with metadata."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf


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


def parse_pdf(path: str | Path) -> ParsedDocument:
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

        pages = [
            PageContent(page_number=i + 1, text=page.get_text("text", sort=True))
            for i, page in enumerate(doc)
        ]
        metadata = {k: v for k, v in (doc.metadata or {}).items() if v}

        return ParsedDocument(
            document_id=compute_document_id(path),
            filename=path.name,
            page_count=doc.page_count,
            pages=pages,
            metadata=metadata,
        )


if __name__ == "__main__":
    import sys

    parsed = parse_pdf(sys.argv[1])

    print(f"File:         {parsed.filename}")
    print(f"Document ID:  {parsed.document_id}")
    print(f"Pages:        {parsed.page_count}")
    print(f"Characters:   {parsed.total_characters:,}")
    print(f"Empty pages:  {parsed.empty_pages or 'none'}")
    print(f"Title:        {parsed.metadata.get('title', '-')}")
    print("\n--- Page 1 preview (first 500 chars) ---")
    print(parsed.pages[0].text[:500])