
from pypdf import PdfReader


def extract_pdf_text(file):

    try:
        reader = PdfReader(file)

        if reader.is_encrypted:
            return None, "Password-protected PDFs are not supported yet."

        if len(reader.pages) > 100:
            return None, "PDF is too large. Maximum supported length is 100 pages."

        extracted_text = []

        for page_number, page in enumerate(reader.pages, start=1):

            text = page.extract_text()

            if text:
                extracted_text.append(
                    f"\n--- Page {page_number} ---\n{text}"
                )

        document_text = "\n".join(extracted_text).strip()

        if not document_text:
            return None, "No readable text found. This may be a scanned PDF."

        if len(document_text) > 40000:
            document_text = document_text[:40000]

        return document_text, None

    except Exception as error:
        print("PDF Extraction Error:", error)
        return None, "Unable to read this PDF. Please try another file."
