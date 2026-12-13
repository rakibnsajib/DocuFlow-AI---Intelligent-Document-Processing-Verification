from pydantic import BaseModel, ConfigDict, Field


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str | None = None
    quantity: str | None = None
    unit_price: str | None = None
    amount: str | None = None


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invoice_number: str | None = None
    invoice_date: str | None = None
    supplier_name: str | None = None
    customer_name: str | None = None
    subtotal: str | None = None
    discount: str | None = None
    shipping: str | None = None
    tax: str | None = None
    total: str | None = None
    currency: str | None = None
    line_items: list[LineItem] | None = None
    source_pages: list[int] = Field(default_factory=list)


class Correction(BaseModel):
    invoice_index: int = Field(ge=0)
    invoice: Invoice
    reason: str = Field(min_length=1, max_length=500)
