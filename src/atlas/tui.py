"""
ATLAS - Aggregated Threat Learning & Analysis System
Streamlit Dashboard
"""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import streamlit as st

from atlas.categories import CATEGORIES, list_categories
from atlas.query_classifier import (
    classify_query,
    build_context_prompt,
    extract_executive_summary,
)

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
/* Selectbox label (Category selector) */
div[data-testid="stSelectbox"] label {
  color: #1E88E5 !important;
}
/* Selectbox focus */
div[data-testid="stSelectbox"] [data-baseweb="select"] {
  border-color: #1E88E5 !important;
}
/* Toggle label */
div[data-testid="stToggle"] label p {
  color: #1E88E5 !important;
}
/* Multiselect label */
div[data-testid="stMultiSelect"] label {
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
    st.set_page_config(page_title="ATLAS", page_icon=":material/shield:", layout="wide")

    # --- Two-column layout: main content (left) + query history (right) ---
    main_col, history_col = st.columns([3, 1])

    with main_col:
        st.image(str(LOGO_PATH), use_container_width=True)

        st.write("")

        # Init session state
        if "status" not in st.session_state:
            st.session_state.status = "idle"
            st.session_state.start_time = None
            st.session_state.report_path = None
            st.session_state.log_path = None
            st.session_state.proc = None

        if "query_value" not in st.session_state:
            st.session_state.query_value = ""
        if "query" not in st.session_state:
            st.session_state.query = st.session_state.query_value

        # Conversation history
        if "conversation_history" not in st.session_state:
            st.session_state.conversation_history = []

        # Current classification
        if "current_classification" not in st.session_state:
            st.session_state.current_classification = None

        def _on_query_change():
            st.session_state.query_value = st.session_state.query

        query = st.text_input(
            "Enter Query for Atlas to Begin:",
            key="query",
            placeholder="type query here, then click submit",
            on_change=_on_query_change,
        )

        # Category selector
        category_keys = list_categories()
        category_labels = [CATEGORIES[k]["label"] for k in category_keys]
        selected_category_label = st.selectbox(
            "Analysis Category",
            options=category_labels,
            index=0,
        )
        selected_category = category_keys[category_labels.index(selected_category_label)]

        # RSS settings — filter by selected category domain
        feeds = load_feeds()
        category_domain = CATEGORIES[selected_category]["default_rss_domain"]
        domain_feeds = [f for f in feeds if f.get("domain", "cybersecurity") == category_domain]
        feed_names = [f["name"] for f in domain_feeds]

        with st.expander(f"RSS Feed Settings ({len(domain_feeds)} {selected_category_label} feeds)", expanded=False):
            use_rss = st.toggle("Enable RSS Feed Analysis", value=False)

            if use_rss:
                selected_feeds = st.multiselect(
                    "Select RSS feeds to include:",
                    options=feed_names,
                    default=feed_names,
                )
            else:
                selected_feeds = []

        status = st.session_state.status

        if st.button("Submit Query", disabled=(status == "running"), type="primary"):
            if not query.strip():
                st.error("Please enter a query.")
                st.stop()

            # Query validation
            if len(query.strip()) > 500:
                st.error(f"Query too long ({len(query.strip())} chars). Maximum is 500 characters.")
                st.stop()
            if len(query.strip()) < 3:
                st.error("Query too short. Minimum is 3 characters.")
                st.stop()

            # Classify query
            classification = classify_query(query.strip())
            st.session_state.current_classification = classification

            # Classification-driven RSS skip
            effective_rss = use_rss
            if classification.skip_rss and use_rss:
                effective_rss = False

            # Context enrichment from conversation history
            enriched_query = build_context_prompt(
                query.strip(),
                st.session_state.conversation_history,
            )

            timestamp = datetime.now().strftime("%m%d%y-%H%M")
            report_path = str(REPORTS_DIR / f"atlas_intel_report-{timestamp}.md")
            log_path = str(LOGS_DIR / f"atlas_log-{timestamp}.txt")

            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            LOGS_DIR.mkdir(parents=True, exist_ok=True)

            # write pointer only once log_path exists
            CURRENT_LOG_PTR.write_text(log_path)

            # Build command
            cmd = [
                sys.executable, str(RUN_CREW_SCRIPT),
                "--query", enriched_query,
                "--original-query", query.strip(),
                "--report", report_path,
                "--log", log_path,
                "--rss", "enabled" if effective_rss else "disabled",
                "--category", selected_category,
            ]
            if effective_rss and selected_feeds:
                cmd.extend(["--feeds", ",".join(selected_feeds)])

            proc = subprocess.Popen(
                cmd,
                stdout=open(log_path, "w"),
                stderr=subprocess.STDOUT,
            )

            # Add to conversation history (status pending)
            st.session_state.conversation_history.append({
                "query": query.strip(),
                "category": selected_category_label,
                "classification": classification.label,
                "report_path": report_path,
                "summary": "",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "status": "running",
            })

            st.session_state.status = "running"
            st.session_state.start_time = time.time()
            st.session_state.report_path = report_path
            st.session_state.log_path = log_path
            st.session_state.proc = proc
            st.rerun()

        # Show classification badge if available
        if st.session_state.current_classification and status in ("running", "done"):
            cls = st.session_state.current_classification
            st.info(f"Detected: **{cls.label}**"
                    + (" (RSS auto-skipped)" if cls.skip_rss else ""))

        if status == "done":
            if st.button("New Query"):
                st.session_state.status = "idle"
                st.session_state.report_path = None
                st.session_state.log_path = None
                st.session_state.query_value = ""
                st.session_state.proc = None
                st.session_state.current_classification = None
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

                # Watchdog enforcement
                if elapsed > CREW_TIMEOUT_SECONDS:
                    proc.kill()
                    st.session_state.status = "error"
                    st.session_state.error_type = "timeout"
                    # Update history
                    if st.session_state.conversation_history:
                        st.session_state.conversation_history[-1]["status"] = "timeout"
                    st.rerun()

                st.info(f"Analysis running... ({mins}m {secs}s elapsed)")

                # Green ATLAS progress card
                latest = get_latest_signal()
                if latest:
                    _, _, sig_msg = latest
                    body = sig_msg
                else:
                    body = "ATLAS Agents are spinning up..."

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
                # Update conversation history with summary
                report_path = st.session_state.report_path
                if report_path and Path(report_path).exists():
                    report_text = Path(report_path).read_text()
                    summary = extract_executive_summary(report_text)
                    if st.session_state.conversation_history:
                        st.session_state.conversation_history[-1]["status"] = "completed"
                        st.session_state.conversation_history[-1]["summary"] = summary
                st.rerun()

            else:
                # Failed
                st.session_state.status = "error"
                st.session_state.error_type = "preflight" if poll == 2 else "runtime"
                if st.session_state.conversation_history:
                    st.session_state.conversation_history[-1]["status"] = "error"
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
            error_type = getattr(st.session_state, "error_type", "runtime")

            if error_type == "timeout":
                st.error(f"Analysis timed out after {CREW_TIMEOUT_SECONDS // 60} minutes.")
            elif error_type == "preflight":
                st.error("Pre-flight checks failed. Check API keys and connectivity.")
            else:
                st.error("Analysis failed due to a runtime error.")

            # Show partial report if available
            report_path = st.session_state.report_path
            if report_path and Path(report_path).exists():
                report_text = Path(report_path).read_text()
                if report_text.strip():
                    st.warning("A partial report was generated before the failure:")
                    st.download_button(
                        "Download Partial Report",
                        data=report_text,
                        file_name=Path(report_path).name,
                        mime="text/markdown",
                    )

            log_path = st.session_state.log_path
            if log_path and Path(log_path).exists():
                st.markdown(f"**Log:** `{log_path}`")
                with st.expander("Error details"):
                    st.code(Path(log_path).read_text()[-2000:], language=None)
            if st.button("Try Again"):
                st.session_state.status = "idle"
                st.session_state.current_classification = None
                st.rerun()

    # --- Right column: Query History ---
    with history_col:
        st.markdown('<p style="color: #1E88E5; font-weight: 700; font-size: 1.1rem; margin-top: 1.5rem;">Query History</p>', unsafe_allow_html=True)
        history = st.session_state.get("conversation_history", [])
        if not history:
            st.caption("No queries yet.")
        else:
            for i, entry in enumerate(reversed(history)):
                idx = len(history) - 1 - i
                status_icon = {
                    "completed": "✓", "running": "⟳",
                    "error": "✗", "timeout": "⏱",
                }.get(entry.get("status", ""), "")

                query_short = entry["query"][:50] + ("..." if len(entry["query"]) > 50 else "")
                st.markdown(
                    f'<div style="font-size: 0.78rem; line-height: 1.4; margin-bottom: 0.4rem;">'
                    f'{status_icon} <strong>{query_short}</strong><br>'
                    f'&emsp;<span style="opacity: 0.7;">{entry["timestamp"]} · {entry.get("category", "")} · {entry.get("classification", "")}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                rpt = entry.get("report_path", "")
                if rpt and Path(rpt).exists() and entry.get("status") in ("completed", "error"):
                    st.download_button(
                        "Report", data=Path(rpt).read_text(),
                        file_name=Path(rpt).name, mime="text/markdown",
                        key=f"hist_{idx}",
                    )


if __name__ == "__main__":
    main()
