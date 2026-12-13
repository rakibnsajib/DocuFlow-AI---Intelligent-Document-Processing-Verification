from unittest.mock import patch

from app.extraction import (
    ExtractionInvoice,
    extract_invoice,
    grounded_currency,
    grounded_date,
    grounded_tax,
    grounded_total_block,
)


def test_unsupported_model_values_are_cleared():
    class FakeChain:
        def invoke(self, _):
            return ExtractionInvoice(invoice_number="invented", total="999.00", supplier_name="made up", line_items=[{"description": "fictional item", "quantity": "2", "unit_price": "88", "amount": "176"}])

    with patch("app.extraction.chain", return_value=FakeChain()):
        result = extract_invoice("Invoice Number: A-1\nTotal: 12.00", [1])
    assert result.invoice_number is None
    assert result.total is None
    assert result.supplier_name is None
    assert result.line_items is None
    assert result.source_pages == [1]


def test_textual_invoice_date_is_grounded_and_normalized():
    text = "[Page 1]\nINVOICE\n# 49650\nFeb 26 2013\nStandard Class\nDate:\nShip Mode:\nOrder ID: SG-2013-EH4005111-41331"

    class FakeChain:
        def invoke(self, _):
            return ExtractionInvoice(invoice_number="49650", invoice_date="2013-02-26")

    with patch("app.extraction.chain", return_value=FakeChain()):
        result = extract_invoice(text, [1])
    assert result.invoice_date == "2013-02-26"
    assert grounded_date(None, text) == "2013-02-26"


def test_date_fallback_rejects_ambiguous_or_unlabeled_values():
    assert grounded_date(None, "Date: 04/05/2013") is None
    assert grounded_date(None, "Feb 26 2013") is None
    assert grounded_date(None, "Date: Feb 26 2013\nDue: Mar 26 2013") is None


def test_dollar_symbol_grounds_usd_on_invoice():
    text = "INVOICE\n# 6474\nBalance Due: $983.36\nTotal: $983.36"

    class FakeChain:
        def invoke(self, _):
            return ExtractionInvoice(invoice_number="6474", currency="USD", total="983.36")

    with patch("app.extraction.chain", return_value=FakeChain()):
        result = extract_invoice(text, [1])
    assert result.currency == "USD"
    assert grounded_currency(None, text) == "USD"


def test_currency_rule_respects_explicit_non_usd_and_missing_symbols():
    assert grounded_currency(None, "Total: C$12.00") is None
    assert grounded_currency("USD", "Currency: CAD\nTotal: $12.00") is None
    assert grounded_currency("CAD", "Currency: CAD\nTotal: $12.00") == "CAD"
    assert grounded_currency(None, "Total: 12.00") is None


def test_missing_tax_stays_null_even_if_model_guesses_other_amount():
    class FakeChain:
        def invoke(self, _):
            return ExtractionInvoice(tax="12.00")

    with patch("app.extraction.chain", return_value=FakeChain()):
        result = extract_invoice("Subtotal: 12.00\nTotal: 12.00", [1])
    assert result.tax is None


def test_tax_field_present_or_source_unreadable_does_not_default():
    assert grounded_tax(None, "Sales Tax: unreadable\nTotal: 12.00") is None
    assert grounded_tax(None, "VAT: unreadable\nTotal: 12.00") is None
    assert grounded_tax(None, "   ") is None
    assert grounded_tax("1.50", "GST: 1.50\nTotal: 12.00") == "1.50"


def test_discount_and_shipping_are_grounded_and_require_labels():
    class FakeChain:
        def invoke(self, _):
            return ExtractionInvoice(discount="607.29", shipping="72.43", subtotal="1518.22", total="983.36")

    text = "Subtotal: $1,518.22\nDiscount (40%): $607.29\nShipping: $72.43\nTotal: $983.36"
    with patch("app.extraction.chain", return_value=FakeChain()):
        result = extract_invoice(text, [1])
        unlabeled = extract_invoice("Subtotal: $1,518.22\n$607.29\n$72.43\nTotal: $983.36", [1])
    assert result.discount == "607.29"
    assert result.shipping == "72.43"
    assert unlabeled.discount is None
    assert unlabeled.shipping is None


def test_amounts_before_totals_labels_are_read_only_when_reconciled():
    text = "Item amount\n$1,518.22\n$607.29\n$72.43\n$983.36\nSubtotal:\nDiscount (40%):\nShipping:\nTotal:\n"
    assert grounded_total_block(text) == {"subtotal": "1518.22", "discount": "607.29", "shipping": "72.43", "total": "983.36"}
    assert grounded_total_block(text.replace("$72.43", "$70.43")) == {}
