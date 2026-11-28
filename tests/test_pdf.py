from pathlib import Path

import fitz
import pytest

from src.services.pdf_processor import extract_pdf_text


ROOT = Path(__file__).resolve().parents[1]

DOCUMENTS = ROOT / "data/cases/documents"


# ==================================================
# 1. VALID SYNTHETIC PDF TESTS
# ==================================================

@pytest.mark.parametrize(
    "case_number",
    range(1, 11)
)
def test_synthetic_pdf_extraction(case_number):

    case_id = f"AUTH-2026-{case_number:05d}"

    pdf_path = DOCUMENTS / f"{case_id}.pdf"

    result = extract_pdf_text(str(pdf_path))

    assert result["page_count"] >= 1

    assert result["character_count"] > 0

    assert case_id in result["text"]

    assert result["character_count"] == len(
        result["text"]
    )


# ==================================================
# 2. CONTROLLED PDF GENERATION
# ==================================================

def create_pdf(path, texts):

    with fitz.open() as document:

        for text in texts:

            page = document.new_page()

            if text:
                page.insert_text(
                    (72, 72),
                    text
                )

        document.save(str(path))

    return path


def test_single_page_pdf(tmp_path):

    path = create_pdf(
        tmp_path / "single.pdf",
        ["ClaimGuard AI synthetic authorization"]
    )

    result = extract_pdf_text(str(path))

    assert result["page_count"] == 1

    assert "ClaimGuard AI" in result["text"]


def test_multiple_page_pdf(tmp_path):

    path = create_pdf(
        tmp_path / "multiple.pdf",
        [
            "Authorization request",
            "Provider order",
            "Clinical documentation"
        ]
    )

    result = extract_pdf_text(str(path))

    assert result["page_count"] == 3

    assert "Authorization request" in result["text"]

    assert "Provider order" in result["text"]

    assert "Clinical documentation" in result["text"]


def test_character_count(tmp_path):

    path = create_pdf(
        tmp_path / "characters.pdf",
        ["Synthetic healthcare document"]
    )

    result = extract_pdf_text(str(path))

    assert result["character_count"] == len(
        result["text"]
    )


# ==================================================
# 3. INVALID DOCUMENT TESTS
# ==================================================

def test_nonexistent_pdf(tmp_path):

    path = tmp_path / "missing.pdf"

    with pytest.raises(
        (FileNotFoundError, ValueError)
    ):
        extract_pdf_text(str(path))


def test_unsupported_file_extension(tmp_path):

    path = tmp_path / "authorization.txt"

    path.write_text(
        "This is not a PDF.",
        encoding="utf-8"
    )

    with pytest.raises(ValueError):
        extract_pdf_text(str(path))


def test_corrupted_pdf(tmp_path):

    path = tmp_path / "corrupted.pdf"

    path.write_bytes(
        b"This is not valid PDF content."
    )

    with pytest.raises(
        (ValueError, RuntimeError)
    ):
        extract_pdf_text(str(path))


def test_blank_pdf(tmp_path):

    path = create_pdf(
        tmp_path / "blank.pdf",
        [""]
    )

    with pytest.raises(ValueError):
        extract_pdf_text(str(path))


def test_empty_file(tmp_path):

    path = tmp_path / "empty.pdf"

    path.write_bytes(b"")

    with pytest.raises(
        (ValueError, RuntimeError)
    ):
        extract_pdf_text(str(path))


# ==================================================
# 4. DOCUMENT SAFETY LIMITS
# ==================================================

def test_oversized_pdf(tmp_path):

    path = tmp_path / "oversized.pdf"

    with path.open("wb") as file:

        file.truncate(
            11 * 1024 * 1024
        )

    with pytest.raises(ValueError):
        extract_pdf_text(str(path))


def test_excessive_page_count(tmp_path):

    path = create_pdf(
        tmp_path / "too_many_pages.pdf",
        ["Synthetic authorization"] * 31
    )

    with pytest.raises(ValueError):
        extract_pdf_text(str(path))


def test_encrypted_pdf(tmp_path):

    path = tmp_path / "encrypted.pdf"

    with fitz.open() as document:

        page = document.new_page()

        page.insert_text(
            (72, 72),
            "Protected synthetic document"
        )

        document.save(
            str(path),
            encryption=fitz.PDF_ENCRYPT_AES_256,
            owner_pw="test-owner-password",
            user_pw="test-user-password"
        )

    with pytest.raises(
        (ValueError, RuntimeError)
    ):
        extract_pdf_text(str(path))
