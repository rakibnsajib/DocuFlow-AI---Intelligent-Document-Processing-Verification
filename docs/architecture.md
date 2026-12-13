# Architecture and schema

```mermaid
flowchart LR
  UI[React and Vite] --> API[FastAPI]
  API --> FS[Local uploads]
  API --> PG[(PostgreSQL)]
  PG --> Worker[Standalone worker]
  FS --> Worker
  Worker --> PDF[PyMuPDF and PaddleOCR]
  Worker --> Sheet[Pandas spreadsheets]
  PDF --> AI[LangChain and GroqCloud]
  Sheet --> Tables[Header-aware tabular extraction]
  Tables --> Checks[Decimal validation and cross verification]
  Sheet --> AI
  AI --> Checks[Decimal validation and cross verification]
  Checks --> PG
  Worker --> Chroma[(ChromaDB server)]
  UI --> API
```

`documents` stores original metadata, generated storage name, hash, status, progress, extracted text, invoice JSON, validation JSON, and review flag. `jobs` stores retry count, status and lease. `events` stores upload, claim, completion, failure, correction, and requeue history. Foreign keys link jobs and events to documents. Alembic migration `0001_initial` creates the schema.

Upload storage uses generated names. The worker checks resolved paths. PDF text is read page by page; sparse pages use OCR. Spreadsheets with recognized invoice and line-item headers are grouped by invoice number across sheets; other layouts use the bounded text/AI route. Consecutive PDF pages with the same invoice number stay in one extraction group until the size limit. Numeric checks use `Decimal`. Cross document comparisons match invoice identifiers and compare normalized financial amounts. Semantic vectors use document IDs matching SQL IDs.
