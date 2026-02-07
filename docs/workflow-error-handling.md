# Workflow & Error Handling Design Document

## Overview

ATLAS implements a defense-in-depth error handling strategy across three layers: pre-flight validation, resilient tool execution, and runtime recovery. The system is designed to never leave the user empty-handed — even on failure, a partial report is generated.

## Process Flow

```
User Query
    |
    v
[Query Validation] ──── invalid ──> Error message (exit 2)
    |
    v
[API Key Check] ──── OPENAI missing ──> Error (exit 2)
    |                 SERPER missing ──> Warning, force RSS-only
    v
[Connectivity Test] ── OpenAI unreachable ──> Error (exit 2)
    |                   Serper unreachable ──> Warning only
    v
[Crew Creation]
    |
    v
[Sequential Agent Pipeline]
    |   News Analyst ──> ResilientSerperTool (retry 2x)
    |   RSS Cache Manager ──> ResilientScrapeTool (retry 2x)
    |   Threat Intel Analyst ──> ResilientSerperTool (retry 2x)
    |   Cache Search Agent ──> FileReadTool
    |   Report Synthesizer ──> No tools
    |
    v
[Report Output] ──── success ──> Full report (exit 0)
                      failure ──> Partial report (exit 1)
                      timeout ──> Process killed by watchdog
```

## Pre-Flight Checks (`preflight.py`)

Pre-flight validation runs before crew creation in `run_crew.py`. All checks return a `PreflightResult` dataclass:

```python
@dataclass
class PreflightResult:
    ok: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
```

### Query Validation
- **Empty check**: Rejects empty or whitespace-only queries
- **Length limits**: Minimum 3 characters, maximum 500 characters
- **Sanitization**: Strips `< > { } [ ]` characters to prevent injection

### API Key Check
- **OPENAI_API_KEY** (required): Produces an error if missing — crew cannot function without LLM access
- **SERPER_API_KEY** (optional): Produces a warning if missing. When missing, `run_crew.py` forces `--rss=enabled` as a fallback so the crew can still gather data from RSS feeds

### Connectivity Test
- **OpenAI**: `GET /v1/models` with 10s timeout. Checks for 401 (invalid key) and 5xx (server issues)
- **Serper**: `POST /search` with minimal payload and 10s timeout. Failures produce warnings only (search is non-critical)

## Resilient Tool Wrappers (`tools/resilient_tools.py`)

### ResilientSerperTool
Wraps `SerperDevTool` from crewai_tools:
- **Retries**: Up to 2 additional attempts after initial failure
- **Backoff**: Exponential — 2s after 1st failure, 4s after 2nd
- **Failure message**: Returns `[SEARCH UNAVAILABLE] Web search for '<query>' failed after 3 attempts: <error>. Continue analysis using other available data sources.`
- **Tool name**: Inherits from SerperDevTool, so `monitor.py` regex continues to recognize it

### ResilientScrapeTool
Wraps `ScrapeWebsiteTool` from crewai_tools:
- **Retries**: Same 2x retry with exponential backoff
- **Failure message**: Returns `[SCRAPE FAILED] Could not scrape '<url>' after 3 attempts: <error>. Skip this feed and continue with remaining sources.`
- **Agent behavior**: The RSS Cache Manager agent sees the failure message and moves to the next feed URL in its list

## Runtime Error Handling (`run_crew.py`)

### Logging
All operations use Python's `logging` module with `INFO` level output to stdout (which the TUI captures to the log file):

```
2026-02-06 10:15:32 [WARNING] atlas.run_crew: Preflight: SERPER_API_KEY is not set...
2026-02-06 10:15:33 [INFO] atlas.run_crew: Crew execution completed successfully.
```

### Crew Execution Wrapper
`crew_obj.kickoff()` is wrapped in try/except:
- **Success**: Logs completion, exits with code 0
- **Failure**: Logs the full traceback, calls `_write_partial_report()`, exits with code 1

### Partial Report Generation
On runtime failure, `_write_partial_report()` creates a minimal markdown report containing:
- The original query
- Timestamp
- Full error traceback
- Recommendations for troubleshooting

This ensures the user always gets a downloadable file, even on failure.

## Watchdog Timeout (`tui.py`)

The Streamlit TUI enforces a hard timeout on the crew subprocess:

- **Timeout**: `CREW_TIMEOUT_SECONDS = 600` (10 minutes)
- **Enforcement**: On each poll cycle (every 2s), if `elapsed > CREW_TIMEOUT_SECONDS` and the subprocess is still running, `proc.kill()` is called
- **UI feedback**: Status is set to `error` with `error_type = "timeout"`, displaying "Analysis timed out after 10 minutes"
- **History**: The conversation history entry is marked with `status = "timeout"`

## Error Code Inventory

| Exit Code | Meaning | Source | TUI Display |
|-----------|---------|--------|-------------|
| 0 | Success | `run_crew.py` normal completion | "Analysis complete!" |
| 1 | Runtime failure | `run_crew.py` crew execution error | "Analysis failed due to a runtime error." |
| 2 | Pre-flight failure | `run_crew.py` validation/API checks | "Pre-flight checks failed." |
| N/A | Timeout | `tui.py` watchdog kills process | "Analysis timed out after 10 minutes." |

## Error Detection in Monitor (`monitor.py`)

The log monitor (`monitor.py`) detects errors in real-time using a regex pattern:

```python
RE_ERROR = re.compile(r"\[ERROR]|Traceback \(most recent call last\)", re.IGNORECASE)
```

When detected, it emits a warning signal that the TUI's progress card displays in real-time, so users can see issues as they happen rather than waiting for completion.

## Fallback Mechanisms Summary

| Scenario | Detection | Fallback |
|----------|-----------|----------|
| Serper API key missing | Pre-flight warning | Force RSS-only mode |
| Serper search fails | ResilientSerperTool retry exhausted | `[SEARCH UNAVAILABLE]` message; agent uses other data |
| RSS feed scrape fails | ResilientScrapeTool retry exhausted | `[SCRAPE FAILED]` message; agent skips feed |
| OpenAI API unreachable | Pre-flight error | Exit 2, partial report with error details |
| Crew execution crashes | try/except in run_crew.py | Partial report with traceback, exit 1 |
| Crew hangs/exceeds timeout | TUI watchdog timer | Process killed, timeout error displayed |
| CVE query with RSS enabled | Query classifier hint | RSS auto-disabled for efficiency |
