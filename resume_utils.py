# resume_utils.py
from __future__ import annotations

import os
from typing import Tuple
from pypdf import PdfReader
import docx2txt

TEXT_EXTS = {".txt"}
PDF_EXTS = {".pdf"}
DOCX_EXTS = {".docx", ".doc"}

def _read_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def _read_pdf(path: str) -> str:
    text = []
    reader = PdfReader(path)
    for page in reader.pages:
        text.append(page.extract_text() or "")
    return "\n".join(text).strip()

def _read_docx(path: str) -> str:
    # docx2txt also handles old .doc in many cases
    return (docx2txt.process(path) or "").strip()

def extract_text_from_file(path: str) -> Tuple[str, str]:
    """
    Returns (text, detected_type) where detected_type is 'pdf'|'docx'|'txt'|'unknown'
    """
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in PDF_EXTS:
            return _read_pdf(path), "pdf"
        if ext in DOCX_EXTS:
            return _read_docx(path), "docx"
        if ext in TEXT_EXTS:
            return _read_txt(path), "txt"
        # fallback: try pdf first then txt
        try:
            return _read_pdf(path), "pdf?"
        except Exception:
            return _read_txt(path), "txt?"
    except Exception:
        return "", "unknown"
