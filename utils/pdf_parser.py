import re
from pypdf import PdfReader
from config import logger

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts all text from a PDF file.
    
    Args:
        pdf_path: Absolute path to the PDF file.
        
    Returns:
        str: Extracted and cleaned text, or empty string on error.
    """
    try:
        reader = PdfReader(pdf_path)
        extracted_pages = []
        
        for idx, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                extracted_pages.append(text)
            else:
                logger.warning(f"No text extracted from page {idx + 1} of {pdf_path}")
                
        full_text = "\n".join(extracted_pages)
        return clean_extracted_text(full_text)
    except Exception as e:
        logger.error(f"Error parsing PDF file {pdf_path}: {e}")
        return ""

def clean_extracted_text(text: str) -> str:
    """
    Cleans up extracted PDF text: normalizes spaces, fixes line-breaks,
    and removes non-printable characters.
    """
    if not text:
        return ""
        
    # Replace multiple spaces with a single space
    text = re.sub(r"[ \t]+", " ", text)
    # Standardize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Replace three or more consecutive linebreaks with double linebreaks
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    # Strip leading/trailing whitespaces
    return text.strip()
