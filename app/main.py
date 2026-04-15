"""
AI Financial Report Analyst — FastAPI Application.

Endpoints:
  GET  /              → Serve the frontend HTML
  GET  /health        → Health check
  POST /api/analyze   → Upload and analyse a financial report
  POST /api/ask       → Ask a question about an analysed report
  GET  /api/reports   → List all analysed reports (in-memory)
"""

import logging
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .analyzer import FinancialReportAnalyzer
from .models import AnalysisResult, AskRequest, AskResponse
from .parsers.pdf_parser import parse_pdf
from .parsers.xbrl_parser import parse_xbrl

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Financial Report Analyst",
    description="LLM-powered analysis of bank financial reports (FINREP, XBRL, Annual Reports)",
    version="1.0.0",
)

# In-memory store for this demo (replace with a DB in production)
_report_store: dict[str, dict] = {}

# Mount static files (frontend)
_frontend_dir = Path(__file__).parent.parent / "frontend"
if _frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(_frontend_dir)), name="static")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def serve_frontend():
    """Serve the main frontend HTML."""
    index_path = _frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return HTMLResponse("<h1>AI Financial Analyst</h1><p>Frontend not found.</p>")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze_report(file: UploadFile = File(...)):
    """
    Upload a financial report (PDF, TXT, XBRL/XML) and run AI analysis.

    Returns structured analysis with extracted figures, anomalies, and summary.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    filename = file.filename.lower()
    allowed_extensions = {".pdf", ".txt", ".xbrl", ".xml"}
    ext = Path(filename).suffix
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Supported: {', '.join(allowed_extensions)}"
        )

    file_bytes = await file.read()

    # ── Parse file ──
    if ext in {".xbrl", ".xml"}:
        xbrl_data = parse_xbrl(file_bytes)
        if "error" in xbrl_data:
            raise HTTPException(status_code=422, detail=xbrl_data["error"])
        report_text = xbrl_data["text_summary"]
        file_type   = "xbrl"
    else:
        report_text = parse_pdf(file_bytes, file.filename)
        file_type   = "pdf" if ext == ".pdf" else "txt"

    if not report_text or report_text.startswith("[Error"):
        raise HTTPException(status_code=422, detail=f"Could not extract text: {report_text[:200]}")

    # ── Analyse ──
    try:
        analyzer = FinancialReportAnalyzer()
        result = analyzer.analyze_report(report_text, file_type, file.filename)
    except Exception as e:
        logger.exception("Analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")

    # Store for Q&A
    _report_store[result.report_id] = {
        "result": result,
        "report_text": report_text,
    }

    return result


@app.post("/api/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """Ask a natural language question about a previously analysed report."""
    stored = _report_store.get(request.report_id)
    if not stored:
        raise HTTPException(
            status_code=404,
            detail=f"Report '{request.report_id}' not found. Please analyse a report first."
        )

    result: AnalysisResult = stored["result"]
    report_text: str        = stored["report_text"]

    try:
        analyzer = FinancialReportAnalyzer()
        answer = analyzer.answer_question(
            report_text=report_text,
            extracted_figures=result.extracted_figures,
            question=request.question,
            report_id=request.report_id,
        )
    except Exception as e:
        logger.exception("Q&A failed")
        raise HTTPException(status_code=500, detail=f"Q&A error: {str(e)}")

    return AskResponse(
        report_id=request.report_id,
        question=request.question,
        answer=answer,
    )


@app.get("/api/reports")
async def list_reports():
    """List all reports that have been analysed in this session."""
    return [
        {
            "report_id": rid,
            "file_name": data["result"].file_name,
            "file_type": data["result"].file_type,
            "entity_name": data["result"].extracted_figures.entity_name,
            "error_count": sum(1 for a in data["result"].anomalies if a.severity == "ERROR"),
        }
        for rid, data in _report_store.items()
    ]
