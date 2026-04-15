"""
LLM prompt templates for financial report analysis.

All prompts are designed to be used with Claude and return structured JSON
or clean prose depending on the task.
"""

EXTRACTION_PROMPT = """You are a financial analyst specialising in bank regulatory reporting (FINREP/COREP, Basel III).

Analyse the following financial report text and extract key financial figures.

Return ONLY a valid JSON object with this exact structure (use null for unavailable fields):
{{
  "entity_name": "string or null",
  "reporting_period": "string (e.g. '31 December 2024') or null",
  "currency": "3-letter ISO code or null",
  "total_assets": number or null,
  "total_liabilities": number or null,
  "total_equity": number or null,
  "net_interest_income": number or null,
  "net_profit": number or null,
  "cet1_ratio": number or null (as percentage, e.g. 14.2 not 0.142),
  "lcr": number or null (as percentage),
  "nsfr": number or null (as percentage),
  "other_figures": {{
    "key": value
  }}
}}

REPORT TEXT:
{report_text}

Return only the JSON object. No explanation, no markdown code fences."""


ANOMALY_DETECTION_PROMPT = """You are a senior bank examiner reviewing a financial report for anomalies and red flags.

Given the extracted financial figures below, identify any anomalies, inconsistencies, or areas of concern.

Extracted figures:
{figures_json}

Check for:
1. Balance sheet imbalances (Assets ≠ Liabilities + Equity, beyond minor rounding)
2. Capital ratios below regulatory minimums (CET1 < 4.5%, LCR < 100%, NSFR < 100%)
3. Unusually high or negative figures
4. Missing critical figures for a banking report
5. High leverage (Total Assets / Equity > 20x is noteworthy for banks)
6. Profitability concerns (negative net profit, very thin margins)

Return ONLY a valid JSON array of anomaly objects:
[
  {{
    "severity": "ERROR" | "WARNING" | "INFO",
    "category": "Balance Sheet" | "Capital" | "Liquidity" | "Profitability" | "Data Quality",
    "description": "clear description of the issue",
    "recommendation": "brief suggested action"
  }}
]

Return an empty array [] if no anomalies found. Return only the JSON array."""


SUMMARY_PROMPT = """You are a financial analyst. Provide a concise executive summary of the following financial report.

Return exactly 3 bullet points (plain text, no markdown formatting, no bullet symbols).
Each bullet should be one sentence covering: (1) overall financial position, (2) capital/liquidity health, (3) key risk or highlight.

REPORT TEXT:
{report_text}

EXTRACTED FIGURES:
{figures_json}

Return only the 3 sentences, one per line, no numbering or bullet symbols."""


QA_PROMPT = """You are a financial analyst assistant with expertise in bank regulatory reporting.

Answer the user's question about the financial report accurately and concisely.
Base your answer only on the provided report text and extracted figures.
If the answer is not in the report, say so clearly — do not speculate.

REPORT TEXT:
{report_text}

EXTRACTED FIGURES:
{figures_json}

USER QUESTION: {question}

Provide a clear, direct answer in 2-4 sentences. Cite specific figures where relevant."""
