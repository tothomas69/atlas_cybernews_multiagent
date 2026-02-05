#!/usr/bin/env python
"""
ATLAS - Aggregated Threat Learning & Analysis System
Main entry point for running the threat intelligence crew.
"""
import sys
from atlas.atlas_crew import AtlasCrew


def run():
    """Run the ATLAS threat intelligence analysis."""
    inputs = {
        'query_topic': 'sample_value',
        'use_rss_cache': 'sample_value'
    }
    AtlasCrew().crew().kickoff(inputs=inputs)


def run_tui():
    """Launch the ATLAS Streamlit dashboard."""
    import subprocess
    from pathlib import Path

    tui_path = Path(__file__).resolve().parent / "tui.py"
    subprocess.run(["streamlit", "run", str(tui_path)])


def train():
    """Train the ATLAS crew for a given number of iterations."""
    inputs = {
        'query_topic': 'sample_value',
        'use_rss_cache': 'sample_value'
    }
    try:
        AtlasCrew().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs=inputs
        )
    except Exception as e:
        raise Exception(f"An error occurred while training ATLAS: {e}")


def replay():
    """Replay the ATLAS execution from a specific task."""
    try:
        AtlasCrew().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying ATLAS: {e}")


def test():
    """Test the ATLAS execution and return the results."""
    inputs = {
        'query_topic': 'sample_value',
        'use_rss_cache': 'sample_value'
    }
    try:
        AtlasCrew().crew().test(
            n_iterations=int(sys.argv[1]),
            openai_model_name=sys.argv[2],
            inputs=inputs
        )
    except Exception as e:
        raise Exception(f"An error occurred while testing ATLAS: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: main.py <command> [<args>]")
        print("Commands: run, tui, train, replay, test")
        sys.exit(1)

    command = sys.argv[1]
    if command == "run":
        run()
    elif command == "tui":
        run_tui()
    elif command == "train":
        train()
    elif command == "replay":
        replay()
    elif command == "test":
        test()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
