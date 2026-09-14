"""
Extract plain text from uploaded business documents (PDF, DOCX, TXT/MD, CSV, XLSX).
"""

import csv
import io

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

MAX_DOC_CHARS = 15000
SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md", ".csv", ".xlsx")


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((page.extract_text() or "") for page in reader.pages[:40])
    elif name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        text = "\n".join(p.text for p in doc.paragraphs)
    elif name.endswith((".txt", ".md")):
        text = data.decode("utf-8", errors="ignore")
    elif name.endswith(".csv"):
        rows = csv.reader(io.StringIO(data.decode("utf-8", errors="ignore")))
        text = "\n".join(", ".join(r) for _, r in zip(range(300), rows))
    elif name.endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        lines = []
        for ws in wb.worksheets[:3]:
            for row in ws.iter_rows(max_row=300, values_only=True):
                lines.append(", ".join(str(c) for c in row if c is not None))
        text = "\n".join(lines)
    else:
        raise ValueError(f"Unsupported file type: {filename}. Supported: {', '.join(SUPPORTED_EXTENSIONS)}")
    return text.strip()[:MAX_DOC_CHARS]
