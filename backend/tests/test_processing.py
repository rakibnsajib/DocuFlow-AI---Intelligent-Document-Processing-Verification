from pathlib import Path
from unittest.mock import patch

import fitz
import pandas as pd

from app.processing import (
    Segment,
    invoice_segments,
    ocr_image,
    parse_document,
    parse_tabular_invoices,
)


def test_pdf_pages_without_ocr(tmp_path: Path):
    path = tmp_path / "sample.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((50, 50), "Invoice Number: A-1\nSupplier: Example Company\nTotal: 25.00")
    pdf.save(path)
    pdf.close()
    pages = parse_document(path)
    assert len(pages) == 1
    assert "A-1" in pages[0].text


def test_spreadsheets_and_boundaries(tmp_path: Path):
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("invoice,total\nA-1,12.50", encoding="utf-8")
    xlsx_path = tmp_path / "sample.xlsx"
    with pd.ExcelWriter(xlsx_path) as writer:
        pd.DataFrame([["A-1", "12.50"]]).to_excel(writer, sheet_name="First", header=False, index=False)
        pd.DataFrame([["B-2", "20"]]).to_excel(writer, sheet_name="Second", header=False, index=False)
    assert "A-1" in parse_document(csv_path)[0].text
    assert len(parse_document(xlsx_path)) == 2
    groups = invoice_segments([Segment(1, "Invoice Number: A-1"), Segment(2, "Invoice Number: B-2")])
    assert len(groups) == 2


def test_image_ocr_path(tmp_path: Path):
    from PIL import Image

    path = tmp_path / "scan.png"
    Image.new("RGB", (20, 20), "white").save(path)
    with patch("app.processing.ocr_image", return_value="Invoice Number: OCR-1") as mock_ocr:
        result = parse_document(path)
    assert result[0].text == "Invoice Number: OCR-1"
    mock_ocr.assert_called_once()


def test_sideways_ocr_uses_orientation_with_invoice_labels():
    from PIL import Image

    image = Image.new("RGB", (20, 10), "white")
    with patch("app.processing._ocr_once", side_effect=["0000\ntunowy", "noise", "Invoice number\nA-1\nTotal\n100", "noise"]) as scan:
        assert ocr_image(image) == "Invoice number\nA-1\nTotal\n100"
    assert scan.call_count == 4


def test_corrupt_pdf_raises(tmp_path: Path):
    import pytest

    path = tmp_path / "broken.pdf"
    path.write_bytes(b"%PDF broken")
    with pytest.raises(fitz.FileDataError):
        parse_document(path)


def test_empty_pdf_fails_instead_of_completing_without_invoices(tmp_path: Path):
    import pytest

    path = tmp_path / "empty.pdf"
    path.write_bytes(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\n%%EOF\n")
    with pytest.raises(ValueError, match="no pages"):
        parse_document(path)


def test_multisheet_invoice_rows_join_by_identifier(tmp_path: Path):
    path = tmp_path / "invoices.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame([
            {"Invoice number": "A-1", "Invoice date": "2026-12-01", "Subtotal": "100", "Tax": "0", "Total": "100"},
            {"Invoice number": "B-2", "Invoice date": "2026-12-02", "Subtotal": "200", "Tax": None, "Total": "200"},
        ]).to_excel(writer, sheet_name="Invoices", index=False)
        pd.DataFrame([
            {"Invoice number": "A-1", "Description": "Paper", "Quantity": "2", "Unit price": "50", "Amount": "100"},
            {"Invoice number": "B-2", "Description": "Ink", "Quantity": "1", "Unit price": "200", "Amount": "200"},
        ]).to_excel(writer, sheet_name="Line items", index=False)
    invoices = parse_tabular_invoices(path)
    assert [invoice.invoice_number for invoice in invoices] == ["A-1", "B-2"]
    assert invoices[0].tax == "0"
    assert invoices[1].tax is None
    assert invoices[0].line_items[0].description == "Paper"
    assert invoices[1].source_pages == [1, 2]


def test_repeated_csv_header_fields_make_one_invoice_per_identifier(tmp_path: Path):
    path = tmp_path / "invoices.csv"
    path.write_text("Invoice number,Subtotal,Tax,Total,Description,Quantity,Unit price,Amount\n"
                    "A-1,100,0,100,Paper,2,25,50\nA-1,100,0,100,Pens,5,10,50\n"
                    "B-2,200,,200,Ink,1,200,200\n", encoding="utf-8")
    invoices = parse_tabular_invoices(path)
    assert len(invoices) == 2
    assert len(invoices[0].line_items) == 2
    assert invoices[1].tax is None


def test_continuation_pages_with_same_invoice_id_stay_together():
    pages = [Segment(1, "INVOICE\nInvoice number\nA-1\nItem one"),
             Segment(2, "INVOICE\nInvoice number\nA-1\nItem two"),
             Segment(3, "INVOICE\nInvoice number\nB-2\nItem three")]
    assert [[page.page for page in group] for group in invoice_segments(pages)] == [[1, 2], [3]]
