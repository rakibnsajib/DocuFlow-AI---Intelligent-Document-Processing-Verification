"""Generate deterministic, labeled integration fixtures; no production documents."""
import json
from pathlib import Path

import fitz
import pandas as pd
import xlwt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
ROOT.mkdir(parents=True, exist_ok=True)
FIELDS = {
    "invoice_number": "DEMO-2026-001",
    "invoice_date": "2026-12-12",
    "supplier_name": "Acme Office Supplies",
    "customer_name": "Northwind Trading",
    "subtotal": "100.00",
    "tax": "10.00",
    "total": "110.00",
    "currency": "USD",
}
LINES = [
    "INVOICE",
    "Invoice Number: DEMO-2026-001",
    "Invoice Date: 2026-12-12",
    "Supplier: Acme Office Supplies",
    "Customer: Northwind Trading",
    "Currency: USD",
    "Subtotal: 100.00",
    "Tax: 10.00",
    "Total: 110.00",
]

pdf = fitz.open()
page = pdf.new_page()
page.insert_text((50, 60), "\n".join(LINES), fontsize=14)
pdf.save(ROOT / "invoice.pdf")
pdf.close()

font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 32)
image = Image.new("RGB", (1100, 680), "white")
draw = ImageDraw.Draw(image)
for index, line in enumerate(LINES):
    draw.text((45, 35 + index * 64), line, fill="black", font=font)
image.save(ROOT / "invoice.png")
image.save(ROOT / "invoice.jpg", quality=95)
image.save(ROOT / "invoice.tiff")

pd.DataFrame([[label, value] for label, value in [
    ("Invoice Number", FIELDS["invoice_number"]),
    ("Invoice Date", FIELDS["invoice_date"]),
    ("Supplier", FIELDS["supplier_name"]),
    ("Customer", FIELDS["customer_name"]),
    ("Currency", FIELDS["currency"]),
    ("Subtotal", FIELDS["subtotal"]),
    ("Tax", FIELDS["tax"]),
    ("Total", FIELDS["total"]),
]]).to_excel(ROOT / "invoice.xlsx", index=False, header=False)

book = xlwt.Workbook()
sheet = book.add_sheet("Invoice")
for index, line in enumerate(LINES[1:]):
    label, value = line.split(": ", 1)
    sheet.write(index, 0, label)
    sheet.write(index, 1, value)
book.save(str(ROOT / "invoice.xls"))

(ROOT / "invoice.csv").write_text("\n".join(f"{line.split(': ', 1)[0]},{line.split(': ', 1)[1]}" for line in LINES[1:]) + "\n", encoding="utf-8")

with (ROOT / "manifest.jsonl").open("w", encoding="utf-8") as output:
    for name in ("invoice.pdf", "invoice.jpg", "invoice.png", "invoice.tiff", "invoice.xlsx", "invoice.xls", "invoice.csv"):
        output.write(json.dumps({"file": name, "expected": FIELDS}) + "\n")
