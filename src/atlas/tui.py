"""
ATLAS - Aggregated Threat Learning & Analysis System
Textual User Interface
"""
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import Header, Footer, Input, Button, Static, RichLog, Switch, Label
from textual.binding import Binding
from textual.worker import Worker, get_current_worker


class AtlasApp(App):
    """ATLAS Threat Intelligence TUI Application."""

    CSS = """
    Screen {
        background: $surface;
    }

    #main-container {
        height: 100%;
        padding: 1;
    }

    #title-banner {
        text-align: center;
        text-style: bold;
        color: $primary;
        padding: 1;
        border: solid $primary;
        margin-bottom: 1;
    }

    #input-section {
        height: auto;
        padding: 1;
        border: solid $secondary;
        margin-bottom: 1;
    }

    #query-input {
        margin-bottom: 1;
    }

    #options-row {
        height: auto;
        margin-bottom: 1;
    }

    #rss-switch-container {
        width: auto;
        height: auto;
    }

    #button-row {
        height: auto;
        align: center middle;
    }

    #run-button {
        margin-right: 2;
    }

    #clear-button {
        margin-left: 2;
    }

    #output-section {
        height: 1fr;
        border: solid $accent;
        padding: 1;
    }

    #output-log {
        height: 100%;
    }

    .label {
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit"),
        Binding("ctrl+r", "run_analysis", "Run Analysis"),
        Binding("ctrl+l", "clear_log", "Clear Log"),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Container(id="main-container"):
            yield Static(
                "[bold cyan]ATLAS[/bold cyan]\n"
                "[dim]Aggregated Threat Learning & Analysis System[/dim]",
                id="title-banner"
            )
            with Vertical(id="input-section"):
                yield Input(
                    placeholder="Enter threat intelligence query (e.g., ransomware, APT groups, CVE-2024-...)",
                    id="query-input"
                )
                with Horizontal(id="options-row"):
                    yield Label("Enable RSS Cache:", classes="label")
                    yield Switch(value=True, id="rss-switch")
                with Horizontal(id="button-row"):
                    yield Button("Run Analysis", variant="primary", id="run-button")
                    yield Button("Clear", variant="default", id="clear-button")
            with ScrollableContainer(id="output-section"):
                yield RichLog(id="output-log", highlight=True, markup=True)
        yield Footer()

    def on_mount(self) -> None:
        """Called when app is mounted."""
        self.title = "ATLAS"
        self.sub_title = "Threat Intelligence System"
        log = self.query_one("#output-log", RichLog)
        log.write("[bold green]ATLAS initialized.[/bold green]")
        log.write("Enter a query topic and click 'Run Analysis' or press Ctrl+R.")
        log.write("")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "run-button":
            self.action_run_analysis()
        elif event.button.id == "clear-button":
            self.action_clear_log()

    def action_run_analysis(self) -> None:
        """Execute the ATLAS threat intelligence analysis."""
        query_input = self.query_one("#query-input", Input)
        rss_switch = self.query_one("#rss-switch", Switch)
        log = self.query_one("#output-log", RichLog)

        query = query_input.value.strip()
        if not query:
            log.write("[bold red]Error:[/bold red] Please enter a query topic.")
            return

        use_rss = rss_switch.value

        log.write(f"\n[bold cyan]{'='*60}[/bold cyan]")
        log.write("[bold]Starting ATLAS Analysis[/bold]")
        log.write(f"[bold cyan]{'='*60}[/bold cyan]")
        log.write(f"[yellow]Query Topic:[/yellow] {query}")
        log.write(f"[yellow]RSS Cache:[/yellow] {'enabled' if use_rss else 'disabled'}")
        log.write("")
        log.write("[dim]Initializing ATLAS crew...[/dim]")

        # Run the crew in a background worker thread
        self.run_worker(
            self._execute_crew(query, use_rss),
            name="atlas_analysis",
            thread=True
        )

    def _execute_crew(self, query: str, use_rss: bool) -> str:
        """Execute the ATLAS crew with the given parameters (runs in worker thread)."""
        from atlas.atlas_crew import AtlasCrew

        inputs = {
            'query_topic': query,
            'use_rss_cache': 'enabled' if use_rss else 'disabled'
        }

        crew_instance = AtlasCrew()
        result = crew_instance.crew().kickoff(inputs=inputs)
        return str(result) if result else "Analysis complete (no output)"

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        """Handle worker state changes."""
        log = self.query_one("#output-log", RichLog)

        if event.worker.name == "atlas_analysis":
            if event.state.name == "RUNNING":
                log.write("[dim]Executing threat intelligence analysis...[/dim]")
            elif event.state.name == "SUCCESS":
                log.write(f"\n[bold green]{'='*60}[/bold green]")
                log.write("[bold green]Analysis Complete[/bold green]")
                log.write(f"[bold green]{'='*60}[/bold green]")
                log.write("")
                if event.worker.result:
                    log.write(str(event.worker.result))
            elif event.state.name == "ERROR":
                log.write(f"\n[bold red]Error during analysis:[/bold red] {event.worker.error}")
            elif event.state.name == "CANCELLED":
                log.write("[yellow]Analysis cancelled.[/yellow]")

    def action_clear_log(self) -> None:
        """Clear the output log."""
        log = self.query_one("#output-log", RichLog)
        log.clear()
        log.write("[dim]Log cleared.[/dim]")


def main():
    """Entry point for the TUI."""
    app = AtlasApp()
    app.run()


if __name__ == "__main__":
    main()
