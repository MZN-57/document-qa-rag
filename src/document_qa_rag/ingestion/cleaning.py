"""Clean text extracted by pymupdf4llm before chunking.

Each rule targets noise observed in real parser output (see docs/experiments.md).
"""

from __future__ import annotations

import re
from dataclasses import replace

from document_qa_rag.ingestion.pdf_parser import PageContent, ParsedDocument

# Text the parser found inside figures. Figures become noise, but display
# equations are also detected as "pictures", so we keep short blocks that
# carry an equation number like "(1)".
PICTURE_TEXT = re.compile(
    r"<!--\s*Start of picture text\s*-->(.*?)<!--\s*End of picture text\s*-->",
    flags=re.DOTALL | re.IGNORECASE,
)
EQUATION_TAG = re.compile(r"\(\d{1,3}\)")
MAX_EQUATION_CHARS = 300

# Superscripts: affiliation numbers and footnote markers (e.g. Zhang<sup>1</sup>).
SUPERSCRIPT = re.compile(r"<sup>.*?</sup>", flags=re.DOTALL | re.IGNORECASE)
LINE_BREAK_TAG = re.compile(r"<br\s*/?>", flags=re.IGNORECASE)

# Markdown emphasis that splits numbers in tables: **84**_._**6** -> 84.6, _−_31 -> −31
SPLIT_DECIMAL = re.compile(r"(\d)(?:\*\*|_)*\.(?:\*\*|_)*(\d)")
ITALIC_SYMBOL = re.compile(r"_([−+×=<>≤≥])_")

# A page that ends with a bare number on its own line: the printed page number.
TRAILING_PAGE_NUMBER = re.compile(r"\n\s*\d{1,4}\s*$")
TRAILING_SPACES = re.compile(r"[ \t]+$", flags=re.MULTILINE)
EXTRA_BLANK_LINES = re.compile(r"\n{3,}")


def _keep_equations_drop_figures(match: re.Match[str]) -> str:
    body = match.group(1).strip()
    if len(body) <= MAX_EQUATION_CHARS and EQUATION_TAG.search(body):
        return "\n\n" + LINE_BREAK_TAG.sub(" ", body).strip() + "\n\n"
    return ""


def clean_page_text(text: str) -> str:
    text = PICTURE_TEXT.sub(_keep_equations_drop_figures, text)
    text = SUPERSCRIPT.sub("", text)
    text = LINE_BREAK_TAG.sub(" ", text)
    text = ITALIC_SYMBOL.sub(r"\1", text)
    text = SPLIT_DECIMAL.sub(r"\1.\2", text)
    text = TRAILING_SPACES.sub("", text)
    text = TRAILING_PAGE_NUMBER.sub("", text.rstrip())
    text = EXTRA_BLANK_LINES.sub("\n\n", text)
    return text.strip()


def clean_document(doc: ParsedDocument) -> ParsedDocument:
    """Return a new ParsedDocument with cleaned pages. The original is unchanged."""
    pages = [PageContent(p.page_number, clean_page_text(p.text)) for p in doc.pages]
    return replace(doc, pages=pages)


if __name__ == "__main__":
    import sys

    from document_qa_rag.ingestion.pdf_parser import parse_pdf

    raw = parse_pdf(sys.argv[1])
    cleaned = clean_document(raw)

    blocks = [m.group(1).strip() for p in raw.pages for m in PICTURE_TEXT.finditer(p.text)]
    equations = sum(len(b) <= MAX_EQUATION_CHARS and bool(EQUATION_TAG.search(b)) for b in blocks)

    def count(pattern: re.Pattern[str], d: ParsedDocument) -> int:
        return sum(len(pattern.findall(p.text)) for p in d.pages)

    split_numbers = re.compile(r"\d(?:\*\*|_)+\.|\.(?:\*\*|_)+\d")

    print(f"Characters:        {raw.total_characters:,} -> {cleaned.total_characters:,}")
    print(f"Picture blocks:    {len(blocks)} ({equations} equations kept, {len(blocks) - equations} figures removed)")
    print(f"<sup> tags:        {count(SUPERSCRIPT, raw)} -> {count(SUPERSCRIPT, cleaned)}")
    print(f"<br> tags:         {count(LINE_BREAK_TAG, raw)} -> {count(LINE_BREAK_TAG, cleaned)}")
    print(f"Split numbers:     {count(split_numbers, raw)} -> {count(split_numbers, cleaned)}")
    leftover = [p.page_number for p in cleaned.pages if "picture text" in p.text.lower()]
    print(f"Leftover picture markers on pages: {leftover or 'none'}")
    print(f"Empty pages after cleaning: {cleaned.empty_pages or 'none'}")