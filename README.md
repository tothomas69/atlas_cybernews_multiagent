# ATLAS - Aggregated Threat Learning & Analysis System

A multi-agent cybersecurity threat intelligence system powered by [crewAI](https://crewai.com). ATLAS leverages AI agents to gather, analyze, and synthesize threat intelligence from multiple sources including news feeds, threat databases, and RSS caches.

This project is licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License. Commercial use is explicitly prohibited without prior written permission from the author.
## Features

- **Cybersecurity News Analysis**: Real-time search and analysis of security news
- **Threat Intelligence Gathering**: CVE analysis, threat actor profiling, IOC correlation
- **RSS Cache Management**: Local caching of cybersecurity feeds with 60-day retention
- **Intelligence Synthesis**: Comprehensive reports combining multiple intelligence sources
- **Textual TUI**: Interactive terminal interface for easy operation

## Installation

Ensure you have Python >=3.10 <3.14 installed. This project uses [UV](https://docs.astral.sh/uv/) for dependency management.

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
OPENAI_API_KEY=your_key_here
SERPER_API_KEY=your_key_here
```

### Customizing Agents and Tasks

- `src/atlas/config/agents.yaml` - Define agent roles, goals, and backstories
- `src/atlas/config/tasks.yaml` - Define task descriptions and expected outputs
- `src/atlas/atlas_crew.py` - Agent and task logic, tools configuration

## Running ATLAS

### Textual TUI (Recommended)

Launch the interactive terminal interface:

```bash
atlas-tui
```

Or:

```bash
uv run python -m atlas.main tui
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

ATLAS consists of five specialized AI agents:

1. **Cybersecurity News Analyst** - Searches and analyzes security news
2. **Threat Intelligence Analyst** - Gathers threat data from public sources
3. **RSS Cache Manager** - Maintains local feed cache with retention policies
4. **Local Cache Search Agent** - Performs fast searches on cached content
5. **Intelligence Report Synthesizer** - Produces comprehensive threat reports

## Support

For crewAI framework support:
- [Documentation](https://docs.crewai.com)
- [GitHub](https://github.com/joaomdmoura/crewai)
- [Discord](https://discord.com/invite/X4JWnZnxPb)
