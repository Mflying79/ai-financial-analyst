"""Tests for the file parsers."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.parsers.pdf_parser import parse_pdf
from app.parsers.xbrl_parser import parse_xbrl


SAMPLE_TEXT = b"""ATLAS BANK PLC ANNUAL REPORT 2024
Total Assets: EUR 45,000 million
Net Profit: EUR 348 million
CET1 Ratio: 14.2%
LCR: 142%
"""

SAMPLE_XBRL = b"""<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
            xmlns:finrep="http://example.com/finrep"
            xmlns:iso4217="http://www.xbrl.org/2003/iso4217">

  <xbrli:context id="C1">
    <xbrli:entity><xbrli:identifier scheme="http://gleif.org">TESTLEI001</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:instant>2024-12-31</xbrli:instant></xbrli:period>
  </xbrli:context>

  <xbrli:unit id="EUR"><xbrli:measure>iso4217:EUR</xbrli:measure></xbrli:unit>

  <finrep:TotalAssets contextRef="C1" unitRef="EUR" decimals="-6">45000000000</finrep:TotalAssets>
  <finrep:TotalEquity contextRef="C1" unitRef="EUR" decimals="-6">4100000000</finrep:TotalEquity>
  <finrep:ReportingEntityName contextRef="C1">Atlas Bank PLC</finrep:ReportingEntityName>
</xbrli:xbrl>"""


class TestPDFParser:

    def test_parse_text_file(self):
        result = parse_pdf(SAMPLE_TEXT, "report.txt")
        assert "Atlas Bank" in result
        assert "Total Assets" in result

    def test_parse_returns_string(self):
        result = parse_pdf(SAMPLE_TEXT, "report.txt")
        assert isinstance(result, str)

    def test_parse_empty_bytes(self):
        result = parse_pdf(b"", "empty.txt")
        assert isinstance(result, str)

    def test_parse_sample_file(self):
        sample_path = os.path.join(
            os.path.dirname(__file__), "..", "sample_reports", "sample_annual_report.txt"
        )
        if os.path.exists(sample_path):
            with open(sample_path, "rb") as f:
                content = f.read()
            result = parse_pdf(content, "sample_annual_report.txt")
            assert "Atlas Bank" in result
            assert "CET1" in result


class TestXBRLParser:

    def test_parse_returns_dict(self):
        result = parse_xbrl(SAMPLE_XBRL)
        assert isinstance(result, dict)

    def test_parse_extracts_facts(self):
        result = parse_xbrl(SAMPLE_XBRL)
        assert "facts" in result
        assert len(result["facts"]) > 0

    def test_parse_detects_currency(self):
        result = parse_xbrl(SAMPLE_XBRL)
        assert result.get("currency") == "EUR"

    def test_parse_extracts_context(self):
        result = parse_xbrl(SAMPLE_XBRL)
        assert "contexts" in result
        assert "C1" in result["contexts"]

    def test_parse_context_type(self):
        result = parse_xbrl(SAMPLE_XBRL)
        assert result["contexts"]["C1"]["type"] == "instant"

    def test_parse_generates_text_summary(self):
        result = parse_xbrl(SAMPLE_XBRL)
        assert "text_summary" in result
        assert len(result["text_summary"]) > 0

    def test_invalid_xml_returns_error(self):
        result = parse_xbrl(b"this is not xml")
        assert "error" in result

    def test_parse_sample_file(self):
        sample_path = os.path.join(
            os.path.dirname(__file__), "..", "sample_reports", "sample_xbrl_report.xml"
        )
        if os.path.exists(sample_path):
            with open(sample_path, "rb") as f:
                content = f.read()
            result = parse_xbrl(content)
            assert len(result["facts"]) > 5
