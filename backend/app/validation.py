from decimal import Decimal, InvalidOperation

from .schemas import Invoice


def money(value):
    if value is None:
        return None
    try:
        number = Decimal(value)
        if not number.is_finite():
            return None
        return number
    except (InvalidOperation, TypeError):
        return None


def validate(invoice: Invoice, peers=()):
    issues = []
    for field in ("invoice_number", "invoice_date", "supplier_name", "subtotal", "total", "currency"):
        if getattr(invoice, field) is None:
            issues.append(f"Missing {field}")
    for field in ("subtotal", "discount", "shipping", "tax", "total"):
        value = getattr(invoice, field)
        if value is not None and money(value) is None:
            issues.append(f"Invalid {field}")
    subtotal, discount, shipping, tax, total = (money(getattr(invoice, key)) for key in ("subtotal", "discount", "shipping", "tax", "total"))
    if subtotal is not None and total is not None and abs(subtotal - (discount or 0) + (shipping or 0) + (tax or 0) - total) > Decimal("0.01"):
        issues.append("Subtotal minus discount plus shipping and tax differs from total")
    amounts = [money(item.amount) for item in invoice.line_items or []]
    if amounts and all(value is not None for value in amounts) and subtotal is not None and abs(sum(amounts) - subtotal) > Decimal("0.01"):
        issues.append("Line item amounts differ from subtotal")
    for item in invoice.line_items or []:
        qty, price, amount = money(item.quantity), money(item.unit_price), money(item.amount)
        if qty is not None and price is not None and amount is not None and abs(qty * price - amount) > Decimal("0.01"):
            issues.append("Line item quantity times unit price differs from amount")
    key = (invoice.supplier_name or "").casefold(), (invoice.invoice_number or "").casefold()
    if all(key) and any(((p.supplier_name or "").casefold(), (p.invoice_number or "").casefold()) == key for p in peers):
        issues.append("Duplicate supplier and invoice number")
    return issues


def cross_verify(left: Invoice, right: Invoice):
    if not left.invoice_number or not right.invoice_number or left.invoice_number.casefold() != right.invoice_number.casefold():
        return []
    issues = []
    for field in ("subtotal", "discount", "shipping", "tax", "total"):
        a, b = money(getattr(left, field)), money(getattr(right, field))
        if a is not None and b is not None and abs(a - b) > Decimal("0.01"):
            issues.append(f"{field} differs across documents")
    return issues
