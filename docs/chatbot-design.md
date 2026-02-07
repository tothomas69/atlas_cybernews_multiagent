# AI Chatbot Design Document

## Overview

ATLAS implements conversational intelligence through query classification, session-based conversation history, and context enrichment. This enables follow-up queries that build on prior analyses without requiring an external LLM call for classification.

## Architecture

### Conversation Management

**Session State Model** (`tui.py`)

Conversation history is stored in Streamlit's `session_state.conversation_history` as a list of dicts:

```python
{
    "query": str,           # Original user query
    "category": str,        # Display label (e.g. "Cybersecurity")
    "classification": str,  # Query type label (e.g. "CVE/Vulnerability Lookup")
    "report_path": str,     # Path to generated report file
    "summary": str,         # Executive summary extracted from report
    "timestamp": str,       # "YYYY-MM-DD HH:MM" format
    "status": str,          # "running", "completed", "error", "timeout"
}
```

History persists for the duration of the Streamlit session. It is displayed in the sidebar with download buttons for completed reports.

**Context Enrichment Flow:**

1. User submits a query
2. `build_context_prompt()` retrieves the last 3 history entries
3. Prior summaries are appended to the query as `[CONTEXT FROM PRIOR ANALYSES]` block
4. The enriched query is passed to the crew subprocess via `--query`
5. The original clean query is passed via `--original-query` for report headers

### Query Differentiation

**Classifier** (`query_classifier.py`)

The classifier uses regex pattern matching (no LLM calls) to detect 5 query types:

| Type | Detection Pattern | Pipeline Hint |
|------|------------------|---------------|
| `cve_lookup` | `CVE-\d{4}-\d{4,}` | `skip_rss=True` |
| `threat_actor` | `APT\d+` or known group names (Lazarus, Fancy Bear, etc.) | `skip_rss=False` |
| `breaking_news` | "latest", "today", "breaking", "this week", etc. | `skip_rss=False` |
| `trend_analysis` | "trend", "landscape", "outlook", "forecast", etc. | `skip_rss=False` |
| `general` | Catch-all for unmatched queries | `skip_rss=False` |

**Classification Badge:**

After query submission, the TUI displays an `st.info` badge showing the detected type:
- "Detected: **CVE/Vulnerability Lookup** (RSS auto-skipped)"
- "Detected: **Breaking News Search**"

**RSS Skip Logic:**

When the classifier returns `skip_rss=True` (currently only CVE lookups), RSS is automatically disabled for that query regardless of the user's toggle state. This is because CVE lookups benefit from direct web search rather than cached feed data.

### Sidebar History Panel

The sidebar shows all queries from the current session in reverse chronological order:

- Timestamp and category
- Truncated query text (80 chars max)
- Classification type and status indicator
- "View Report" download button for completed/failed queries (partial reports available on failure)

### Executive Summary Extraction

After crew completion, `extract_executive_summary()` parses the report markdown to find the Executive Summary section. It stores the first 500 characters in the history entry. This summary is then available for `build_context_prompt()` to reference in subsequent queries.

## Limitations

- **No persistent storage**: History is lost when the Streamlit session ends or the browser tab is closed
- **No multi-session memory**: Each browser session starts fresh
- **Regex-only classification**: Complex or ambiguous queries may be classified as "general"
- **Context window**: Only the last 3 prior analyses are included as context (to avoid overloading the crew prompt)
- **Summary quality**: Executive summary extraction depends on consistent report formatting

## Future Enhancements

- Persistent conversation storage (SQLite or JSON file)
- Cross-session history with user identification
- LLM-based query classification for higher accuracy
- Explicit follow-up detection ("tell me more about...", "what about...")
- Conversation branching (fork a query from a specific history point)
