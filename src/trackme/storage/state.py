"""State management for tracking daemon process."""

import json
import os
import fcntl
from pathlib import Path
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class TrackingState(BaseModel):
    """State model for tracking session."""

    pid: int
    session_dir: str
    started_at: str
    interval_minutes: int


class StateManager:
    """Manages persistent state file for tracking daemon."""

    def __init__(self, data_dir: Path):
        self.state_file = data_dir / ".trackme_state.json"
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

    def save(self, state: TrackingState) -> None:
        """Save state with atomic write and file locking."""
        temp_file = self.state_file.with_suffix(".tmp")

        # Write to temp file first
        with open(temp_file, "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                json.dump(state.model_dump(), f, indent=2)
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

        # Atomic rename
        temp_file.replace(self.state_file)

    def load(self) -> Optional[TrackingState]:
        """Load current state if exists."""
        if not self.state_file.exists():
            return None

        try:
            with open(self.state_file) as f:
                data = json.load(f)
                return TrackingState(**data)
        except (json.JSONDecodeError, ValueError):
            # Corrupted state file
            return None

    def clear(self) -> None:
        """Remove state file."""
        if self.state_file.exists():
            self.state_file.unlink()

    def is_running(self) -> bool:
        """Check if tracking process is actually running."""
        state = self.load()
        if not state:
            return False

        try:
            # Signal 0 checks if process exists without killing it
            os.kill(state.pid, 0)
            return True
        except (OSError, ProcessLookupError):
            # Process doesn't exist - clean up stale state
            self.clear()
            return False

    def get_status(self) -> Optional[dict]:
        """Get current tracking status."""
        if not self.is_running():
            return None

        state = self.load()
        if not state:
            return None

        started = datetime.fromisoformat(state.started_at)
        duration = datetime.now() - started

        return {
            "pid": state.pid,
            "session_dir": state.session_dir,
            "started_at": state.started_at,
            "duration": str(duration).split(".")[0],  # Remove microseconds
            "interval_minutes": state.interval_minutes,
        }
