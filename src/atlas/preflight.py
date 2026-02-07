"""Pre-flight checks for ATLAS crew execution."""
import os
import re
from dataclasses import dataclass, field

import httpx


@dataclass
class PreflightResult:
    ok: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_query(query: str) -> tuple[str, list[str]]:
    """Validate and sanitize the query string. Returns (cleaned_query, errors)."""
    errors: list[str] = []
    if not query or not query.strip():
        errors.append("Query is empty.")
        return query or "", errors

    query = query.strip()

    if len(query) < 3:
        errors.append(f"Query too short ({len(query)} chars). Minimum is 3 characters.")
    if len(query) > 500:
        errors.append(f"Query too long ({len(query)} chars). Maximum is 500 characters.")

    # Strip potentially dangerous characters
    cleaned = re.sub(r"[<>{}\[\]]", "", query)
    return cleaned, errors


def check_api_keys() -> tuple[list[str], list[str]]:
    """Check that required API keys are set. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    if not os.environ.get("OPENAI_API_KEY"):
        errors.append("OPENAI_API_KEY is not set. This key is required for LLM inference.")

    if not os.environ.get("SERPER_API_KEY"):
        warnings.append(
            "SERPER_API_KEY is not set. Web search will be unavailable; "
            "falling back to RSS-only mode."
        )

    if not os.environ.get("REDDIT_CLIENT_ID") or not os.environ.get("REDDIT_CLIENT_SECRET"):
        warnings.append(
            "REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET not set. "
            "Reddit social media search will be skipped."
        )

    if not os.environ.get("BLUESKY_HANDLE") or not os.environ.get("BLUESKY_PASSWORD"):
        warnings.append(
            "BLUESKY_HANDLE/BLUESKY_PASSWORD not set. "
            "Bluesky social media search will be skipped."
        )

    return errors, warnings


def check_connectivity() -> tuple[list[str], list[str]]:
    """Test connectivity to OpenAI and Serper APIs. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    # OpenAI connectivity (required)
    if os.environ.get("OPENAI_API_KEY"):
        try:
            resp = httpx.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                timeout=10.0,
            )
            if resp.status_code == 401:
                errors.append("OpenAI API key is invalid (401 Unauthorized).")
            elif resp.status_code >= 500:
                warnings.append(f"OpenAI API returned server error ({resp.status_code}). May be temporarily unavailable.")
        except httpx.ConnectError:
            errors.append("Cannot connect to OpenAI API. Check your internet connection.")
        except httpx.TimeoutException:
            warnings.append("OpenAI API connectivity check timed out (10s). API may be slow.")

    # Serper connectivity (optional)
    if os.environ.get("SERPER_API_KEY"):
        try:
            resp = httpx.post(
                "https://google.serper.dev/search",
                headers={
                    "X-API-KEY": os.environ["SERPER_API_KEY"],
                    "Content-Type": "application/json",
                },
                json={"q": "test", "num": 1},
                timeout=10.0,
            )
            if resp.status_code == 401:
                warnings.append("Serper API key is invalid. Web search will be unavailable.")
            elif resp.status_code >= 500:
                warnings.append(f"Serper API returned server error ({resp.status_code}). Web search may fail.")
        except (httpx.ConnectError, httpx.TimeoutException):
            warnings.append("Cannot reach Serper API. Web search may be unavailable.")

    return errors, warnings


def run_all_checks(query: str) -> tuple[PreflightResult, str]:
    """Run all pre-flight checks. Returns (result, cleaned_query)."""
    result = PreflightResult()

    # Query validation
    cleaned_query, q_errors = validate_query(query)
    result.errors.extend(q_errors)

    # API key checks
    key_errors, key_warnings = check_api_keys()
    result.errors.extend(key_errors)
    result.warnings.extend(key_warnings)

    # Connectivity checks (only if keys are present)
    conn_errors, conn_warnings = check_connectivity()
    result.errors.extend(conn_errors)
    result.warnings.extend(conn_warnings)

    if result.errors:
        result.ok = False

    return result, cleaned_query
