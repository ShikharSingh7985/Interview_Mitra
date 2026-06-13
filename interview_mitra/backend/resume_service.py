def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is not installed. Install requirements.txt and try again.") from exc

    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as document:
            text = "\n".join(page.get_text("text") for page in document)
    except Exception as exc:
        raise RuntimeError("Could not read this PDF. Please upload a valid resume PDF.") from exc

    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not cleaned:
        raise RuntimeError("No readable text was found in this PDF.")
    return cleaned

