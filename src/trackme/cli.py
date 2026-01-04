"""Command-line interface for TrackMe."""

import os
import sys
import multiprocessing
from datetime import datetime
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from .config import get_settings
from .storage.state import StateManager, TrackingState
from .storage.session import Session
from .capture.screenshot import check_screen_recording_permission
from .capture.webcam import check_camera_permission
from .daemon import run_daemon

console = Console()


def check_permissions() -> bool:
    """
    Check if all required permissions are granted.

    Returns:
        True if all permissions granted, False otherwise
    """
    has_screen = check_screen_recording_permission()
    has_camera = check_camera_permission()

    if not has_screen or not has_camera:
        console.print("[red]Missing required permissions![/red]\n")

        if not has_screen:
            console.print("[yellow]Screen Recording Permission Required:[/yellow]")
            console.print("1. Open System Settings")
            console.print("2. Go to Privacy & Security → Screen Recording")
            console.print("3. Enable access for your terminal app\n")

        if not has_camera:
            console.print("[yellow]Camera Permission Required:[/yellow]")
            console.print("1. Open System Settings")
            console.print("2. Go to Privacy & Security → Camera")
            console.print("3. Enable access for your terminal app\n")

        console.print(
            "[cyan]After enabling permissions, restart your terminal and try again.[/cyan]"
        )
        return False

    return True


@click.group()
@click.version_option(version="0.1.0")
def main():
    """TrackMe - Productivity tracking for macOS."""
    pass


@main.command()
@click.option(
    "--interval", type=int, default=None, help="Minutes between captures (overrides .env setting)"
)
def start(interval):
    """Start productivity tracking session."""
    try:
        settings = get_settings()
    except Exception as e:
        console.print(f"[red]Configuration error:[/red] {e}")
        console.print(
            "\n[yellow]Make sure you have created a .env file with your OpenAI API key.[/yellow]"
        )
        console.print("See .env.example for reference.")
        sys.exit(1)

    # Override interval if provided
    if interval:
        settings.capture_interval_minutes = interval

    state_manager = StateManager(settings.data_dir)

    # Check if already running
    if state_manager.is_running():
        console.print("[yellow]Tracking is already running![/yellow]")
        console.print("Use 'trackme status' to see current session")
        console.print("Use 'trackme stop' to end the session")
        sys.exit(1)

    # Check permissions
    console.print("[cyan]Checking permissions...[/cyan]")
    if not check_permissions():
        sys.exit(1)

    console.print("[green]Permissions OK![/green]\n")

    # Create new session
    session = Session(settings.data_dir)
    console.print(f"[cyan]Session directory:[/cyan] {session.session_dir}")
    console.print(f"[cyan]Capture interval:[/cyan] {settings.capture_interval_minutes} minutes")
    console.print(f"[cyan]Model:[/cyan] {settings.openai_model}\n")

    # Fork daemon process
    console.print("[cyan]Starting tracking daemon...[/cyan]")

    # Prepare settings dict for subprocess
    settings_dict = {
        "openai_api_key": settings.openai_api_key,
        "openai_model": settings.openai_model,
        "capture_interval_minutes": settings.capture_interval_minutes,
        "data_dir": str(settings.data_dir),
        "delete_images_after_analysis": settings.delete_images_after_analysis,
        "log_level": settings.log_level,
    }

    # Start daemon process
    process = multiprocessing.Process(
        target=run_daemon, args=(settings_dict, str(session.session_dir)), daemon=False
    )
    process.start()

    # Save state
    state = TrackingState(
        pid=process.pid,
        session_dir=str(session.session_dir),
        started_at=datetime.now().isoformat(),
        interval_minutes=settings.capture_interval_minutes,
    )
    state_manager.save(state)

    console.print(f"[green]✓ Tracking started![/green] (PID: {process.pid})")
    console.print("\nTrackMe is now running in the background.")
    console.print("Use 'trackme status' to check progress")
    console.print("Use 'trackme stop' to end session and generate summary")


@main.command()
def stop():
    """Stop tracking and generate summary."""
    settings = get_settings()
    state_manager = StateManager(settings.data_dir)

    # Check if running
    if not state_manager.is_running():
        console.print("[yellow]No active tracking session found.[/yellow]")
        sys.exit(1)

    state = state_manager.load()
    if not state:
        console.print("[red]Error: Could not load session state[/red]")
        sys.exit(1)

    console.print(f"[cyan]Stopping tracking session (PID: {state.pid})...[/cyan]")

    try:
        # Send SIGTERM for graceful shutdown
        os.kill(state.pid, 15)  # SIGTERM

        console.print("[cyan]Waiting for daemon to finish...[/cyan]")

        # Wait for process to finish (with timeout)
        import time

        max_wait = 30
        waited = 0
        while waited < max_wait:
            if not state_manager.is_running():
                break
            time.sleep(1)
            waited += 1

        if state_manager.is_running():
            console.print("[yellow]Daemon did not stop gracefully, forcing shutdown...[/yellow]")
            try:
                os.kill(state.pid, 9)  # SIGKILL
            except ProcessLookupError:
                pass

        # Clear state
        state_manager.clear()

        # Display summary location
        summary_path = Path(state.session_dir) / "summary.md"
        if summary_path.exists():
            console.print("\n[green]✓ Session stopped![/green]")
            console.print(f"\n[cyan]Summary saved to:[/cyan] {summary_path}")

            # Offer to display summary
            if click.confirm("\nWould you like to view the summary?", default=True):
                summary_content = summary_path.read_text()
                console.print("\n" + "=" * 60)
                console.print(summary_content)
                console.print("=" * 60)
        else:
            console.print("[yellow]Session stopped, but no summary file was found.[/yellow]")

    except ProcessLookupError:
        console.print("[yellow]Process already terminated[/yellow]")
        state_manager.clear()
    except PermissionError:
        console.print("[red]Error: Permission denied to stop process[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error stopping session:[/red] {e}")
        sys.exit(1)


@main.command()
def status():
    """Check tracking status."""
    settings = get_settings()
    state_manager = StateManager(settings.data_dir)

    status_info = state_manager.get_status()

    if not status_info:
        console.print("[yellow]No active tracking session[/yellow]")
        console.print("\nUse 'trackme start' to begin tracking")
        return

    # Create status table
    table = Table(title="TrackMe Status", show_header=True)
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Status", "Running")
    table.add_row("PID", str(status_info["pid"]))
    table.add_row("Started", status_info["started_at"])
    table.add_row("Duration", status_info["duration"])
    table.add_row("Interval", f"{status_info['interval_minutes']} minutes")
    table.add_row("Session Dir", status_info["session_dir"])

    console.print(table)

    # Check how many captures so far
    session_dir = Path(status_info["session_dir"])
    analysis_file = session_dir / "analysis.json"
    if analysis_file.exists():
        import json

        try:
            with open(analysis_file) as f:
                analyses = json.load(f)
                console.print(f"\n[cyan]Captures so far:[/cyan] {len(analyses)}")
        except Exception:
            pass


if __name__ == "__main__":
    main()
