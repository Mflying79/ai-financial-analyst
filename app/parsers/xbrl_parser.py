"""
XBRL/XML financial report parser.

Extracts financial facts from XBRL instance documents, returning a
structured dict suitable for LLM analysis.
"""

import xml.etree.ElementTree as ET
from typing import Optional


def parse_xbrl(file_bytes: bytes) -> dict:
    """
    Parse an XBRL XML file and extract financial facts.

    Args:
        file_bytes: Raw XBRL file bytes

    Returns:
        Dict with 'facts', 'contexts', 'currency', 'text_summary'
    """
    try:
        root = ET.fromstring(file_bytes)
    except ET.ParseError as e:
        return {"error": f"XML parse error: {e}", "facts": {}, "text_summary": ""}

    xbrli_ns = "http://www.xbrl.org/2003/instance"
    facts = {}
    contexts = {}
    currency = None

    # Extract contexts
    for ctx in root.findall(f"{{{xbrli_ns}}}context"):
        ctx_id = ctx.get("id", "")
        period = ctx.find(f"{{{xbrli_ns}}}period")
        if period is not None:
            instant = period.find(f"{{{xbrli_ns}}}instant")
            if instant is not None:
                contexts[ctx_id] = {"type": "instant", "date": instant.text}
            else:
                start = period.find(f"{{{xbrli_ns}}}startDate")
                end   = period.find(f"{{{xbrli_ns}}}endDate")
                if start is not None and end is not None:
                    contexts[ctx_id] = {"type": "duration", "start": start.text, "end": end.text}

    # Extract units (to find currency)
    for unit in root.findall(f"{{{xbrli_ns}}}unit"):
        measure = unit.find(f"{{{xbrli_ns}}}measure")
        if measure is not None and "iso4217" in (measure.text or ""):
            currency = measure.text.split(":")[-1]
            break

    # Extract all facts
    skip = {"context", "unit", "schemaRef"}
    for child in root:
        tag = child.tag
        if tag.startswith("{"):
            _, local = tag[1:].split("}", 1)
        else:
            local = tag

        if local in skip:
            continue

        ctx_ref = child.get("contextRef")
        if ctx_ref is None:
            continue

        value = child.text or ""
        # Use a clean concept name
        concept = local
        if value and value.strip():
            facts[concept] = {
                "value": value.strip(),
                "context": contexts.get(ctx_ref, {}),
                "unit_ref": child.get("unitRef"),
                "decimals": child.get("decimals"),
            }

    # Build a text summary for the LLM
    text_lines = [f"XBRL Report — Currency: {currency or 'Unknown'}"]
    text_lines.append(f"Contexts: {len(contexts)}, Facts: {len(facts)}")
    text_lines.append("")
    for concept, data in list(facts.items())[:30]:  # first 30 facts
        ctx_info = data.get("context", {})
        period_str = ctx_info.get("date") or f"{ctx_info.get('start', '')} to {ctx_info.get('end', '')}"
        text_lines.append(f"{concept}: {data['value']} (Period: {period_str})")

    return {
        "facts": facts,
        "contexts": contexts,
        "currency": currency,
        "fact_count": len(facts),
        "text_summary": "\n".join(text_lines),
    }
