import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_, select

from .config import settings
from .db import Document, Event, Job, SessionLocal
from .schemas import Correction
from .validation import validate

app = FastAPI(title="Document Intelligence API")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_methods=["GET", "POST", "PATCH"], allow_headers=["Content-Type"])
ALLOWED = {".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".xls", ".xlsx", ".csv"}
SIGNATURES = {".pdf": (b"%PDF",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".png": (b"\x89PNG\r\n\x1a\n",), ".tif": (b"II*\x00", b"MM\x00*"), ".tiff": (b"II*\x00", b"MM\x00*"), ".xls": (b"\xd0\xcf\x11\xe0",), ".xlsx": (b"PK\x03\x04",)}


def view(doc):
    return {"id": doc.id, "name": doc.original_name, "type": doc.content_type, "size": doc.size, "status": doc.status, "progress": doc.progress, "error": doc.error, "invoices": doc.invoices, "validation": doc.validation, "needs_review": doc.needs_review, "created_at": doc.created_at}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents", status_code=202)
async def upload(files: list[UploadFile] = File(...)):  # noqa: B008 - FastAPI declaration
    if not files or len(files) > 20:
        raise HTTPException(400, "Upload 1 to 20 files")
    root = settings.upload_dir.resolve()
    root.mkdir(parents=True, exist_ok=True)
    results = []
    for file in files:
        name = Path(file.filename or "unnamed").name[:255]
        suffix = Path(name).suffix.lower()
        if suffix not in ALLOWED:
            raise HTTPException(415, f"Unsupported type: {suffix}")
        stored = f"{uuid4().hex}{suffix}"
        target = root / stored
        size, digest, header = 0, hashlib.sha256(), b""
        try:
            with target.open("xb") as stream:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > settings.max_upload_mb * 1024 * 1024:
                        raise HTTPException(413, "File too large")
                    header = (header + chunk)[:8]
                    digest.update(chunk)
                    stream.write(chunk)
            if size == 0 or (suffix in SIGNATURES and not any(header.startswith(sig) for sig in SIGNATURES[suffix])):
                raise HTTPException(415, "File content does not match extension")
            with SessionLocal.begin() as session:
                doc = Document(original_name=name, stored_name=stored, content_type=file.content_type or "application/octet-stream", size=size, sha256=digest.hexdigest())
                session.add(doc)
                session.flush()
                session.add(Job(document_id=doc.id))
                session.add(Event(document_id=doc.id, kind="uploaded", detail={}))
                results.append(view(doc))
        except Exception:
            target.unlink(missing_ok=True)
            raise
    return results


@app.get("/documents")
def list_documents(q: str = "", status: str | None = None, semantic: bool = False, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    with SessionLocal() as session:
        stmt = select(Document)
        if status:
            stmt = stmt.where(Document.status == status)
        if q:
            if semantic:
                try:
                    from .search import semantic as search_semantic

                    ids = search_semantic(q, limit)
                except Exception as exc:
                    raise HTTPException(503, "Semantic search unavailable") from exc
                stmt = stmt.where(Document.id.in_(ids))
            else:
                term = f"%{q}%"
                stmt = stmt.where(or_(Document.original_name.ilike(term), Document.extracted_text.ilike(term)))
        rows = session.scalars(stmt.order_by(Document.created_at.desc()).offset(offset).limit(limit)).all()
        return [view(row) for row in rows]


@app.get("/documents/{document_id}")
def get_document(document_id: str):
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if not doc:
            raise HTTPException(404, "Document not found")
        return {**view(doc), "extracted_text": doc.extracted_text}


@app.get("/documents/{document_id}/history")
def history(document_id: str):
    with SessionLocal() as session:
        if not session.get(Document, document_id):
            raise HTTPException(404, "Document not found")
        return [{"kind": event.kind, "detail": event.detail, "created_at": event.created_at} for event in session.scalars(select(Event).where(Event.document_id == document_id).order_by(Event.created_at))]


@app.patch("/documents/{document_id}/corrections")
def correct(document_id: str, correction: Correction):
    with SessionLocal.begin() as session:
        doc = session.get(Document, document_id)
        if not doc:
            raise HTTPException(404, "Document not found")
        if correction.invoice_index >= len(doc.invoices):
            raise HTTPException(400, "Invoice index out of range")
        old = doc.invoices[correction.invoice_index]
        invoices = list(doc.invoices)
        invoices[correction.invoice_index] = correction.invoice.model_dump()
        issues = list(doc.validation)
        issues[correction.invoice_index] = validate(correction.invoice)
        doc.invoices, doc.validation = invoices, issues
        doc.needs_review = any(issues)
        session.add(Event(document_id=doc.id, kind="corrected", detail={"reason": correction.reason, "index": correction.invoice_index, "previous": old}))
        return view(doc)


@app.post("/documents/{document_id}/reprocess", status_code=202)
def reprocess(document_id: str):
    with SessionLocal.begin() as session:
        doc = session.get(Document, document_id)
        if not doc:
            raise HTTPException(404, "Document not found")
        if doc.status != "failed":
            raise HTTPException(409, "Only failed documents can be reprocessed")
        doc.status, doc.progress, doc.error = "queued", 0, None
        session.add(Job(document_id=doc.id))
        session.add(Event(document_id=doc.id, kind="requeued", detail={}))
        return view(doc)
