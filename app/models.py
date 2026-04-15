"""Pydantic request/response models for the API."""

from typing import Optional
from pydantic import BaseModel


class ExtractedFigures(BaseModel):
    entity_name: Optional[str] = None
    reporting_period: Optional[str] = None
    currency: Optional[str] = None
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    total_equity: Optional[float] = None
    net_interest_income: Optional[float] = None
    net_profit: Optional[float] = None
    cet1_ratio: Optional[float] = None
    lcr: Optional[float] = None
    nsfr: Optional[float] = None
    other_figures: dict = {}


class Anomaly(BaseModel):
    severity: str           # "ERROR", "WARNING", "INFO"
    category: str           # e.g. "Balance Sheet", "Liquidity", "Capital"
    description: str
    recommendation: Optional[str] = None


class AnalysisResult(BaseModel):
    report_id: str
    file_name: str
    file_type: str
    summary: list[str]              # 3 bullet points
    extracted_figures: ExtractedFigures
    anomalies: list[Anomaly]
    raw_text_preview: str           # first 500 chars of parsed text


class AskRequest(BaseModel):
    report_id: str
    question: str


class AskResponse(BaseModel):
    report_id: str
    question: str
    answer: str
