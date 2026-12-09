"""Compare PDF text extraction methods on one page, side by side."""

import sys
from pathlib import Path

import pymupdf

try:
    import pymupdf.layout  # noqa: F401  (enables layout analysis in pymupdf4llm if available)
except ImportError:
    pass

import pymupdf4llm

pdf_path = Path(sys.argv[1])
page_index = int(sys.argv[2]) if len(sys.argv) > 2 else 2  # 0-based: 2 = page 3

out_dir = Path("data/processed/extraction_comparison")
out_dir.mkdir(parents=True, exist_ok=True)

with pymupdf.open(pdf_path) as doc:
    page = doc[page_index]
    results = {
        "sort_true": page.get_text("text", sort=True),
        "sort_false": page.get_text("text", sort=False),
    }

results["pymupdf4llm"] = pymupdf4llm.to_markdown(str(pdf_path), pages=[page_index])

for name, text in results.items():
    ext = "md" if name == "pymupdf4llm" else "txt"
    out_file = out_dir / f"page{page_index + 1}_{name}.{ext}"
    out_file.write_text(text, encoding="utf-8")

    print(f"\n{'=' * 20} {name} ({len(text):,} chars) -> {out_file}")
    print(text[:600])