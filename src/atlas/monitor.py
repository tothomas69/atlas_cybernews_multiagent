#!/usr/bin/env python3
import os
import re
import time
from datetime import datetime, UTC
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent  # repo root
CURRENT_LOG_PTR = ROOT / "logs" / "atlas_current_log_path.txt"
SIGNAL_LOG = ROOT / "logs" / "signals.log"

POLL_SECS = float(os.environ.get("TEAMAI_WATCH_POLL", "0.25"))
PTR_POLL_SECS = float(os.environ.get("ATLAS_PTR_POLL", "0.5"))

TASK_LABELS = {
    "smart_cybersecurity_news_analysis": "Live news scan",
    "social_media_analysis": "Social media sweep",
    "update_rss_cache": "Refreshing RSS cache",
    "gather_threat_intelligence_data": "Intelligence sweep",
    "rss_cache_search": "Searching saved feeds",
    "final_intelligence_synthesis_report": "Writing final report",
}

RE_BLOCK_CREW_START   = re.compile(r"\bCrew Execution Started\b")
RE_BLOCK_TASK_START   = re.compile(r"\bTask Started\b")
RE_BLOCK_AGENT_START  = re.compile(r"\bAgent Started\b")
RE_BLOCK_TOOL_START   = re.compile(r"\bTool Execution Started\b")
RE_BLOCK_AGENT_FINAL  = re.compile(r"\bAgent Final Answer\b")
RE_BLOCK_TASK_DONE    = re.compile(r"\bTask Completed\b")
RE_BLOCK_CREW_DONE    = re.compile(r"\bCrew Execution Completed\b")
RE_ERROR              = re.compile(r"\[ERROR]|Traceback \(most recent call last\)", re.IGNORECASE)

RE_ID    = re.compile(r"^\s*ID:\s*([0-9a-fA-F-]{16,})\s*$")
RE_NAME  = re.compile(r"^\s*Name:\s*([A-Za-z0-9_\-]+)\s*$")
RE_AGENT = re.compile(r"^\s*Agent:\s*(.+?)\s*$")
RE_TOOL  = re.compile(r"^\s*Tool:\s*(.+?)\s*$")


def _ts() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")

def _clean_line(line: str) -> str:
    line = line.rstrip("\n").strip()
    if line.startswith("│"):
        line = line.lstrip("│").strip()
    return line

def _sanitize(msg: str) -> str:
    replacements = {
        "—": "-",
        "–": "-",
        "“": "\"",
        "”": "\"",
        "’": "'",
        "…": "..."
    }
    for k, v in replacements.items():
        msg = msg.replace(k, v)
    return msg

def emit(level: str, msg: str) -> None:
    SIGNAL_LOG.parent.mkdir(parents=True, exist_ok=True)
    msg = _sanitize(msg)
    out = f"{_ts()}|{level}|{msg}\n"
    with open(SIGNAL_LOG, "a", encoding="utf-8") as f:
        f.write(out)

def human_task(name: str) -> str:
    return TASK_LABELS.get(name, name)

def read_team_log_from_ptr() -> Path | None:
    if not CURRENT_LOG_PTR.exists():
        return None
    p = CURRENT_LOG_PTR.read_text(encoding="utf-8", errors="replace").strip()
    return Path(p) if p else None

def main():
    emit("info", f"Monitor started - waiting for {CURRENT_LOG_PTR}")

    # Current run tracking
    current_team_log: Path | None = None
    f = None

    # Parse state
    tracking_id_shown = False
    pending = None

    last_ptr_check = 0.0

    while True:
        # Poll 5pointer file to discover/switch to current run log
        now = time.time()
        if now - last_ptr_check >= PTR_POLL_SECS:
            last_ptr_check = now
            candidate = read_team_log_from_ptr()

            if candidate and candidate != current_team_log:
                current_team_log = candidate
                tracking_id_shown = False
                pending = None

                try:
                    if f:
                        f.close()
                    # For per-run logs, read from the beginning so we catch Crew Execution Started
                    f = open(current_team_log, "r", encoding="utf-8", errors="replace")
                    f.seek(0, os.SEEK_SET)

                    emit("info", f"Attached to run log: {current_team_log}")
                except FileNotFoundError:
                    emit("warning", f"Run log not found yet: {current_team_log}")
                    f = None

        if not f:
            time.sleep(POLL_SECS)
            continue

        raw = f.readline()
        if not raw:
            time.sleep(POLL_SECS)
            continue

        line = _clean_line(raw)
        if not line:
            continue

        # Block header detection
        if RE_BLOCK_CREW_START.search(line):
            pending = "crew_start"
            tracking_id_shown = False
            continue

        if RE_BLOCK_TASK_START.search(line):
            pending = "task_start"
            continue

        if RE_BLOCK_AGENT_START.search(line):
            pending = "agent_start"
            continue

        if RE_BLOCK_TOOL_START.search(line):
            pending = "tool_start"
            continue

        if RE_BLOCK_AGENT_FINAL.search(line):
            pending = "agent_final"
            continue

        if RE_BLOCK_TASK_DONE.search(line):
            pending = "task_done"
            continue

        if RE_BLOCK_CREW_DONE.search(line):
            pending = None
            emit("success", "All agents have reported back - your ATLAS report is ready. Finalizing and delivering your results.")
            continue

        # Field parsing within blocks
        if pending == "crew_start":
            m = RE_ID.match(line)
            if m and not tracking_id_shown:
                crew_id = m.group(1)

                # Clear old signals at the start of each job
                open(SIGNAL_LOG, "w").close()

                emit("info", f"ATLAS Agents activated - your query is now being worked. Tracking ID: {crew_id}. Launching the agent crew.")
                tracking_id_shown = True
                pending = None
            continue

        if pending == "task_start":
            m = RE_NAME.match(line)
            if m:
                task = m.group(1)
                emit("info", f"Starting step: {human_task(task)}. Preparing inputs and kicking off work…")
                pending = None
            continue

        if pending == "agent_start":
            m = RE_AGENT.match(line)
            if m:
                agent = m.group(1)
                emit("info", f"AI Agent persona {agent} beginning queries. Scanning sources and gathering evidence.")
                pending = None
            continue

        if pending == "tool_start":
            m = RE_TOOL.match(line)
            if m:
                tool = m.group(1)
                emit("info", f"Working now: {tool}. Pulling results and checking relevance.")
                pending = None
            continue

        if pending == "agent_final":
            m = RE_AGENT.match(line)
            if m:
                agent = m.group(1)
                emit("success", f"{agent} finished their pass. Summarizing what they found.")
                pending = None
            continue

        if pending == "task_done":
            m = RE_NAME.match(line)
            if m:
                task = m.group(1)
                emit("success", f"Step complete: {human_task(task)}. Handing results to the next stage.")
                pending = None
            continue

        # Detect errors in log output
        if RE_ERROR.search(line):
            emit("warning", f"Issue detected in crew log: {line[:200]}")
            continue

if __name__ == "__main__":
    main()