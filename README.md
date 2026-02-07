# ATLAS - Aggregated Threat Learning & Analysis System

A multi-agent threat intelligence system powered by [crewAI](https://crewai.com). ATLAS leverages six AI agents to gather, analyze, and synthesize intelligence from web searches, social media (Reddit & Bluesky), RSS feeds, and threat databases into comprehensive markdown reports.

This project is licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License. Commercial use is explicitly prohibited without prior written permission from the author.

## Features

- **Multi-Category Analysis**: Supports cybersecurity (default), technology, and finance domains
- **News Intelligence**: Real-time web search and analysis via SerperDev
- **Social Media Intelligence**: Reddit and Bluesky monitoring for community discussions, expert opinions, and trending topics
- **Threat Intelligence Gathering**: CVE analysis, threat actor profiling, IOC correlation
- **RSS Cache Management**: Local caching of 47 feeds (35 cyber, 6 tech, 6 finance) with 60-day retention
- **Query Classification**: Automatic query type detection (CVE lookup, threat actor, breaking news, trend analysis, general)
- **Conversation History**: Session-based context from prior analyses enriches follow-up queries
- **Intelligence Synthesis**: Comprehensive reports combining all intelligence sources
- **Streamlit Dashboard**: Interactive web UI with category selector, feed management, and real-time progress tracking

## Installation

Ensure you have Python >=3.10, <3.15 installed. This project uses [UV](https://docs.astral.sh/uv/) for dependency management.

```bash
pip install uv
```

Install dependencies:

```bash
uv sync
```

Or using crewAI CLI:

```bash
crewai install
```

## Configuration

Add your API keys to a `.env` file:

```
# Required
OPENAI_API_KEY=your_key_here
SERPER_API_KEY=your_key_here

# Optional — Reddit search (gracefully disabled if missing)
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=atlas/1.0

# Optional — Bluesky search (gracefully disabled if missing)
BLUESKY_HANDLE=your.handle.bsky.social
BLUESKY_APP_PASSWORD=your_app_password
```

### Customizing Agents and Tasks

- `src/atlas/config/agents.yaml` - Define agent roles, goals, and backstories
- `src/atlas/config/tasks.yaml` - Define task descriptions and expected outputs
- `src/atlas/atlas_crew.py` - Agent and task logic, tools configuration

## Running ATLAS

### Streamlit Dashboard (Recommended)

Launch the interactive web dashboard:

```bash
atlas-tui
```

Or directly:

```bash
streamlit run src/atlas/tui.py
```

### Command Line

Run a single analysis:

```bash
atlas
```

Or:

```bash
crewai run
```

### Training and Testing

```bash
# Train the crew
uv run train <iterations> <filename>

# Replay from a specific task
uv run replay <task_id>

# Test the crew
uv run test <iterations> <model_name>
```

## Architecture

ATLAS uses a sequential pipeline of six specialized AI agents (all powered by `gpt-4o-mini` via LiteLLM):

1. **News Analyst** — Searches and analyzes news via web search (SerperDev)
2. **Social Media Analyst** — Monitors Reddit communities and Bluesky feeds for discussions, expert opinions, and trending topics
3. **Threat Intelligence Analyst** — Gathers threat data from public sources and databases
4. **RSS Cache Manager** — Scrapes and caches articles from category-specific RSS feeds (60-day retention)
5. **Local Cache Search Agent** — Performs fast keyword search and relevance scoring on cached content
6. **Intelligence Report Synthesizer** — Fuses all upstream agent outputs into a comprehensive markdown report

## Support

For crewAI framework support:
- [Documentation](https://docs.crewai.com)
- [GitHub](https://github.com/joaomdmoura/crewai)
- [Discord](https://discord.com/invite/X4JWnZnxPb)
