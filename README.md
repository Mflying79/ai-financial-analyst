# ai-financial-analyst

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104%2B-009688)
![Claude](https://img.shields.io/badge/AI-Claude%20Haiku-8B5CF6)
![License](https://img.shields.io/badge/license-MIT-green)

An AI-powered web application that analyses bank financial reports. Upload a PDF, XBRL, or plain-text report and get instant extraction of key figures, anomaly detection, and natural language Q&A — powered by the **Claude API**.

Built for the regulatory reporting domain: understands FINREP/COREP structure, Basel III ratios (LCR, NSFR, CET1), and EBA reporting conventions.

---

## Features

- **Upload** annual reports, FINREP XBRL files, or plain-text reports (.pdf, .txt, .xbrl, .xml)
- **AI Extraction** — automatically extracts: Total Assets, Equity, Net Profit, CET1, LCR, NSFR, and more
- **Anomaly Detection** — flags balance sheet imbalances, capital breaches, unusual provisions, missing figures
- **Executive Summary** — 3-bullet AI-generated summary of the report
- **Natural Language Q&A** — ask anything: "What is the leverage ratio?", "Are there capital concerns?"
- **Clean Dashboard** — professional dark-themed UI with tabs for Summary, Figures, and Anomalies

---

## Architecture

```
Upload (PDF/XBRL/TXT)
        │
        ▼
┌───────────────────┐
│ Parser Layer      │  pdf_parser.py / xbrl_parser.py
│ (text extraction) │
└────────┬──────────┘
         │ report text
         ▼
┌───────────────────┐
│ Analyzer          │  analyzer.py  (3 Claude API calls)
│ ├─ Extract        │  → structured financial figures (JSON)
│ ├─ Detect         │  → anomaly list with severity
│ └─ Summarise      │  → 3-bullet executive summary
└────────┬──────────┘
         │ AnalysisResult
         ▼
┌───────────────────┐
│ FastAPI REST API  │  main.py
│ POST /api/analyze │
│ POST /api/ask     │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│ Frontend          │  index.html / style.css / app.js
│ (Vanilla JS)      │  Dark dashboard with tabs + Q&A
└───────────────────┘
```

---

## Tech Stack

| Layer     | Technology |
|-----------|-----------|
| AI        | Claude Haiku via Anthropic Python SDK |
| Backend   | FastAPI + Uvicorn |
| Frontend  | Vanilla HTML/CSS/JS (no framework) |
| Parsing   | pypdf (PDF), ElementTree (XBRL) |
| Config    | pydantic-settings + .env |

---

## Getting Started

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/ai-financial-analyst.git
cd ai-financial-analyst
pip install -r requirements.txt
```

### 2. Set up your API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

Get a free API key at [console.anthropic.com](https://console.anthropic.com).

### 3. Run

```bash
python run.py
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

### 4. Try it

Upload `sample_reports/sample_annual_report.txt` — a realistic Atlas Bank PLC annual report.
The AI will extract figures, flag a large litigation provision as a WARNING, and you can ask:

- *"What is the CET1 ratio?"*
- *"Is the bank well capitalised?"*
- *"What are the main risks mentioned?"*

---

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve frontend |
| `/health` | GET | Health check |
| `/api/analyze` | POST | Upload & analyse a report (`multipart/form-data`) |
| `/api/ask` | POST | Q&A on an analysed report (`{"report_id": "...", "question": "..."}`) |
| `/api/reports` | GET | List all analysed reports in this session |

Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Running Tests

```bash
pytest tests/ -v
```

Tests mock the Claude API — no API key required to run the test suite.

---

## Extending

### Add a new report type
1. Create `app/parsers/my_parser.py` with `parse_my_format(bytes) -> str`
2. Add the file extension to the allowed list in `app/main.py`

### Tune the prompts
All prompts are in `app/prompts.py`. Adjust the extraction schema or anomaly rules without touching application logic.

### Add persistent storage
Replace `_report_store: dict` in `app/main.py` with a SQLite or PostgreSQL backend.

---

## Security Notes

- Never commit your `.env` file (it is gitignored)
- The API key is read from environment — never hardcoded
- For production use, add authentication to the `/api/` endpoints

---

## License

MIT
