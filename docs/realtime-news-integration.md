# Real-Time News Integration Design Document

## Overview

ATLAS aggregates intelligence from multiple real-time sources across three content domains: Cybersecurity, Technology, and Finance. The system uses a multi-agent pipeline with parameterized agents and tasks that adapt their roles, expertise, and source selection based on the selected category.

## Multi-Category Architecture

### Category Definitions (`categories.py`)

Each category defines:

| Field | Purpose |
|-------|---------|
| `label` | Display name in the UI |
| `category_context` | Domain-specific backstory injected into all 5 agent prompts |
| `default_rss_domain` | Filters RSS feeds to show only relevant sources |

**Available Categories:**

| Key | Label | RSS Domain | Agent Persona |
|-----|-------|------------|---------------|
| `cybersecurity` | Cybersecurity | `cybersecurity` | Threat intel specialist with CVE/ATT&CK expertise |
| `technology` | Technology | `technology` | Tech industry analyst covering AI, cloud, semiconductors |
| `finance` | Finance | `finance` | Financial analyst with markets and policy expertise |

### Parameterized Agents (`agents.yaml`)

All 5 agents use template variables instead of hardcoded domain language:

```yaml
cybersecurity_news_analyst:
  role: "{category} News Analyst"
  goal: "Search specifically for {category} news about {query_topic}..."
  backstory: "{category_context}"
```

The `{category}` variable receives the category label (e.g. "Cybersecurity") and `{category_context}` receives the full domain expertise backstory from `categories.py`. This allows the same agent pipeline to operate with different domain expertise.

### Parameterized Tasks (`tasks.yaml`)

Tasks similarly use `{category}` throughout:

- Task descriptions reference `{category}` instead of "cybersecurity"
- Expected outputs use `{category}` for section headers
- The final report template uses `{category} Intelligence` instead of "Threat Intelligence"

### Feed Selection Flow

1. User selects a category in the TUI dropdown
2. RSS feed list in the expander filters to show only feeds matching `domain == selected_category`
3. Selected feed names are passed to `run_crew.py` via `--feeds` argument
4. `run_crew.py` loads feeds from config, filters by domain, and builds URL list for agents

## RSS Feed Inventory

### Cybersecurity (35 feeds)

| Feed | Priority | Category |
|------|----------|----------|
| Krebs on Security | High | General Security |
| Dark Reading | High | Enterprise Security |
| SecurityWeek | High | Security News |
| Threatpost | High | Threat Intelligence |
| CISA Cybersecurity Alerts | Critical | Government Alerts |
| SANS NewsBites | Medium | Training/News |
| Microsoft Security Blog | High | Vendor Security |
| Google Security Blog | Medium | Vendor Security |
| Schneier on Security | High | Analysis/Commentary |
| Ars Technica - Security | Medium | Tech Security |
| BleepingComputer | High | Malware Analysis |
| CyberScoop | Medium | Cyber Policy |
| The Hacker News | Medium | Breaking News |
| Infosecurity Magazine | Medium | Industry News |
| National Vulnerability Database | Critical | Vulnerabilities |
| UK NCSC | High | Government Alerts |
| SANS Internet Storm Center | High | Threat Intelligence |
| Wired Security | Medium | Tech Security |
| ZDNet Security | Medium | Tech Security |
| CSO Online | High | Enterprise Security |
| SC Magazine | Medium | Industry News |
| Help Net Security | Medium | Security News |
| The Record by Recorded Future | High | Threat Intelligence |
| CrowdStrike Blog | High | Vendor Security |
| Cisco Talos | High | Threat Intelligence |
| Sophos News | Medium | Vendor Security |
| WeLiveSecurity (ESET) | Medium | Threat Intelligence |
| Securelist (Kaspersky) | High | Threat Intelligence |
| Proofpoint Blog | Medium | Vendor Security |
| Graham Cluley | Medium | Analysis/Commentary |
| Troy Hunt | High | Analysis/Commentary |
| Packet Storm Security | Medium | Vulnerabilities |
| Exploit Database | High | Vulnerabilities |
| ENISA (EU Agency) | Medium | Government Alerts |
| Palo Alto Networks Unit 42 | High | Threat Intelligence |

### Technology (6 feeds)

| Feed | Priority |
|------|----------|
| Ars Technica | High |
| TechCrunch | High |
| The Verge | High |
| Wired | Medium |
| Hacker News | High |
| MIT Technology Review | High |

### Finance (6 feeds)

| Feed | Priority |
|------|----------|
| Reuters Business | High |
| Bloomberg Markets | High |
| Financial Times | High |
| MarketWatch | Medium |
| CNBC Finance | Medium |
| Seeking Alpha | Medium |

## Live Search Integration

In addition to RSS feeds, ATLAS performs live web searches via the Serper API (Google Search). The `ResilientSerperTool` wrapper provides:

- Up to 2 retries with exponential backoff (2s, 4s)
- Graceful degradation with `[SEARCH UNAVAILABLE]` message on failure
- Agents continue analysis with available data rather than halting

## Feed Health and Reliability

- **Timeout**: 30s connection timeout per feed (configured in `rss_feeds.json` settings)
- **Retry**: `ResilientScrapeTool` retries failed scrapes up to 2x with backoff
- **Graceful skip**: Failed feeds return `[SCRAPE FAILED]` message; agent continues with remaining feeds
- **Cache policy**: 60-day article retention, 500 MB max cache size
- **Update frequency**: 4-hour refresh interval (configured, enforced by cache manager agent)
- **Feed monitoring**: Enabled via `enable_feed_health_monitoring` setting

## Backward Compatibility

The `cybersecurity` category is the default. When no `--category` flag is provided to `run_crew.py`, it defaults to `cybersecurity`. All existing report formats, agent behaviors, and RSS feeds continue to work identically.
