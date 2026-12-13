# DocFlow

DocFlow is a local invoice processing workspace. It accepts PDF, JPG, PNG, TIFF, XLSX, XLS, and CSV files, extracts invoice fields and line items, checks financial totals and document differences, and lets a reviewer correct the results with an audit trail. Source documents stay in local storage under generated names.

![DocFlow dashboard showing document counts and recent invoices](docs/images/dashboard.png)

*Dashboard captured from a local workspace containing synthetic test documents. Counts reflect that workspace at capture time.*

## Features

- Upload invoices and follow their progress through a background worker.
- Extract invoice number, date, supplier, customer, currency, line items, subtotal, discount, shipping, tax, and total when supported by the source.
- Flag missing fields, arithmetic mismatches, duplicate invoice identifiers, and cross-document differences.
- Review the source and extracted text, save corrections with a reason, and inspect correction history.
- Find documents with keyword search or ChromaDB semantic search.

## Stack

| Part | Technology |
|---|---|
| Web app | React, TypeScript, Vite |
| API and worker | FastAPI, Python 3.11 |
| Database | PostgreSQL 18, SQLAlchemy, Alembic |
| Extraction | PaddleOCR, LangChain, GroqCloud |
| Semantic search | ChromaDB, sentence-transformer embeddings |

See the [architecture notes](docs/architecture.md) for the processing flow.

## Run locally on Windows

Use native Windows PowerShell. Required: Python 3.11, uv, Node.js with npm, PostgreSQL, and a GroqCloud key if AI extraction is authorized. Docker and WSL are not required. Backend dependencies are listed in the root `requirements.txt`. Run these commands from the repository root unless a step says otherwise.

### 1. Install the backend

```powershell
cd backend
uv venv --python 3.11
uv pip install paddlepaddle==3.2.0 --index https://www.paddlepaddle.org.cn/packages/stable/cpu/
uv pip install -r requirements.txt
Copy-Item .env.example .env
```

Create a PostgreSQL database and restricted user, then set `DATABASE_URL` in `backend/.env`. Set `GROQ_API_KEY` and `ALLOW_EXTERNAL_AI=true` only after authorization to send document text to GroqCloud. The example keeps external AI disabled by default. Without these settings, extraction fails visibly; it does not synthesize results. Set `FRONTEND_ORIGIN` to the Vite origin if it differs from `http://localhost:5173`. Keep `.env` private; Git ignores it.

### 2. Apply database migrations

Continue in the `backend` directory from step 1:

```powershell
.\.venv\Scripts\Activate.ps1
alembic upgrade head
```

### 3. Start the services

Open four separate PowerShell terminals at the repository root. Keep all four running while using DocFlow.

#### Terminal 1: ChromaDB

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
chroma run --host 127.0.0.1 --port 8001 --path ./storage/chroma
```

#### Terminal 2: API

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### Terminal 3: worker

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.worker
```

#### Terminal 4: frontend

```powershell
cd frontend
npm ci
npm run dev
```

Open **http://localhost:5173**. The API health endpoint is **http://127.0.0.1:8000/health** and interactive API docs are at **http://127.0.0.1:8000/docs**. If a port is unavailable, check whether that service is already running before starting another copy. The first OCR or embedding-model run may download model files. Local uploads and vector data are stored under `backend/storage/`, which Git ignores.

### 4. Use the app

Upload a document, keep the worker running until processing finishes, then open the document to review extracted fields and validation findings. Save any correction with a reason. Search, cross-verification, processing jobs, and audit history are available from the workspace. PDF, image, and CSV originals uploaded in the current browser session can be previewed locally; for older records, the review screen shows extracted text because the API does not serve original files. Dashboard counts summarize the loaded page (up to 100 documents); use Documents pagination for larger collections.

Invoice dates are normalized to `YYYY-MM-DD` only when a full source date supports them. If OCR lists one unambiguous date and an invoice `Date:` label, extraction can recover it even when the AI response omits the field. Ambiguous numeric dates remain empty for manual review.
For this workspace, an unqualified `$` before an amount is interpreted as `USD` when the document has no explicit conflicting currency. Qualified dollar symbols such as `C$` are not mapped to USD.
Tax remains `null` when no tax field is found or the amount is unreadable. Financial validation treats a null tax as zero without changing the extracted value.
Invoice totals are checked as `subtotal - discount + shipping + tax = total`. Discount and shipping are extracted only when supported by document text; the review form lets users correct both. For PDFs that place totals amounts before their labels in extracted text, the parser accepts the aligned values only when they reconcile.

The default Groq model is `openai/gpt-oss-20b`; set `GROQ_MODEL=openai/gpt-oss-120b` to switch. The embedding model is `sentence-transformers/all-MiniLM-L6-v2`. Initial model downloads require internet. Keep the API bound to loopback unless authentication and TLS are added. This project does not include user accounts or role based access.

## API

- `POST /documents`: multipart `files`, 1–20 files, maximum 50 MB each by default.
- `GET /documents?q=&status=&semantic=&limit=&offset=`: keyword or Chroma semantic search.
- `GET /documents/{id}`: status, text, extracted invoices, validation.
- `GET /documents/{id}/history`: audit events.
- `PATCH /documents/{id}/corrections`: `{ "invoice_index": 0, "invoice": {...}, "reason": "..." }`.
- `POST /documents/{id}/reprocess`: requeue a failed document.
- `GET /health`: process health only, not dependency readiness.

The worker claims jobs with `FOR UPDATE SKIP LOCKED`, commits the claim, renews a lease, retries up to three times, and writes status and results transactionally. A failed vector index leaves SQL results intact; semantic search then depends on Chroma recovery and reindexing. Start one worker while measuring CPU and memory usage.

## Tests and evaluation

From the repository root, with the services running for the browser tests:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
ruff check .
cd ../frontend
npm test
npm run build
npx playwright test
```

Playwright needs the API, worker, ChromaDB, and frontend running. The [synthetic dataset test report](docs/dataset_evidence/REPORT.md) includes case-by-case results, actual measured metrics, and screenshots. The [integration evaluation](docs/evaluation.md) records an earlier, smaller smoke test. The dataset report preserves the original 28-case baseline and a separate targeted 10-case rerun after spreadsheet, pagination, rotation, and corrupt-PDF fixes. The full dataset accuracy after those fixes is unmeasured. For a separate labeled set, prepare a JSONL manifest beside the files and run `python evaluate.py path\to\manifest.jsonl` from `backend`.

## Tested versions

- Python 3.11.15; uv 0.11.29; Node.js 24.18.0; npm 11.16.0.
- PostgreSQL 18; PaddlePaddle 3.2.0; PaddleOCR 3.4.1; ChromaDB 1.5.9; LangChain Groq 1.2.1.
- GroqCloud model: `openai/gpt-oss-20b`. Embedding model: `sentence-transformers/all-MiniLM-L6-v2`.

## AI-use disclosure

AI tools assisted with building the React frontend and creating the synthetic dataset and tests. Reported metrics come from actual runs.
