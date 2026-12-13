# DocFlow frontend

The React/Vite application lives in `src/DocuFlowApp.tsx` and `src/ReviewWorkspace.tsx`. The project root [README](../README.md) has Windows setup and service commands.

From this directory:

```powershell
npm install
npm run dev
npm test
npm run build
npx playwright test
```

The frontend expects the FastAPI service at `http://127.0.0.1:8000` by default. Set `VITE_API_URL` for another local address. Browser evidence for the supplied dataset is in [the evaluation report](../docs/dataset_evidence/REPORT.md).
