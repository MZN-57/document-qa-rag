"""Tests for ingestion/cleaning.py. Each test covers one cleaning rule."""

from document_qa_rag.ingestion.cleaning import clean_document, clean_page_text
from document_qa_rag.ingestion.pdf_parser import PageContent, ParsedDocument


def test_removes_figure_picture_text():
    text = (
        "Intro paragraph.\n\n"
        "<!-- Start of picture text -->o0 a0 o1<br>reward<!-- End of picture text -->\n\n"
        "**Figure 1.** Caption stays."
    )
    cleaned = clean_page_text(text)
    assert "o0 a0 o1" not in cleaned
    assert "picture text" not in cleaned
    assert "Intro paragraph." in cleaned
    assert "**Figure 1.** Caption stays." in cleaned


def test_keeps_numbered_equation_inside_picture_block():
    text = (
        "we add this prediction as an auxiliary objective:\n\n"
        "<!-- Start of picture text -->\nL ( θ ) = L RL( θ ) + λL OSCP( θ ) . (1)<br>"
        "<!-- End of picture text -->\n\nThe policy loss improves action selection."
    )
    cleaned = clean_page_text(text)
    assert "L ( θ ) = L RL( θ ) + λL OSCP( θ ) . (1)" in cleaned
    assert "picture text" not in cleaned
    assert "<br>" not in cleaned


def test_picture_removal_is_not_greedy():
    # Text between two figures must survive (this is why the regex uses .*? not .*)
    text = (
        "<!-- Start of picture text -->fig A<!-- End of picture text -->"
        "Important text between figures."
        "<!-- Start of picture text -->fig B<!-- End of picture text -->"
    )
    assert clean_page_text(text) == "Important text between figures."


def test_removes_superscripts():
    assert clean_page_text("Yaoyin Zhang<sup>1</sup><sup>_,_2</sup> and Tu") == "Yaoyin Zhang and Tu"


def test_replaces_br_with_space():
    assert clean_page_text("reward<br>Environment") == "reward Environment"


def test_joins_numbers_split_by_markdown_emphasis():
    row = "|GRPO + OSCP|**84**_._**6**|_−_31_._3|40.6|"
    assert clean_page_text(row) == "|GRPO + OSCP|**84.6**|−31.3|40.6|"


def test_removes_trailing_page_number():
    assert clean_page_text("last sentence of the page \n\n12 \n\n") == "last sentence of the page"


def test_keeps_numbers_inside_text():
    text = "We trained for 12 epochs.\n\n12\n\nNext paragraph."
    # Only a number at the very END of the page is a page number
    assert clean_page_text(text) == text


def test_collapses_extra_blank_lines_and_trailing_spaces():
    assert clean_page_text("line one   \n\n\n\n\nline two") == "line one\n\nline two"


def test_clean_document_keeps_page_numbers_and_original():
    raw = ParsedDocument(
        document_id="abc",
        filename="x.pdf",
        page_count=2,
        method="markdown",
        pages=[PageContent(1, "Hello<sup>1</sup>\n\n1"), PageContent(2, "World\n\n2")],
    )
    cleaned = clean_document(raw)

    assert [p.page_number for p in cleaned.pages] == [1, 2]
    assert [p.text for p in cleaned.pages] == ["Hello", "World"]
    assert raw.pages[0].text == "Hello<sup>1</sup>\n\n1"  # original untouched