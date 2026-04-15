"""
LLM-powered Financial Report Analyzer.

Uses the Anthropic Claude API to extract financial figures, detect anomalies,
generate summaries, and answer natural language questions about financial reports.
"""

import json
import logging
import uuid
from typing import Optional

import anthropic

from .config import settings
from .models import AnalysisResult, ExtractedFigures, Anomaly, AskResponse
from .prompts import EXTRACTION_PROMPT, ANOMALY_DETECTION_PROMPT, SUMMARY_PROMPT, QA_PROMPT

logger = logging.getLogger(__name__)


class FinancialReportAnalyzer:
    """
    Analyses financial reports using Claude AI.

    Usage:
        analyzer = FinancialReportAnalyzer()
        result = analyzer.analyze_report(text, "txt", "annual_report.txt")
        answer = analyzer.answer_question(text, result.extracted_figures, "What is the CET1 ratio?")
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model  = settings.model

    def analyze_report(
        self,
        report_text: str,
        file_type: str,
        file_name: str,
    ) -> AnalysisResult:
        """
        Full analysis pipeline: extract → detect anomalies → summarise.

        Args:
            report_text: Parsed text content of the report
            file_type:   "pdf", "txt", "xbrl", or "xml"
            file_name:   Original filename

        Returns:
            AnalysisResult with figures, anomalies, and summary
        """
        report_id = str(uuid.uuid4())[:8]
        logger.info("Analysing report %s (id=%s, type=%s)", file_name, report_id, file_type)

        # Truncate very long texts to stay within context limits
        text_for_llm = report_text[:8000] if len(report_text) > 8000 else report_text

        # ── Step 1: Extract figures ──────────────────────────────────────────
        extracted_figures = self._extract_figures(text_for_llm)

        # ── Step 2: Detect anomalies ─────────────────────────────────────────
        anomalies = self._detect_anomalies(extracted_figures)

        # ── Step 3: Generate summary ─────────────────────────────────────────
        summary_bullets = self._generate_summary(text_for_llm, extracted_figures)

        return AnalysisResult(
            report_id=report_id,
            file_name=file_name,
            file_type=file_type,
            summary=summary_bullets,
            extracted_figures=extracted_figures,
            anomalies=anomalies,
            raw_text_preview=report_text[:500],
        )

    def answer_question(
        self,
        report_text: str,
        extracted_figures: ExtractedFigures,
        question: str,
        report_id: str = "",
    ) -> str:
        """
        Answer a natural language question about a financial report.

        Args:
            report_text:        Full report text
            extracted_figures:  Previously extracted figures
            question:           User's question
            report_id:          Report identifier

        Returns:
            Answer string
        """
        logger.info("Answering question for report %s: %s", report_id, question[:80])

        figures_json = extracted_figures.model_dump_json(indent=2)
        text_for_llm = report_text[:6000] if len(report_text) > 6000 else report_text

        prompt = QA_PROMPT.format(
            report_text=text_for_llm,
            figures_json=figures_json,
            question=question,
        )

        response = self._call_llm(prompt, max_tokens=512)
        return response.strip()

    # ── Private helpers ──────────────────────────────────────────────────────

    def _extract_figures(self, text: str) -> ExtractedFigures:
        prompt = EXTRACTION_PROMPT.format(report_text=text)
        raw = self._call_llm(prompt, max_tokens=600)
        try:
            data = json.loads(self._clean_json(raw))
            return ExtractedFigures(**{
                k: v for k, v in data.items()
                if k in ExtractedFigures.model_fields
            })
        except (json.JSONDecodeError, Exception) as e:
            logger.warning("Failed to parse extraction response: %s", e)
            return ExtractedFigures()

    def _detect_anomalies(self, figures: ExtractedFigures) -> list[Anomaly]:
        figures_json = figures.model_dump_json(indent=2)
        prompt = ANOMALY_DETECTION_PROMPT.format(figures_json=figures_json)
        raw = self._call_llm(prompt, max_tokens=800)
        try:
            data = json.loads(self._clean_json(raw))
            return [Anomaly(**item) for item in data if isinstance(item, dict)]
        except (json.JSONDecodeError, Exception) as e:
            logger.warning("Failed to parse anomaly response: %s", e)
            return []

    def _generate_summary(self, text: str, figures: ExtractedFigures) -> list[str]:
        figures_json = figures.model_dump_json(indent=2)
        prompt = SUMMARY_PROMPT.format(report_text=text[:4000], figures_json=figures_json)
        raw = self._call_llm(prompt, max_tokens=300)
        lines = [line.strip() for line in raw.strip().split("\n") if line.strip()]
        return lines[:3] if lines else ["Summary not available."]

    def _call_llm(self, prompt: str, max_tokens: int = 1024) -> str:
        """Call the Claude API with the given prompt."""
        message = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=settings.temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    @staticmethod
    def _clean_json(text: str) -> str:
        """Strip markdown code fences if present."""
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first and last fence lines
            text = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
        return text.strip()
