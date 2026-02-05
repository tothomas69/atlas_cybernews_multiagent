"""
ATLAS - Aggregated Threat Learning & Analysis System
Streamlit Dashboard
"""
import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path

import streamlit as st

# Maximum wall-clock time (seconds) for the entire crew execution.
CREW_TIMEOUT_SECONDS = 600  # 10 minutes

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BANNER = r"""    ___   ________    ___   _____
   /   | /_  __/ /   /   | / ___/
  / /| |  / / / /   / /| | \__ \
 / ___ | / / / /___/ ___ |___/ /
/_/  |_|/_/ /_____/_/  |_/____/
"""

TASK_NAMES = [
    "News Search",
    "RSS Cache Update",
    "Threat Intel",
    "Cache Search",
    "Report Synthesis",
]

TASK_DESCRIPTIONS = [
    "Searching cybersecurity news sources",
    "Updating RSS feed cache",
    "Gathering threat intelligence data",
    "Searching local cache for matches",
    "Synthesizing final intelligence report",
]

# Agent roles assigned to each task (from agents.yaml / tasks.yaml)
TASK_AGENTS = [
    "Cybersecurity News Analyst",
    "RSS Cache Manager",
    "Threat Intelligence Analyst",
    "Local Cache Search",
    "Intelligence Report Synthesizer",
]

REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"
FEEDS_PATH = Path(__file__).resolve().parent / "config" / "rss_feeds.json"


# ---------------------------------------------------------------------------
# Thread-safe shared state (plain dict, not st.session_state)
# ---------------------------------------------------------------------------
# The background crew thread writes to this dict.
# The Streamlit main loop copies values into st.session_state each rerun.

_shared_lock = threading.Lock()
_shared_state: dict = {
    "running": False,
    "task_statuses": ["pending"] * len(TASK_NAMES),
    "task_times": [None] * len(TASK_NAMES),
    "log_lines": [],
    "crew_error": None,
    "crew_done": False,
    "latest_report_path": None,
    "start_time": None,
    "query_topic": None,
}


def _shared_get(key):
    with _shared_lock:
        val = _shared_state[key]
        if isinstance(val, list):
            return list(val)
        return val


def _shared_set(key, val):
    with _shared_lock:
        _shared_state[key] = val


def _shared_snapshot():
    """Return a full copy of the shared state."""
    with _shared_lock:
        return {
            k: list(v) if isinstance(v, list) else v
            for k, v in _shared_state.items()
        }


def _shared_append_log(msg: str):
    with _shared_lock:
        _shared_state["log_lines"].append(msg)


def _shared_set_task(idx, status, timestamp=None):
    with _shared_lock:
        _shared_state["task_statuses"][idx] = status
        if timestamp is not None:
            _shared_state["task_times"][idx] = timestamp


# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

def _init_session_state():
    """Initialise session_state keys on first run."""
    defaults = {
        "running": False,
        "task_statuses": ["pending"] * len(TASK_NAMES),
        "task_times": [None] * len(TASK_NAMES),
        "log_lines": [],
        "crew_error": None,
        "crew_done": False,
        "latest_report_path": None,
        "start_time": None,
        "query_topic": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _sync_from_shared():
    """Copy shared state into st.session_state (runs on main thread)."""
    snap = _shared_snapshot()
    for key, val in snap.items():
        st.session_state[key] = val


# ---------------------------------------------------------------------------
# Crew execution (runs in a background thread)
# ---------------------------------------------------------------------------

def _mark_complete():
    """Mark the run as finished in shared state."""
    now = datetime.now().strftime("%H:%M:%S")
    with _shared_lock:
        for i in range(len(TASK_NAMES)):
            _shared_state["task_statuses"][i] = "complete"
            if _shared_state["task_times"][i] is None:
                _shared_state["task_times"][i] = now
    _shared_append_log(f"[{now}] Analysis complete. Report saved.")
    _shared_set("crew_done", True)
    _shared_set("running", False)


def _run_crew(query: str, use_rss: bool):
    """Execute the ATLAS crew in a background thread.
    Only touches _shared_state, never st.session_state.
    """
    from atlas.atlas_crew import AtlasCrew
    from crewai.agents.parser import AgentAction, AgentFinish

    # --- Overall timeout watchdog ---
    deadline = time.monotonic() + CREW_TIMEOUT_SECONDS
    timed_out = threading.Event()

    def _watchdog():
        remaining = deadline - time.monotonic()
        if remaining > 0:
            timed_out.wait(timeout=remaining)
        if not timed_out.is_set():
            timed_out.set()
            now = datetime.now().strftime("%H:%M:%S")
            _shared_append_log(
                f"[{now}] Timeout: crew exceeded {CREW_TIMEOUT_SECONDS}s limit"
            )
            with _shared_lock:
                for i, s in enumerate(_shared_state["task_statuses"]):
                    if s == "running":
                        _shared_state["task_statuses"][i] = "error"
                        _shared_state["task_times"][i] = now
            _shared_set("crew_error", f"Timed out after {CREW_TIMEOUT_SECONDS}s")
            _shared_set("crew_done", True)
            _shared_set("running", False)
            os._exit(1)

    watchdog = threading.Thread(target=_watchdog, daemon=True)
    watchdog.start()

    try:
        inputs = {
            "query_topic": query,
            "use_rss_cache": "enabled" if use_rss else "disabled",
        }

        crew_instance = AtlasCrew()
        crew_obj = crew_instance.crew()

        # Timestamped report file
        timestamp = datetime.now().strftime("%m%d%y-%H%M")
        report_filename = f"atlas_intel_report-{timestamp}.md"
        report_path = REPORTS_DIR / report_filename
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        crew_obj.tasks[-1].output_file = str(report_path)
        _shared_set("latest_report_path", str(report_path))

        # Track current agent by task index
        task_counter = {"n": 0}

        def _current_agent() -> str:
            idx = task_counter["n"]
            if idx < len(TASK_AGENTS):
                return TASK_AGENTS[idx]
            return "Agent"

        # Step callback — logs each agent action in real time
        def _on_step(step):
            try:
                now = datetime.now().strftime("%H:%M:%S")
                agent = _current_agent()
                if isinstance(step, AgentAction):
                    tool = getattr(step, "tool", None) or "reasoning"
                    thought = (getattr(step, "thought", None) or "").strip()
                    if len(thought) > 120:
                        thought = thought[:117] + "..."
                    if tool and tool != "reasoning":
                        _shared_append_log(
                            f"[{now}] {agent} -> using tool: {tool}"
                        )
                    if thought:
                        _shared_append_log(f"         {thought}")
                elif isinstance(step, AgentFinish):
                    _shared_append_log(
                        f"[{now}] {agent} -> finished reasoning"
                    )
                else:
                    _shared_append_log(
                        f"[{now}] {agent} -> step ({type(step).__name__})"
                    )
            except Exception as cb_err:
                _shared_append_log(f"[step_callback error: {cb_err}]")

        # Task callback — fires when each task completes
        def _on_task_complete(output):
            try:
                idx = task_counter["n"]
                now = datetime.now().strftime("%H:%M:%S")
                agent_name = getattr(output, "agent", None) or _current_agent()
                if idx < len(TASK_NAMES):
                    _shared_set_task(idx, "complete", now)
                    _shared_append_log(
                        f"[{now}] {agent_name} completed: {TASK_NAMES[idx]}"
                    )
                task_counter["n"] = idx + 1
                if task_counter["n"] < len(TASK_NAMES):
                    next_agent = TASK_AGENTS[task_counter["n"]]
                    _shared_set_task(task_counter["n"], "running")
                    _shared_append_log(
                        f"[{now}] {next_agent} starting: "
                        f"{TASK_NAMES[task_counter['n']]}"
                    )
            except Exception as cb_err:
                _shared_append_log(f"[task_callback error: {cb_err}]")

        # --- Wire callbacks directly onto every agent and task ---
        # Setting on the Crew alone relies on prepare_kickoff() propagation
        # which can be unreliable. Belt-and-suspenders: set everywhere.
        crew_obj.step_callback = _on_step
        crew_obj.task_callback = _on_task_complete
        for agent in crew_obj.agents:
            agent.step_callback = _on_step
        for task in crew_obj.tasks:
            if not task.callback:
                task.callback = _on_task_complete

        # Use after_kickoff_callbacks for reliable completion detection.
        # This fires inside kickoff() right after all tasks finish,
        # even if the code after kickoff() never executes.
        crew_obj.after_kickoff_callbacks.append(
            lambda result: (_mark_complete(), result)[1]
        )

        _shared_append_log(
            f"[{datetime.now().strftime('%H:%M:%S')}] Crew initialized, "
            f"starting kickoff..."
        )

        crew_obj.kickoff(inputs=inputs)

        # Redundant safety net — mark complete even if the
        # after_kickoff_callback was somehow skipped.
        if not _shared_get("crew_done"):
            _mark_complete()

    except Exception as exc:
        now = datetime.now().strftime("%H:%M:%S")
        with _shared_lock:
            for i, s in enumerate(_shared_state["task_statuses"]):
                if s == "running":
                    _shared_state["task_statuses"][i] = "error"
                    _shared_state["task_times"][i] = now
        _shared_set("crew_error", str(exc))
        _shared_append_log(f"[{now}] Error: {exc}")
        _shared_set("crew_done", True)

    finally:
        _shared_set("running", False)
        timed_out.set()  # cancel watchdog


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def _load_latest_report() -> str:
    """Return the contents of the latest report, or a placeholder."""
    try:
        report_path = st.session_state.get("latest_report_path")
        if report_path:
            p = Path(report_path)
            if p.exists():
                return p.read_text(encoding="utf-8")

        candidates = sorted(
            REPORTS_DIR.glob("atlas_intel_report-*.md"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if candidates:
            return candidates[0].read_text(encoding="utf-8")
    except Exception as exc:
        return f"*Error loading report: {exc}*"

    return "*No report file found. Run an analysis to generate one.*"


def _load_feeds():
    """Return feeds list from config JSON."""
    try:
        data = json.loads(FEEDS_PATH.read_text(encoding="utf-8"))
        feeds = data.get("feeds", [])
        return [
            {
                "Name": f.get("name", ""),
                "Category": f.get("category", ""),
                "Priority": f.get("priority", ""),
                "Active": f.get("active", ""),
                "URL": f.get("url", ""),
            }
            for f in feeds
        ]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Progress rendering
# ---------------------------------------------------------------------------

def _format_elapsed() -> str:
    """Return a human-readable elapsed time string."""
    start = st.session_state.get("start_time")
    if start is None:
        return ""
    elapsed = int(time.time() - start)
    mins, secs = divmod(elapsed, 60)
    if mins > 0:
        return f"{mins}m {secs}s"
    return f"{secs}s"


_PROGRESS_CSS = """
<style>
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}
.agent-name {
    font-size: 0.78em;
    margin-left: 1.6em;
    display: block;
    line-height: 1.4;
}
.agent-pending { color: #6e7681; }
.agent-running {
    color: #f0883e;
    animation: pulse 1.8s ease-in-out infinite;
}
.agent-complete { color: #3fb950; }
.agent-error { color: #f85149; }
</style>
"""


def _render_task_progress():
    """Render the vertical task progress tracker."""
    statuses = st.session_state.task_statuses
    times = st.session_state.task_times
    completed = sum(1 for s in statuses if s == "complete")
    total = len(TASK_NAMES)

    # Inject CSS once
    st.markdown(_PROGRESS_CSS, unsafe_allow_html=True)

    # Overall progress bar
    progress_frac = completed / total
    st.progress(progress_frac, text=f"Overall: {completed}/{total} tasks complete")

    # Task rows with agent names
    for i, (name, desc, agent) in enumerate(zip(TASK_NAMES, TASK_DESCRIPTIONS, TASK_AGENTS)):
        status = statuses[i]
        ts = times[i] or ""

        if status == "running":
            st.markdown(f":material/pending: :orange[**{name}**]")
            st.markdown(
                f'<span class="agent-name agent-running">'
                f"&#9654; {agent} &mdash; {desc}</span>",
                unsafe_allow_html=True,
            )
        elif status == "complete":
            st.markdown(f":material/check_circle: :green[**{name}**]")
            st.markdown(
                f'<span class="agent-name agent-complete">'
                f"&#10003; {agent} &middot; {ts}</span>",
                unsafe_allow_html=True,
            )
        elif status == "error":
            st.markdown(f":material/error: :red[**{name}**]")
            st.markdown(
                f'<span class="agent-name agent-error">'
                f"&#10007; {agent} &mdash; Failed &middot; {ts}</span>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f":material/radio_button_unchecked: {name}")
            st.markdown(
                f'<span class="agent-name agent-pending">{agent}</span>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# Streamlit App
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="ATLAS",
        page_icon=":material/shield:",
        layout="wide",
    )

    _init_session_state()

    # Sync shared state from background thread into session_state
    if _shared_get("running") or _shared_get("crew_done"):
        _sync_from_shared()

    # ---- Sidebar ----
    with st.sidebar:
        st.code(BANNER, language=None)
        st.caption("Aggregated Threat Learning & Analysis System")
        st.divider()

        query = st.text_input(
            "Query Topic",
            placeholder="e.g. ransomware, APT groups, CVE-2024-...",
        )
        use_rss = st.toggle("Enable RSS Cache", value=True)

        is_running = st.session_state.running
        if st.button(
            "Running..." if is_running else "Run Analysis",
            disabled=is_running,
            type="primary",
            icon=":material/hourglass_top:" if is_running else ":material/play_arrow:",
        ):
            if not query.strip():
                st.error("Please enter a query topic.")
            else:
                # Reset shared state — mark first task running immediately
                now_str = datetime.now().strftime("%H:%M:%S")
                initial_statuses = ["pending"] * len(TASK_NAMES)
                initial_statuses[0] = "running"
                with _shared_lock:
                    _shared_state.update({
                        "running": True,
                        "crew_done": False,
                        "crew_error": None,
                        "task_statuses": initial_statuses,
                        "task_times": [None] * len(TASK_NAMES),
                        "start_time": time.time(),
                        "query_topic": query.strip(),
                        "log_lines": [
                            f"[{now_str}] Analysis started",
                            f"  Query: {query.strip()}",
                            f"  RSS Cache: {'enabled' if use_rss else 'disabled'}",
                            f"  Timeout: {CREW_TIMEOUT_SECONDS}s",
                            f"[{now_str}] {TASK_AGENTS[0]} starting: "
                            f"{TASK_NAMES[0]}",
                        ],
                    })

                _sync_from_shared()

                thread = threading.Thread(
                    target=_run_crew,
                    args=(query.strip(), use_rss),
                    daemon=True,
                )
                thread.start()
                st.rerun()

        if st.session_state.running:
            elapsed = _format_elapsed()
            st.info(f"Analysis in progress... ({elapsed})")
        elif st.session_state.crew_error:
            st.error(f"Failed: {st.session_state.crew_error}")

    # When done, show the report directly instead of the dashboard
    crew_done = st.session_state.crew_done
    crew_error = st.session_state.crew_error

    if crew_done and not crew_error:
        # ---- Show report front and centre ----
        elapsed = _format_elapsed()
        st.success(f"Analysis complete ({elapsed})")

        report_content = _load_latest_report()
        st.markdown(report_content)

    else:
        # ---- Main area tabs (while running or on error) ----
        tab_dashboard, tab_report, tab_feeds = st.tabs([
            ":material/dashboard: Dashboard",
            ":material/description: Report",
            ":material/rss_feed: Feeds",
        ])

        with tab_dashboard:
            col_progress, col_log = st.columns([1, 2])

            with col_progress:
                st.subheader("Agent Progress", divider="blue")
                _render_task_progress()

                if crew_error:
                    st.error(f"Analysis failed: {crew_error}")

            with col_log:
                st.subheader("Activity Log", divider="blue")
                log_lines = st.session_state.log_lines
                log_text = (
                    "\n".join(log_lines) if log_lines
                    else "Waiting for analysis..."
                )
                st.code(log_text, language=None, wrap_lines=True)

        with tab_report:
            query_topic = st.session_state.get("query_topic")
            if query_topic:
                st.markdown(f"**Query:** {query_topic}")
                st.divider()
            report_content = _load_latest_report()
            st.markdown(report_content)

        with tab_feeds:
            feeds = _load_feeds()
            if feeds:
                st.dataframe(feeds, width="stretch")
            else:
                st.warning("Could not load RSS feeds configuration.")

    # ---- Auto-rerun while crew is running, stop when done ----
    if st.session_state.running:
        time.sleep(1)
        st.rerun()


if __name__ == "__main__":
    main()
