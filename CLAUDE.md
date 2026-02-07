# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ATLAS (Aggregated Threat Learning & Analysis System) is a multi-agent threat intelligence system built on CrewAI 1.8.1 with a Streamlit dashboard. It supports multiple analysis categories (cybersecurity, technology, finance) and uses sequential AI agents to gather, analyze, and synthesize intelligence from web searches, social media (Reddit & Bluesky), and RSS feeds into markdown reports.

## Commands

```bash
# Install dependencies (uses UV package manager)
uv sync

# Run single analysis (CLI)
atlas

# Launch Streamlit dashboard (recommended)
atlas-tui
# or directly:
streamlit run src/atlas/tui.py

# Training/testing
uv run train <iterations> <filename>
uv run replay <task_id>
uv run test <iterations> <model_name>
```

There is no linter or test suite configured. The `tests/` directory contains reference files from a CrewAI Enterprise export, not runnable tests.

## Architecture

### Agent Pipeline (Sequential)

All agents use `openai/gpt-4o-mini` via LiteLLM. Execution is `Process.sequential`:

1. **News Analyst** → ResilientSerperTool (web search), max_iter=3, 90s timeout
2. **Social Media Analyst** → ResilientRedditTool + ResilientBlueskyTool, max_iter=5, 120s timeout
3. **Threat Intel Analyst** → ResilientSerperTool, max_iter=3, 90s timeout
4. **RSS Cache Manager** → ResilientScrapeTool, max_iter=20, 300s timeout
5. **Local Cache Search** → FileReadTool, max_iter=5, 120s timeout
6. **Report Synthesizer** → No tools (reasoning only), max_iter=8, 180s timeout

Crew-level: max_rpm=30, 600s watchdog timeout.

### Key Files

- `src/atlas/atlas_crew.py` — CrewAI crew definition using `@CrewBase`/`@agent`/`@task`/`@crew` decorators. Agents and tasks are auto-wired from YAML config.
- `src/atlas/tui.py` — Streamlit dashboard. Runs crew as a subprocess, polls shared state every 1s for UI updates. Includes category selector and conversation history.
- `src/atlas/run_crew.py` — Subprocess entry point with preflight checks, logging, and CLI args (`--category`, `--original-query`, `--rss`, `--feeds`).
- `src/atlas/main.py` — CLI entry points. Maps to `[project.scripts]` in pyproject.toml.
- `src/atlas/categories.py` — Three category definitions (cybersecurity, technology, finance) with social media config (subreddits, hashtags).
- `src/atlas/query_classifier.py` — Regex-based query classifier (5 types: cve_lookup, threat_actor, breaking_news, trend_analysis, general) and conversation context builder.
- `src/atlas/preflight.py` — Pre-flight checks (query validation, API key check, connectivity test). Exit code 2 on failure.
- `src/atlas/monitor.py` — Log parser with error detection for dashboard status tracking.
- `src/atlas/tools/resilient_tools.py` — Retry-capable wrappers (ResilientSerperTool, ResilientScrapeTool, ResilientRedditTool, ResilientBlueskyTool) with 2 retries and exponential backoff.
- `src/atlas/tools/reddit_search_tool.py` — Reddit search via praw (read-only). Graceful degradation if API keys missing.
- `src/atlas/tools/bluesky_search_tool.py` — Bluesky search via atproto. Graceful degradation if credentials missing.
- `src/atlas/config/agents.yaml` — Agent role/goal/backstory definitions, parameterized with `{query_topic}`, `{category}`, `{category_context}`.
- `src/atlas/config/tasks.yaml` — Task descriptions/expected outputs, parameterized with `{query_topic}`, `{use_rss_cache}`, `{subreddits}`, `{bluesky_hashtags}`, `{rss_feed_urls}`.
- `src/atlas/config/rss_feeds.json` — 47 RSS feed sources (35 cybersecurity, 6 technology, 6 finance) with domain tags and cache settings.

### CrewAI Specifics

- CrewAI's `Crew` is a Pydantic v2 model. `step_callback` and `task_callback` can be set after init but before `kickoff()`.
- `step_callback` receives `AgentAction | AgentFinish` from `crewai.agents.parser`.
- `task_callback` receives `TaskOutput` with `.agent`, `.raw`, `.description` fields.
- **task_callback is unreliable in CrewAI 1.8.1** — callbacks must be set redundantly on the Crew object, each Agent (`.step_callback`), and each Task (`.callback`) for reliability.
- `after_kickoff_callbacks` on Crew fires post-execution as a safety net.
- Crew has no `max_execution_time` field — only Agent does. Use a watchdog thread for overall timeout.

### Dashboard Threading Model

The Streamlit dashboard (`tui.py`) uses a background thread for crew execution. State is shared via a module-level `_shared_state` dict protected by `_shared_lock` (not Streamlit's `session_state`). The main thread polls this shared state and syncs to session_state on each rerun cycle.

### Reports

Generated reports are saved to `reports/atlas_intel_report-MMDDYY-HHMM.md`. The `reports/` directory is gitignored.

## Environment

Requires `.env` file with:
- `OPENAI_API_KEY` (required)
- `SERPER_API_KEY` (required — falls back to RSS-only mode if missing)
- `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` (optional — Reddit search disabled if missing)
- `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD` (optional — Bluesky search disabled if missing)

Python >=3.10, <3.15. Dependencies: crewAI 1.8.1, Streamlit, praw, atproto.
