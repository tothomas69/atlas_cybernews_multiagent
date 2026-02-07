"""Lightweight regex-based query classifier for ATLAS."""
import re
from dataclasses import dataclass

# Known threat actor patterns
THREAT_ACTORS = [
    "APT28", "APT29", "APT33", "APT34", "APT38", "APT41",
    "Lazarus", "Fancy Bear", "Cozy Bear", "Sandworm", "Turla",
    "Charming Kitten", "Equation Group", "DarkSide", "REvil",
    "Conti", "LockBit", "BlackCat", "ALPHV", "Scattered Spider",
    "Volt Typhoon", "Salt Typhoon", "Midnight Blizzard",
]

RE_CVE = re.compile(r"CVE-\d{4}-\d{4,}", re.IGNORECASE)
RE_BREAKING = re.compile(
    r"\b(latest|today|breaking|recent|just happened|right now|this week|this morning)\b",
    re.IGNORECASE,
)
RE_TREND = re.compile(
    r"\b(trend|landscape|outlook|forecast|overview|state of|year in review)\b",
    re.IGNORECASE,
)
RE_THREAT_ACTOR = re.compile(
    r"\b(APT\d+|" + "|".join(re.escape(a) for a in THREAT_ACTORS) + r")\b",
    re.IGNORECASE,
)


@dataclass
class QueryClassification:
    query_type: str  # cve_lookup, breaking_news, threat_actor, trend_analysis, general
    label: str  # Human-readable label for display
    skip_rss: bool  # Whether to skip RSS for this query type


def classify_query(query: str) -> QueryClassification:
    """Classify a query into a type with pipeline hints."""
    if RE_CVE.search(query):
        return QueryClassification(
            query_type="cve_lookup",
            label="CVE/Vulnerability Lookup",
            skip_rss=True,
        )

    if RE_THREAT_ACTOR.search(query):
        return QueryClassification(
            query_type="threat_actor",
            label="Threat Actor Analysis",
            skip_rss=False,
        )

    if RE_BREAKING.search(query):
        return QueryClassification(
            query_type="breaking_news",
            label="Breaking News Search",
            skip_rss=False,
        )

    if RE_TREND.search(query):
        return QueryClassification(
            query_type="trend_analysis",
            label="Trend Analysis",
            skip_rss=False,
        )

    return QueryClassification(
        query_type="general",
        label="General Analysis",
        skip_rss=False,
    )


def build_context_prompt(query: str, history: list[dict]) -> str:
    """Append last 3 conversation entries as context to the current query.

    Args:
        query: The current user query
        history: List of conversation history dicts with keys:
                 query, category, summary, timestamp

    Returns:
        Enriched query string with prior context appended
    """
    if not history:
        return query

    recent = history[-3:]
    context_parts = []
    for entry in recent:
        summary = entry.get("summary", "")
        if summary:
            context_parts.append(
                f"- Previous query ({entry.get('category', 'unknown')}): "
                f"\"{entry.get('query', '')}\" - Key finding: {summary[:200]}"
            )

    if not context_parts:
        return query

    context_block = "\n".join(context_parts)
    return (
        f"{query}\n\n"
        f"[CONTEXT FROM PRIOR ANALYSES]\n"
        f"{context_block}\n"
        f"[END CONTEXT]"
    )


def extract_executive_summary(report_text: str) -> str:
    """Extract the executive summary section from a report for history storage."""
    if not report_text:
        return ""

    # Look for Executive Summary section
    patterns = [
        r"##\s*.*Executive Summary.*?\n(.*?)(?=\n##|\n---|\Z)",
        r"Executive Summary\s*\n(.*?)(?=\n##|\n---|\Z)",
    ]

    for pattern in patterns:
        match = re.search(pattern, report_text, re.DOTALL | re.IGNORECASE)
        if match:
            summary = match.group(1).strip()
            # Truncate to first 500 chars for storage
            if len(summary) > 500:
                summary = summary[:500] + "..."
            return summary

    # Fallback: first 300 chars of report
    clean = report_text.strip()
    if len(clean) > 300:
        clean = clean[:300] + "..."
    return clean
