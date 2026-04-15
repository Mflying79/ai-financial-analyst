"""Tests for the financial report analyzer (with mocked Claude API)."""

import json
import os
import sys
import pytest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


SAMPLE_REPORT_TEXT = """
Atlas Bank PLC Annual Report 2024
Total Assets: EUR 45,000 million
Total Liabilities: EUR 40,900 million
Total Equity: EUR 4,100 million
Net Profit: EUR 348 million
CET1 Ratio: 14.2%
LCR: 142%
NSFR: 118%
"""

MOCK_EXTRACTION = json.dumps({
    "entity_name": "Atlas Bank PLC",
    "reporting_period": "31 December 2024",
    "currency": "EUR",
    "total_assets": 45000,
    "total_liabilities": 40900,
    "total_equity": 4100,
    "net_interest_income": 1250,
    "net_profit": 348,
    "cet1_ratio": 14.2,
    "lcr": 142.0,
    "nsfr": 118.0,
    "other_figures": {}
})

MOCK_ANOMALIES = json.dumps([
    {
        "severity": "WARNING",
        "category": "Profitability",
        "description": "Large litigation provision of EUR 365M materially impacts profit.",
        "recommendation": "Monitor resolution of legacy FX mis-selling claims."
    }
])

MOCK_SUMMARY = """Atlas Bank PLC reports a solid balance sheet with EUR 45bn in total assets and an equity base of EUR 4.1bn as at 31 December 2024.
Capital and liquidity ratios are well above regulatory minimums, with CET1 of 14.2%, LCR of 142%, and NSFR of 118%.
The primary concern is a EUR 365 million litigation provision recognised in Q3 2024, which significantly reduced profit before tax."""


def make_mock_response(text: str):
    """Build a mock Anthropic API response."""
    content = MagicMock()
    content.text = text
    response = MagicMock()
    response.content = [content]
    return response


class TestFinancialReportAnalyzer:

    @patch("app.analyzer.anthropic.Anthropic")
    def test_analyze_report_returns_result(self, mock_anthropic_cls):
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client
        mock_client.messages.create.side_effect = [
            make_mock_response(MOCK_EXTRACTION),
            make_mock_response(MOCK_ANOMALIES),
            make_mock_response(MOCK_SUMMARY),
        ]

        from app.analyzer import FinancialReportAnalyzer
        analyzer = FinancialReportAnalyzer()
        result = analyzer.analyze_report(SAMPLE_REPORT_TEXT, "txt", "test.txt")

        assert result.file_name == "test.txt"
        assert result.report_id is not None

    @patch("app.analyzer.anthropic.Anthropic")
    def test_extracted_figures_parsed(self, mock_anthropic_cls):
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client
        mock_client.messages.create.side_effect = [
            make_mock_response(MOCK_EXTRACTION),
            make_mock_response(MOCK_ANOMALIES),
            make_mock_response(MOCK_SUMMARY),
        ]

        from app.analyzer import FinancialReportAnalyzer
        analyzer = FinancialReportAnalyzer()
        result = analyzer.analyze_report(SAMPLE_REPORT_TEXT, "txt", "test.txt")

        assert result.extracted_figures.entity_name == "Atlas Bank PLC"
        assert result.extracted_figures.total_assets == 45000
        assert result.extracted_figures.cet1_ratio == 14.2

    @patch("app.analyzer.anthropic.Anthropic")
    def test_anomalies_parsed(self, mock_anthropic_cls):
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client
        mock_client.messages.create.side_effect = [
            make_mock_response(MOCK_EXTRACTION),
            make_mock_response(MOCK_ANOMALIES),
            make_mock_response(MOCK_SUMMARY),
        ]

        from app.analyzer import FinancialReportAnalyzer
        analyzer = FinancialReportAnalyzer()
        result = analyzer.analyze_report(SAMPLE_REPORT_TEXT, "txt", "test.txt")

        assert len(result.anomalies) == 1
        assert result.anomalies[0].severity == "WARNING"

    @patch("app.analyzer.anthropic.Anthropic")
    def test_summary_is_list(self, mock_anthropic_cls):
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client
        mock_client.messages.create.side_effect = [
            make_mock_response(MOCK_EXTRACTION),
            make_mock_response(MOCK_ANOMALIES),
            make_mock_response(MOCK_SUMMARY),
        ]

        from app.analyzer import FinancialReportAnalyzer
        analyzer = FinancialReportAnalyzer()
        result = analyzer.analyze_report(SAMPLE_REPORT_TEXT, "txt", "test.txt")

        assert isinstance(result.summary, list)
        assert len(result.summary) >= 1

    @patch("app.analyzer.anthropic.Anthropic")
    def test_answer_question(self, mock_anthropic_cls):
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client
        mock_client.messages.create.return_value = make_mock_response(
            "The CET1 ratio is 14.2%, well above the 4.5% regulatory minimum."
        )

        from app.analyzer import FinancialReportAnalyzer
        from app.models import ExtractedFigures
        analyzer = FinancialReportAnalyzer()
        answer = analyzer.answer_question(
            report_text=SAMPLE_REPORT_TEXT,
            extracted_figures=ExtractedFigures(cet1_ratio=14.2),
            question="What is the CET1 ratio?",
        )

        assert "14.2" in answer
