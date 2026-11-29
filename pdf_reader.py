from pypdf import PdfReader


MAX_PDF_PAGES = 100
MAX_TEXT_LENGTH = 40000


def extract_pdf_text(file):
    try:
        reader = PdfReader(file, strict=False)

        if reader.is_encrypted:
            return None, "Password-protected PDFs are not supported."

        if len(reader.pages) == 0:
            return None, "This PDF contains no pages."

        if len(reader.pages) > MAX_PDF_PAGES:
            return None, "PDF is too large. Maximum supported length is 100 pages."

        extracted_pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                extracted_pages.append(
                    f"\n--- Page {page_number} ---\n{text.strip()}"
                )

        document_text = "\n".join(extracted_pages).strip()

        if not document_text:
            return None, (
                "No readable text found. This may be a scanned PDF. "
                "Scanned PDF OCR is not supported."
            )

        return document_text[:MAX_TEXT_LENGTH], None

    except Exception as error:
        print(f"PDF extraction error: {type(error).__name__}: {error}")
        return None, "Unable to read this PDF. Please try another file."