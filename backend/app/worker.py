import logging
import time
from datetime import timedelta

from sqlalchemy import or_, select

from .config import settings
from .db import Document, Event, Job, SessionLocal, utcnow
from .extraction import extract_invoice
from .processing import invoice_segments, parse_document, parse_tabular_invoices
from .schemas import Invoice
from .validation import cross_verify, validate

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3


def claim():
    with SessionLocal.begin() as session:
        exhausted = session.scalars(select(Job).where(Job.status == "running", Job.lease_until < utcnow(), Job.attempts >= MAX_ATTEMPTS).with_for_update(skip_locked=True)).all()
        for stale in exhausted:
            stale.status = "failed"
            stale.lease_until = None
            stale.error = "Worker stopped after maximum attempts"
            stale.document.status = "failed"
            stale.document.error = stale.error
            session.add(Event(document_id=stale.document_id, kind="failed", detail={"attempt": stale.attempts, "error": stale.error}))
        job = session.execute(select(Job).where(or_(Job.status == "pending", (Job.status == "running") & (Job.lease_until < utcnow()))).where(Job.attempts < MAX_ATTEMPTS).order_by(Job.created_at).with_for_update(skip_locked=True).limit(1)).scalar_one_or_none()
        if not job:
            return None
        job.status = "running"
        job.attempts += 1
        job.lease_until = utcnow() + timedelta(minutes=5)
        job.document.status = "processing"
        session.add(Event(document_id=job.document_id, kind="claimed", detail={"attempt": job.attempts}))
        return job.id


def heartbeat(job_id, progress):
    with SessionLocal.begin() as session:
        job = session.get(Job, job_id)
        job.lease_until = utcnow() + timedelta(minutes=5)
        job.document.progress = min(95, progress)


def process(job_id):
    with SessionLocal() as session:
        job = session.get(Job, job_id)
        doc_id = job.document_id
        stored_name = job.document.stored_name
    path = (settings.upload_dir.resolve() / stored_name).resolve()
    if path.parent != settings.upload_dir.resolve():
        raise ValueError("Invalid storage path")
    pages = parse_document(path, lambda done, total: heartbeat(job_id, int(done / total * 60)))
    invoices = parse_tabular_invoices(path)
    if invoices is None:
        groups = invoice_segments(pages)
        invoices = []
        for index, group in enumerate(groups):
            text = "\n".join(f"[Page {p.page}]\n{p.text}" for p in group)
            if not text.strip():
                continue
            invoices.append(extract_invoice(text, [p.page for p in group]))
            heartbeat(job_id, 60 + int((index + 1) / max(1, len(groups)) * 30))
    with SessionLocal.begin() as session:
        document = session.get(Document, doc_id)
        peers = [Invoice.model_validate(i) for row in session.scalars(select(Document).where(Document.id != doc_id, Document.status == "complete")) for i in row.invoices]
        issues = [validate(invoice, peers + invoices[:index]) for index, invoice in enumerate(invoices)]
        for index, invoice in enumerate(invoices):
            for peer in peers:
                issues[index].extend(cross_verify(invoice, peer))
        document.extracted_text = "\n".join(f"[Page {p.page}]\n{p.text}" for p in pages)
        document.invoices = [invoice.model_dump() for invoice in invoices]
        document.validation = issues
        document.needs_review = not invoices or any(issues)
        document.status = "complete"
        document.progress = 100
        document.error = None
        job = session.get(Job, job_id)
        job.status = "complete"
        job.lease_until = None
        session.add(Event(document_id=doc_id, kind="completed", detail={"invoice_count": len(invoices)}))
    try:
        from .search import index

        index(doc_id, "\n".join(p.text for p in pages))
    except Exception:
        log.exception("Vector indexing unavailable for %s", doc_id)


def run_once():
    job_id = claim()
    if not job_id:
        return False
    try:
        process(job_id)
    except Exception as exc:  # noqa: BLE001 - every worker failure must be persisted safely
        safe_error = f"{type(exc).__name__}: processing failed"
        log.error("Job %s failed: %s", job_id, safe_error)
        with SessionLocal.begin() as session:
            job = session.get(Job, job_id)
            job.error = safe_error
            job.status = "failed" if job.attempts >= MAX_ATTEMPTS else "pending"
            job.lease_until = None
            job.document.status = job.status
            job.document.error = safe_error
            session.add(Event(document_id=job.document_id, kind="failed", detail={"attempt": job.attempts, "error": safe_error}))
    return True


if __name__ == "__main__":
    while True:
        if not run_once():
            time.sleep(2)
