"""Session management and summary generation."""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class Session:
    """Manages a tracking session including captures and analysis."""

    def __init__(self, base_dir: Path):
        """
        Initialize a new session.

        Args:
            base_dir: Base directory for session storage
        """
        # Create timestamped session directory
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.session_dir = base_dir / "sessions" / timestamp
        self.captures_dir = self.session_dir / "captures"
        self.analysis_file = self.session_dir / "analysis.json"
        self.summary_file = self.session_dir / "summary.md"

        # Create directories
        self.captures_dir.mkdir(parents=True, exist_ok=True)

        # Initialize analysis list
        self.analyses: List[Dict[str, Any]] = []

        # Load existing analyses if any
        if self.analysis_file.exists():
            try:
                with open(self.analysis_file) as f:
                    self.analyses = json.load(f)
            except (json.JSONDecodeError, IOError):
                logger.warning("Could not load existing analysis file")
                self.analyses = []

    def add_analysis(self, analysis: Dict[str, Any]) -> None:
        """
        Store analysis result and persist to file.

        Args:
            analysis: Analysis result dictionary
        """
        self.analyses.append(analysis)

        # Persist to file immediately
        try:
            with open(self.analysis_file, "w") as f:
                json.dump(self.analyses, f, indent=2)
        except IOError as e:
            logger.error(f"Failed to save analysis: {e}")

    def generate_summary(self) -> str:
        """
        Create markdown summary from all analyses.

        Returns:
            Markdown formatted summary string
        """
        if not self.analyses:
            return "# No data captured\n\nNo productivity data was collected during this session.\n"

        # Generate visualization graphs
        graph_paths = {}
        try:
            from ..visualization.graphs import generate_session_graphs

            graph_paths = generate_session_graphs(self)
            logger.info(f"Generated {len(graph_paths)} visualization graphs")
        except Exception as e:
            logger.error(f"Graph generation failed: {e}")

        # Calculate statistics
        total_captures = len(self.analyses)
        productive_count = sum(
            1 for a in self.analyses if a.get("analysis", {}).get("productive", False)
        )
        productive_percentage = (
            (productive_count / total_captures * 100) if total_captures > 0 else 0
        )

        # Activity breakdown
        activities = {}
        for analysis in self.analyses:
            activity = analysis.get("analysis", {}).get("activity", "Unknown")
            activities[activity] = activities.get(activity, 0) + 1

        # Start building markdown
        session_name = self.session_dir.name
        summary = f"""# Productivity Session Summary

**Session**: {session_name}
**Total Captures**: {total_captures}
**Productive Periods**: {productive_count}/{total_captures} ({productive_percentage:.1f}%)

## Activity Breakdown

"""

        # Add activity statistics
        for activity, count in sorted(activities.items(), key=lambda x: x[1], reverse=True):
            percentage = count / total_captures * 100
            summary += f"- **{activity}**: {count} ({percentage:.1f}%)\n"

        summary += "\n## Detailed Timeline\n\n"

        # Add timeline entries
        for i, analysis in enumerate(self.analyses, 1):
            timestamp = analysis.get("timestamp", "Unknown time")
            analysis_data = analysis.get("analysis", {})

            activity = analysis_data.get("activity", "Unknown")
            engagement = analysis_data.get("engagement", "Unknown")
            application = analysis_data.get("application", "Unknown")
            productive = analysis_data.get("productive", False)
            notes = analysis_data.get("notes", "")

            # Format timestamp
            try:
                dt = datetime.fromisoformat(timestamp)
                time_str = dt.strftime("%H:%M:%S")
            except (ValueError, AttributeError):
                time_str = timestamp

            productive_marker = "✓" if productive else "✗"

            summary += f"### [{i}] {time_str} {productive_marker}\n\n"
            summary += f"- **Activity**: {activity}\n"
            summary += f"- **Engagement**: {engagement}\n"
            summary += f"- **Application**: {application}\n"
            if notes:
                summary += f"- **Notes**: {notes}\n"
            summary += "\n"

        # Add visualization section
        if graph_paths:
            summary += "## Visualizations\n\n"
            summary += "Graphs have been generated for this session:\n\n"
            if "productivity_timeline" in graph_paths:
                summary += "- Productivity timeline: `graphs/productivity_timeline.jpg`\n"
            if "activity_breakdown" in graph_paths:
                summary += "- Activity breakdown: `graphs/activity_breakdown.jpg`\n"
            if "engagement_heatmap" in graph_paths:
                summary += "- Engagement heatmap: `graphs/engagement_heatmap.jpg`\n"
            summary += (
                "\n*Note: Graphs are embedded in email summary if email delivery is enabled.*\n\n"
            )

        # Add footer
        summary += (
            f"\n---\n\n*Generated by TrackMe on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        )

        # Save to file
        try:
            self.summary_file.write_text(summary)
            logger.info(f"Summary saved to {self.summary_file}")
        except IOError as e:
            logger.error(f"Failed to save summary: {e}")

        return summary

    def get_capture_paths(self, timestamp: str) -> tuple[Path, Path]:
        """
        Get paths for screenshot and webcam capture.

        Args:
            timestamp: Timestamp string for naming files

        Returns:
            Tuple of (screenshot_path, webcam_path)
        """
        screenshot_path = self.captures_dir / f"{timestamp}_screenshot.jpg"
        webcam_path = self.captures_dir / f"{timestamp}_webcam.jpg"
        return screenshot_path, webcam_path

    def cleanup_captures(self) -> None:
        """Delete all capture images (for privacy)."""
        if self.captures_dir.exists():
            for file in self.captures_dir.glob("*.jpg"):
                try:
                    file.unlink()
                except OSError as e:
                    logger.error(f"Failed to delete {file}: {e}")

    def get_summary_path(self) -> Path:
        """Get path to the summary file."""
        return self.summary_file
