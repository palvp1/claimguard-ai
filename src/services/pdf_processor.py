from pathlib import Path

import pymupdf


MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 30
MAX_TEXT_LENGTH = 60000


def extract_pdf_text(file_path):

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"PDF not found: {path}"
        )

    if path.suffix.lower() != ".pdf":
        raise ValueError(
            "Only PDF documents are supported."
        )

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError(
            "PDF exceeds the 10 MB size limit."
        )

    pages = []

    with pymupdf.open(str(path)) as document:

        if document.needs_pass:
            raise ValueError(
                "Encrypted PDFs are not supported."
            )

        page_count = len(document)

        if page_count > MAX_PAGES:
            raise ValueError(
                "PDF exceeds the 30-page limit."
            )

        for page_number, page in enumerate(
            document,
            start=1
        ):

            text = page.get_text().strip()

            if text:
                pages.append(
                    f"[PAGE {page_number}]\n{text}"
                )

    combined_text = "\n\n".join(pages)

    if not combined_text.strip():
        raise ValueError(
            "No extractable text found. "
            "Scanned PDFs require OCR."
        )

    if len(combined_text) > MAX_TEXT_LENGTH:
        raise ValueError(
            "Extracted text exceeds processing limit."
        )

    return {
        "source_file": path.name,
        "page_count": page_count,
        "text": combined_text,
        "character_count": len(combined_text)
    }
