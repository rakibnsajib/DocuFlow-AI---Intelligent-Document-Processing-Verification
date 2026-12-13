"""Page-aware parsers. OCR dependencies load only when a page requires OCR."""
import io
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass
class Segment:
    page: int
    text: str


@lru_cache(maxsize=1)
def ocr_engine():
    from paddleocr import PaddleOCR

    return PaddleOCR(
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="PP-OCRv5_mobile_rec",
    )


def _ocr_once(image):
    import cv2
    import numpy as np

    pixels = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    result = ocr_engine().predict(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    lines = []
    for page in result:
        lines.extend(str(x) for x in page.get("rec_texts", []) if x)
    return "\n".join(lines)


def ocr_image(image):
    text = _ocr_once(image)
    anchors = re.compile(r"\b(?:invoice|subtotal|total|tax|amount|quantity|description|date)\b", re.IGNORECASE)
    if anchors.search(text):
        return text
    # A sideways scan can contain many OCR tokens but no readable invoice words.
    # Try the other orientations and keep only the text with more field labels.
    best_text, best_score = text, 0
    for angle in (90, 270, 180):
        candidate = _ocr_once(image.rotate(angle, expand=True))
        score = len(anchors.findall(candidate))
        if score > best_score:
            best_text, best_score = candidate, score
    return best_text


def parse_pdf(path: Path, progress=None):
    import fitz
    from PIL import Image

    segments = []
    with fitz.open(path) as pdf:
        if pdf.is_encrypted:
            raise ValueError("Password-protected PDF is unsupported")
        total = len(pdf)
        if not total:
            raise ValueError("PDF contains no pages")
        for index, page in enumerate(pdf):
            text = page.get_text("text").strip()
            if len(text) < 30:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                text = ocr_image(image)
            segments.append(Segment(index + 1, text))
            if progress:
                progress(index + 1, total)
    return segments


def parse_image(path: Path, progress=None):
    from PIL import Image, ImageSequence

    with Image.open(path) as image:
        segments = [Segment(i + 1, ocr_image(frame)) for i, frame in enumerate(ImageSequence.Iterator(image))]
    if progress:
        progress(len(segments), len(segments))
    return segments


def parse_spreadsheet(path: Path, progress=None):
    import pandas as pd

    suffix = path.suffix.lower()
    sheets = pd.read_excel(path, sheet_name=None, header=None, dtype=str) if suffix in {".xls", ".xlsx"} else {"CSV": pd.read_csv(path, header=None, dtype=str, encoding="utf-8-sig", on_bad_lines="error")}
    segments = []
    for index, (name, frame) in enumerate(sheets.items(), 1):
        lines = [" | ".join(str(cell) for cell in row if pd.notna(cell)) for row in frame.itertuples(index=False, name=None)]
        segments.append(Segment(index, f"Sheet: {name}\n" + "\n".join(lines)))
        if progress:
            progress(index, len(sheets))
    return segments


def parse_document(path: Path, progress=None):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(path, progress)
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        return parse_image(path, progress)
    if suffix in {".csv", ".xls", ".xlsx"}:
        return parse_spreadsheet(path, progress)
    raise ValueError("Unsupported file type")


def invoice_segments(pages: list[Segment], max_chars=12000):
    """Keep page references; split at explicit invoice headings or number labels."""
    groups = []
    current = []
    size = 0
    current_id = None
    for page in pages:
        starts_invoice = bool(re.search(r"(?im)^\s*(invoice\s*(?:number|no\.?|#)|tax invoice)\b", page.text))
        invoice_id = page_invoice_number(page.text)
        new_invoice = starts_invoice and (not current_id or not invoice_id or current_id != invoice_id)
        if current and (new_invoice or size + len(page.text) > max_chars):
            groups.append(current)
            current, size = [], 0
            current_id = None
        current.append(page)
        size += len(page.text)
        current_id = invoice_id or current_id
    if current:
        groups.append(current)
    return groups


def page_invoice_number(text: str) -> str | None:
    match = re.search(r"(?im)^\s*invoice\s*(?:number|no\.?|#)\s*:?\s*(?:\n\s*)?([^\n|]+)", text)
    return match.group(1).strip() if match else None


def parse_tabular_invoices(path: Path):
    """Extract explicitly headed invoice rows and their line items from tables.

    Returns None for unrecognized layouts so the normal text/AI route can handle
    them. Never fills an absent field by calculation or from another document.
    """
    import pandas as pd

    from .schemas import Invoice, LineItem

    suffix = path.suffix.lower()
    if suffix not in {".csv", ".xls", ".xlsx"}:
        return None
    tables = (pd.read_excel(path, sheet_name=None, dtype=str)
              if suffix in {".xls", ".xlsx"} else
              {"CSV": pd.read_csv(path, dtype=str, encoding="utf-8-sig", on_bad_lines="error")})
    fields = {"invoice number": "invoice_number", "invoice date": "invoice_date",
              "supplier name": "supplier_name", "customer name": "customer_name",
              "currency": "currency", "subtotal": "subtotal", "discount": "discount",
              "shipping": "shipping", "tax": "tax", "total": "total"}
    item_fields = {"description": "description", "quantity": "quantity",
                   "unit price": "unit_price", "amount": "amount"}
    invoices = {}
    for sheet_number, frame in enumerate(tables.values(), 1):
        frame.columns = [re.sub(r"\s+", " ", str(column).strip()).casefold() for column in frame.columns]
        if "invoice number" not in frame.columns:
            return None
        for row in frame.to_dict(orient="records"):
            def cell(key, source=row):
                value = source.get(key)
                return str(value).strip() if pd.notna(value) and str(value).strip() else None

            invoice_id = cell("invoice number")
            if not invoice_id:
                return None
            invoice = invoices.get(invoice_id)
            if invoice is None:
                invoice = Invoice(invoice_number=invoice_id)
                invoices[invoice_id] = invoice
            if sheet_number not in invoice.source_pages:
                invoice.source_pages.append(sheet_number)
            for column, field in fields.items():
                value = cell(column)
                if value is not None:
                    previous = getattr(invoice, field)
                    if previous is not None and previous != value:
                        return None
                    setattr(invoice, field, value)
            if any(cell(key) for key in item_fields):
                invoice.line_items = invoice.line_items or []
                invoice.line_items.append(LineItem(**{field: cell(column) for column, field in item_fields.items()}))
    return list(invoices.values()) if invoices else None
