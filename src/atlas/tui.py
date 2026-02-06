"""
ATLAS - Aggregated Threat Learning & Analysis System
Streamlit Dashboard (minimal)
"""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import streamlit as st

FEEDS_PATH = Path(__file__).resolve().parent / "config" / "rss_feeds.json"


def load_feeds():
    """Load RSS feeds from config."""
    try:
        data = json.loads(FEEDS_PATH.read_text())
        return data.get("feeds", [])
    except Exception:
        return []

st.markdown("""
<style>
/* Reduce top padding to move content up */
.block-container { padding-top: 2rem !important; }
.atlas-progress {
  background: rgba(40, 255, 90, 0.10);
  border: 1px solid rgba(40, 255, 90, 0.35);
  border-left: 6px solid rgba(40, 255, 90, 0.75);
  border-radius: 10px;
  padding: 12px 14px;
  margin: 0.25rem 0 0.75rem 0;
  box-shadow: 0 1px 8px rgba(0,0,0,0.08);
}
.atlas-progress .title {
  color: #39FF14;
  font-weight: 700;
  margin: 0 0 4px 0;
}
.atlas-progress .body {
  color: #39FF14;
  opacity: 0.92;
  margin: 0;
  white-space: pre-wrap;
}
/* Match Submit button to st.info blue */
.stButton > button[kind="primary"] {
  background-color: #1E88E5 !important;
  border-color: #1E88E5 !important;
}
.stButton > button[kind="primary"]:hover {
  background-color: #1565C0 !important;
  border-color: #1565C0 !important;
}
/* Query label in same blue */
div[data-testid="stTextInput"] label {
  color: #1E88E5 !important;
}
/* Text input focus outline */
div[data-testid="stTextInput"] input:focus {
  border-color: #1E88E5 !important;
  box-shadow: 0 0 0 1px #1E88E5 !important;
}
/* Toggle switch when enabled */
div[data-testid="stToggle"] label span[data-checked="true"] {
  background-color: #1E88E5 !important;
}
div[data-testid="stToggle"] input:checked + div {
  background-color: #1E88E5 !important;
}
/* Multiselect tags/pills */
div[data-testid="stMultiSelect"] span[data-baseweb="tag"] {
  background-color: #1E88E5 !important;
}
/* Expander header */
div[data-testid="stExpander"] summary {
  color: #1E88E5 !important;
}
</style>
""", unsafe_allow_html=True)

CREW_TIMEOUT_SECONDS = 600

REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"
LOGS_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
RUN_CREW_SCRIPT = Path(__file__).resolve().parent / "run_crew.py"

CURRENT_LOG_PTR = LOGS_DIR / "atlas_current_log_path.txt"
SIGNAL_LOG = LOGS_DIR / "signals.log"

def get_latest_signal():
    if not SIGNAL_LOG.exists():
        return None
    lines = SIGNAL_LOG.read_text(errors="replace").splitlines()
    if not lines:
        return None
    ts, level, msg = lines[-1].split("|", 2)
    return ts, level, msg

LOGO_PATH = Path(__file__).resolve().parent / "config" / "atlas.png"

def main():
    st.set_page_config(page_title="ATLAS", page_icon=":material/shield:")

    st.image(str(LOGO_PATH), use_container_width=True)

    st.write("")

    # Init session state
    if "status" not in st.session_state:
        st.session_state.status = "idle"
        st.session_state.start_time = None
        st.session_state.report_path = None
        st.session_state.log_path = None
        st.session_state.proc = None

    # Init session state
    if "query_value" not in st.session_state:
        st.session_state.query_value = ""
    if "query" not in st.session_state:
        st.session_state.query = st.session_state.query_value  # keep old value if any

    def _on_query_change():
        # Keep your existing variable updated so the rest of your code doesn't need changes
        st.session_state.query_value = st.session_state.query

    query = st.text_input(
        "Enter Query for Atlas to Begin:",
        key="query",
        placeholder="type query here, then click submit",
        on_change=_on_query_change,
    )

    # RSS settings
    feeds = load_feeds()
    feed_names = [f["name"] for f in feeds]

    with st.expander(f"RSS Feed Settings ({len(feeds)})", expanded=False):
        use_rss = st.toggle("Enable RSS Feed Analysis", value=False)

        if use_rss:
            selected_feeds = st.multiselect(
                "Select RSS feeds to include:",
                options=feed_names,
                default=feed_names,  # all selected by default
            )
        else:
            selected_feeds = []

    status = st.session_state.status

    if st.button("Submit Query", disabled=(status == "running"), type="primary"):
        if not query.strip():
            st.error("Please enter a query.")
            st.stop()

        timestamp = datetime.now().strftime("%m%d%y-%H%M")
        report_path = str(REPORTS_DIR / f"atlas_intel_report-{timestamp}.md")
        log_path = str(LOGS_DIR / f"atlas_log-{timestamp}.txt")

        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        LOGS_DIR.mkdir(parents=True, exist_ok=True)

        # write pointer only once log_path exists
        CURRENT_LOG_PTR.write_text(log_path)

        # Build command with RSS settings
        cmd = [
            sys.executable, str(RUN_CREW_SCRIPT),
            "--query", query.strip(),
            "--report", report_path,
            "--log", log_path,
            "--rss", "enabled" if use_rss else "disabled",
        ]
        if use_rss and selected_feeds:
            cmd.extend(["--feeds", ",".join(selected_feeds)])

        proc = subprocess.Popen(
            cmd,
            stdout=open(log_path, "w"),
            stderr=subprocess.STDOUT,
        )

        st.session_state.status = "running"
        st.session_state.start_time = time.time()
        st.session_state.report_path = report_path
        st.session_state.log_path = log_path
        st.session_state.proc = proc
        st.rerun()

    if status == "done":
        if st.button("New Query"):
            st.session_state.status = "idle"
            st.session_state.report_path = None
            st.session_state.log_path = None
            st.session_state.query_value = ""
            st.session_state.proc = None
            st.rerun()

    # --- Status display ---
    st.divider()

    if status == "running":
        proc = st.session_state.proc
        poll = proc.poll() if proc else 0

        if poll is None:
            # Still running
            elapsed = int(time.time() - st.session_state.start_time)
            mins, secs = divmod(elapsed, 60)

            # Blue status card (keep as-is)
            st.info(f"Analysis running... ({mins}m {secs}s elapsed)")

            # Green ATLAS progress card (add below)
            latest = get_latest_signal()
            if latest:
                _, _, sig_msg = latest
                body = sig_msg
            else:
                body = "ATLAS Agents are spinning up…"

            st.markdown(
                f"""
                <div class="atlas-progress">
                  <div class="title">ATLAS Progress</div>
                  <div class="body">{body}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            time.sleep(2)
            st.rerun()

        elif poll == 0:
            # Finished successfully
            st.session_state.status = "done"
            st.rerun()

        else:
            # Failed
            st.session_state.status = "error"
            st.rerun()

    elif status == "done":
        elapsed = ""
        if st.session_state.start_time:
            total_secs = int(time.time() - st.session_state.start_time)
            mins, secs = divmod(total_secs, 60)
            elapsed = f" in {mins}m {secs}s" if mins else f" in {secs}s"
        st.success(f"Analysis complete{elapsed}!")
        report_path = st.session_state.report_path
        log_path = st.session_state.log_path
        if report_path and Path(report_path).exists():
            st.markdown(f"**Report:** `{report_path}`")
            st.download_button(
                "Download Report",
                data=Path(report_path).read_text(),
                file_name=Path(report_path).name,
                mime="text/markdown",
            )
        if log_path and Path(log_path).exists():
            st.markdown(f"**Log:** `{log_path}`")

    elif status == "error":
        st.error("Analysis failed.")
        log_path = st.session_state.log_path
        if log_path and Path(log_path).exists():
            st.markdown(f"**Log:** `{log_path}`")
            with st.expander("Error details"):
                st.code(Path(log_path).read_text()[-2000:], language=None)
        if st.button("Try Again"):
            st.session_state.status = "idle"
            st.rerun()


if __name__ == "__main__":
    main()
