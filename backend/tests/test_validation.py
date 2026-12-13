from app.schemas import Invoice, LineItem
from app.validation import cross_verify, money, validate


def test_financial_mismatch_and_duplicate():
    invoice = Invoice(invoice_number="A-1", invoice_date="2026-01-01", supplier_name="Supplier", subtotal="100.00", tax="5.00", total="104.00", currency="USD", line_items=[LineItem(description="Pen", quantity="2", unit_price="30", amount="60")])
    issues = validate(invoice, [Invoice(invoice_number="a-1", supplier_name="supplier")])
    assert "Subtotal minus discount plus shipping and tax differs from total" in issues
    assert "Line item amounts differ from subtotal" in issues
    assert "Duplicate supplier and invoice number" in issues


def test_cross_document_and_invalid_number():
    left = Invoice(invoice_number="A-1", total="100")
    right = Invoice(invoice_number="a-1", total="101")
    assert cross_verify(left, right) == ["total differs across documents"]
    assert money("NaN") is None


def test_discount_and_shipping_reconcile_total():
    invoice = Invoice(invoice_number="A-1", subtotal="1518.22", discount="607.29", shipping="72.43", tax="0", total="983.36")
    assert "Subtotal minus discount plus shipping and tax differs from total" not in validate(invoice)
    assert cross_verify(invoice, Invoice(invoice_number="A-1", discount="600", shipping="72.43")) == ["discount differs across documents"]


def test_null_tax_is_zero_only_for_total_validation():
    matching = Invoice(subtotal="100.00", tax=None, total="100.00")
    mismatched = Invoice(subtotal="100.00", tax=None, total="105.00")
    assert "Subtotal minus discount plus shipping and tax differs from total" not in validate(matching)
    assert "Subtotal minus discount plus shipping and tax differs from total" in validate(mismatched)
